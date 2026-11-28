"""Product-only purpose planning and explanation after live retrieval.

This inspectable layer does not change the frozen raw search/evaluation route,
human judgments, or source facts. Semantic retrieval uses the selected backend;
ordinary-use inferences are explicitly distinguished from source evidence.
"""
import re
import time
from src.retrieval.constraint_proposals import propose_constraints
from src.retrieval.constraints import parse_explicit_constraints

VERSION='purpose_recommendation_v1_20261129'
GROUPS={
 'reading':('阅读场所',('书房','书屋','图书馆','阅读空间','看书','阅读'),{'城市书房','百姓书屋','图书馆','阅读驿站','书房书屋（官方名录）'}),
 'sport':('运动健身',('运动','篮球','羽毛球','网球','健身','游泳','打球','锻炼'),{'运动场','体育中心','体育场','健身场所','游泳场馆'}),
 'green':('园林绿地',('公园','绿地','园林','绿植','花草','大自然','植物'),{'公园','绿地','园林','植物园'}),
 'walk':('散步休闲',('散步','步道','吹风','吹吹风'),{'公园','步行区域','商业街','观景点'}),
 'sing':('唱歌娱乐',('唱歌','KTV','ktv','卡拉OK'),{'KTV'}),
 'food':('餐饮',('餐饮','餐馆','吃饭','美食','甜品','咖啡','用餐','餐厅'),{'餐饮店','咖啡饮品店','冰淇淋店'}),
 'shopping':('逛街购物',('商业街','逛街','购物','商场','商圈','步行街'),{'商业区域','购物中心','步行区域','商业街'}),
 'museum':('文化展馆',('博物馆','文化艺术','展馆','美术馆'),{'博物馆'}),
 'play':('娱乐游乐',('娱乐','游乐','桌游','电影院','电影','亲子'),{'游戏娱乐场所','游乐场','水上乐园','保龄球馆','KTV','电影院','剧院'}),
 'water':('水上活动',('玩水','水上乐园'),{'水上乐园','游泳场馆'}),
 'picnic':('野餐休闲',('野餐',),{'公园','绿地','园林','植物园'}),
 'chat':('共同交谈',('聊天','闲谈'),{'餐饮店','咖啡饮品店','公园'}),
 'date':('共同活动约会',('约会','情侣','对象'),set()),
}
SPORTS={'篮球':'basketball','羽毛球':'badminton','网球':'tennis','游泳':'swimming','足球':'soccer'}
SENSITIVE={'野餐':'是否允许野餐及具体场地','安静':'实际安静程度','湖景':'是否能看到湖景',
 '桌游':'具体桌游设施','亲子':'具体亲子活动','甜品':'具体甜品菜单','免费':'费用','营业':'当前营业状态',
 '开放':'当前开放情况','附近':'与你的距离','最近':'与你的距离'}


def groups_in(text):
    found=[]
    for key,(_,words,_) in GROUPS.items():
        positions=[text.find(w) for w in words if w in text]
        if positions:found.append((min(positions),key))
    return [key for _,key in sorted(found)]


def plan_query(query,records):
    if not isinstance(query,str) or not query.strip() or len(query)>500:raise ValueError('请输入1至500字的需求')
    query=query.strip();clauses=[x.strip() for x in re.split(r'[，,。；;\n]',query) if x.strip()]
    negative=[];positive=[]
    for clause in clauses:
        # Never turn a negated preference into a positive category match.
        if re.search(r'不要|不想去|排除|别推荐|不考虑',clause):
            marker=re.search(r'不要|不想去|排除|别推荐|不考虑',clause)
            if marker.start():positive.append(clause[:marker.start()])
            denied=clause[marker.start():]
            rest=re.split(r'(?:但是|但|想找|想去)',denied,maxsplit=1)
            negative.extend(groups_in(rest[0]))
            if len(rest)==2:positive.append(rest[1])
        else:positive.append(clause)
    primary_text=positive[0] if positive else ''
    primary_text=re.sub(r'^(?:优先|最好|尽量|如果可以)(?:找|选择)?','',primary_text)
    soft_tail=re.split(r'优先|最好|尽量|如果可以',primary_text,maxsplit=1)
    primary_text=soft_tail[0]
    # "公园，最好有篮球" keeps the park as its primary use. "约会，最好
    # 一起运动" keeps the broader shared activity as primary.
    primary=groups_in(primary_text)
    if 'date' in primary:primary=['date']
    elif primary:
        # Prefer a concrete facility over its general activity when both occur.
        if 'water' in primary and 'sport' in primary:primary.remove('sport')
        if 'green' in primary and 'picnic' in primary:primary.remove('picnic')
        if 'sing' in primary and 'play' in primary:primary.remove('play')
        # A facility head such as "有篮球场的公园" defines the place sought;
        # the embedded activity remains a preference, not an OR alternative.
        if not re.search(r'或者|或|以及|和',primary_text):
            for key,noun in [('green','公园'),('reading','书屋|书房|图书馆'),('shopping','商业街|商场'),('sport','运动场|体育中心')]:
                if re.search(r'的(?:'+noun+r')(?:[吧呀啊呢。！! ]|$)',primary_text):primary=[key];break
    named=[r['name'] for r in records if len(r['name'])>=3 and r['name'] in query]
    named=sorted(set(named),key=lambda s:(-len(s),s))
    if named and query.startswith(('我想去','我要去','找一下','寻找')):
        primary=['named'];named=[n for n in named if len(n)==len(named[0])]
    else:named=[]
    all_positive='，'.join(positive)
    preferences=[]
    for word,tag in SPORTS.items():
        if word in all_positive:preferences.append({'kind':'sport','label':word,'value':tag})
    for word,title in SENSITIVE.items():
        if word in all_positive:preferences.append({'kind':'attribute','label':word,'value':title})
    for group in groups_in('，'.join(positive[1:]+soft_tail[1:])):
        if group not in primary:preferences.append({'kind':'activity','label':GROUPS[group][0],'value':group})
    quantities=[]
    for word,field in [('座位','座位数'),('藏书','藏书量')]:
        if word in all_positive and re.search(r'充足|丰富|较多|比较多|多一些|更多',all_positive):
            quantities.append({'field':field,'label':word,'position':all_positive.find(word)})
    quantities.sort(key=lambda x:x['position'])
    required_sports=[]
    for clause in positive:
        if re.search(r'必须|一定要|只要|只找|仅限',clause):
            required_sports.extend(tag for word,tag in SPORTS.items() if word in clause)
    proposed=propose_constraints(query)['constraints']
    unsupported=[]
    for clause in clauses:
        if re.search(r'必须|一定要|只要|只找|仅限',clause):
            for word,title in SENSITIVE.items():
                if word in clause:unsupported.append(title)
        if re.search(r'附近|离我最近|距离|公里|步行\d',clause):unsupported.append('距离与当前位置')
        if re.search(r'座位|藏书',clause) and re.search(r'大于|超过|多于',clause):
            unsupported.append('严格大于的数量条件，请在必须条件中填写相应整数下限')
    contradiction=bool(set(primary)&set(negative))
    questions=[]
    if contradiction:questions.append('同一主要用途既被选择又被排除，请调整需求。')
    if not primary:questions.append('主要想进行什么活动，例如阅读、运动、逛街或散步？')
    if unsupported:questions.append('这些必须条件目前无法核实：'+'、'.join(dict.fromkeys(unsupported))+'。可以调整条件，或明确选择先按用途推荐。')
    return {'version':VERSION,'query':query,'primary':primary,'primary_labels':[('指定名称' if k=='named' else GROUPS[k][0]) for k in primary],
        'named_targets':named,'excluded_groups':sorted(set(negative)),
        'preferences':preferences,'proposed_constraints':proposed,
        'quantity_preferences':quantities,'required_sports':list(dict.fromkeys(required_sports)),
        'unverified_requirements':list(dict.fromkeys(unsupported)),
        'questions':questions,'contradictory':contradiction,'multiple_facility_intersection':bool(re.search(r'同一地点|同时具备',query) and len(primary)>1),
        'interpretation':'以主要用途判断候选，偏好影响顺序；未核实的设施或体验单独说明。',
        'understanding_method':'inspectable_purpose_rules_NOT_general_generative_reasoning'}


def evaluate_record(plan,record,facts=None):
    category=record.get('category','');description=record.get('description','') or '';tags=record.get('source_tags') or {}
    reasons=[];inferences=[];unknown=[];met=[]
    if facts is not None and facts.get('category',{}).get('status')!='supported':
        if plan['primary']!=['named']:
            return {'fit':0,'excluded':False,'reason':'来源类别存在冲突或缺失，不能作为已支持的用途匹配。'}
        unknown.append('来源类别存在冲突或缺失；本条仅按明确名称定位。')
    def fit(group):
        if group=='named':return 2 if record['name'] in plan['named_targets'] else 0
        if group=='date':
            if category in GROUPS['sport'][2]:inferences.append('可考虑一起打球或运动约会，需双方兴趣一致。');return 1
            if category in GROUPS['reading'][2]:inferences.append('可考虑一起阅读，交谈需尊重阅读环境。');return 1
            if any(category in item[2] for key,item in GROUPS.items() if key!='date') or category in {'景点','观景点'}:
                activity=('一起唱歌' if category=='KTV' else '一起用餐或喝饮品' if category in GROUPS['food'][2]
                    else '一起逛街' if category in GROUPS['shopping'][2] else '一起参观展览' if category=='博物馆'
                    else '一起看电影或参与娱乐活动' if category in GROUPS['play'][2] else '一起散步或观赏')
                inferences.append('可考虑'+activity+'，是否适合约会取决于双方偏好。');return 1
            return 0
        if category in GROUPS[group][2]:
            if group in {'picnic','chat','walk'}:
                inferences.append({'picnic':'绿地可作为野餐候选，但允许野餐和场地条件尚待确认。','chat':'通常可以安排共同交谈，具体环境未核实。','walk':'公园或步行区域通常支持散步休闲。'}[group])
                return 1 if group=='picnic' else 2
            if group=='shopping' and category in {'商业区域','步行区域'}:return 1
            return 2
        return 0
    if any(category in GROUPS[g][2] for g in plan['excluded_groups'] if g in GROUPS):
        return {'fit':0,'excluded':True,'reason':'属于你明确排除的主要类别。'}
    sport=set(re.split(r'[;,]',tags.get('sport','')))
    if plan['required_sports'] and not all(s in sport or (s=='soccer' and 'football' in sport) for s in plan['required_sports']):
        return {'fit':0,'excluded':False,'reason':'未明确记载你要求必须有的运动项目。'}
    fits=[fit(g) for g in plan['primary']]
    score=(min(fits) if plan['multiple_facility_intersection'] else max(fits,default=0))
    if not score:return {'fit':0,'excluded':False,'reason':'主要类别不匹配本次用途。'}
    reasons.append('来源类别：'+category)
    if 'named' in plan['primary']:reasons.append('来源名称与本次指定名称匹配。')
    elif plan['primary']!=['date']:reasons.append('按来源类别筛选的候选用途：'+'、'.join(plan['primary_labels']))
    for pref in plan['preferences']:
        label=pref['label'];value=pref['value'];kind=pref['kind']
        if kind=='sport':
            sport=set(re.split(r'[;,]',tags.get('sport','')))
            if value in sport or (value=='soccer' and 'football' in sport):met.append('来源明确项目：'+label)
            elif category in GROUPS['sport'][2]:unknown.append(label+'项目未明确，保留运动用途匹配。')
            else:unknown.append('是否包含'+label+'项目未明确。')
        elif kind=='activity':
            if category in GROUPS[value][2]:
                if value in {'picnic','chat','walk'}:
                    inferences.append('根据类别可考虑“'+label+'”，具体场地和使用条件仍需确认。')
                else:met.append('类别支持：'+label)
            else:unknown.append('次要偏好“'+label+'”未有独立证据。')
        else:
            if label=='甜品' and (category=='冰淇淋店' or any(w in tags.get('cuisine','') for w in ('ice_cream','dessert'))):met.append('来源有冰淇淋或甜品用途标签。')
            elif label=='桌游' and tags.get('board_games') in {'yes','designated'}:met.append('来源有桌游标签。')
            elif label=='野餐' and tags.get('tourism')=='picnic_site':met.append('来源明确野餐点标签，仍需核实开放。')
            else:unknown.append(value+'未核实。')
    for word,field in [('座位','座位数'),('藏书','藏书量')]:
        if word in plan['query']:
            match=re.search(field+r'\s*[:：]\s*(\d+)',description)
            if match:reasons.append('来源记载'+field+'：'+match[1])
            else:unknown.append(field+'未记载。')
            if re.search(r'充足|丰富|比较多|较多',plan['query']):unknown.append('“充足/丰富”由你判断，不默认套用数值阈值。')
    quantities=[]
    for item in plan['quantity_preferences']:
        found=re.search(item['field']+r'\s*[:：]\s*(\d+)',description)
        quantities.append(int(found[1]) if found else -1)
    group=next((g for g,item in GROUPS.items() if category in item[2]),category)
    return {'fit':score,'excluded':False,'primary_support':reasons,'preference_support':met,
        'commonsense_inference':list(dict.fromkeys(inferences)),'unverified':list(dict.fromkeys(unknown)),
        'preference_matches':len(met),'activity_group':group,
        'quantity_values_for_sort':quantities,
        'match_label':'主要用途匹配' if score==2 else '可考虑的活动方式',
        'not_a_human_grade':True}


def recommend(engine,query,method='bge_m3',top_k=10,constraints=None,confirm_text_constraints=False,allow_unverified=False):
    started=time.perf_counter()
    if type(top_k) is not int or not 1<=top_k<=20:raise ValueError('推荐数量应为1至20')
    records=list(engine.records.values());plan=plan_query(query,records)
    explicit=list(constraints or []);parse_explicit_constraints(explicit)
    missing=[c for c in plan['proposed_constraints'] if c not in explicit]
    if (not plan['primary'] or plan['contradictory'] or plan['multiple_facility_intersection'] or
            (missing and not confirm_text_constraints) or (plan['unverified_requirements'] and not allow_unverified)):
        questions=list(plan['questions'])
        if missing and not confirm_text_constraints:questions.append('请确认是否按文字中的数量条件筛选来源记录。')
        if plan['multiple_facility_intersection']:questions.append('同一地点必须同时具备多类设施，现有类别资料不足；请拆分需求或分别寻找。')
        return {'query':query,'method':method,'plan':plan,'results':[],'needs_confirmation':True,
                'questions':questions,'model_called':False,'live_computation':False,'saved_results_used':False}
    if confirm_text_constraints:
        explicit.extend(c for c in missing if c not in explicit)
    # A full ranking on this small fixed corpus prevents top-k semantic recall
    # from discarding the primary purpose before the explainable product stage.
    raw=engine.search(method,query,top_k=len(records),constraints=explicit)
    rows=[];excluded=0;nonmatch=0
    for row in raw['results']:
        record=engine.records[row['poi_id']]
        facts=getattr(engine,'source_facts',None)
        assessment=evaluate_record(plan,record,None if facts is None else facts[record['poi_id']])
        if not assessment['fit']:
            excluded+=assessment['excluded'];nonmatch+=not assessment['excluded'];continue
        rows.append({**row,'retrieval_rank':row['rank'],'recommendation':assessment})
    rows.sort(key=lambda r:(-r['recommendation']['fit'],-r['recommendation']['preference_matches'],
        tuple(-n for n in r['recommendation']['quantity_values_for_sort']),r['retrieval_rank'],r['poi_id']))
    # Shared activities benefit from alternatives without requiring every date
    # to be a restaurant or claiming all people share one dating preference.
    if plan['primary']==['date']:
        counts={};first=[];deferred=[]
        for row in rows:
            group=row['recommendation']['activity_group'];counts[group]=counts.get(group,0)+1
            (first if counts[group]<=2 else deferred).append(row)
        rows=first+deferred
    selected=rows[:top_k]
    for i,row in enumerate(selected,1):row['rank']=i
    response={**{k:v for k,v in raw.items() if k!='results'},'results':selected,'plan':plan,
        'needs_confirmation':False,'pipeline_version':VERSION,'ranking_scope':'product_recommendation_NOT_frozen_research_ranking',
        'purpose_matched_candidates':len(rows),'excluded_by_user':excluded,'primary_nonmatches_removed':nonmatch,
        'raw_ranking_preserved_in_backend_log':True,'recommendation_elapsed_ms':(time.perf_counter()-started)*1000,
        'recommendation_summary':('优先显示主要用途匹配的地点，偏好用于排序；每条单列来源依据、常识推断和未核实信息。' if selected else '当前来源中没有满足主要用途及已确认条件的地点。可以调整需求，不会拿不相关地点补满结果。'),
        'unverified_hard_conditions_explicitly_relaxed':plan['unverified_requirements'] if allow_unverified else [],
        'new_human_labels':0}
    return response
