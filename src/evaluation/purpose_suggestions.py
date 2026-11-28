"""Post-feedback development suggestions: primary purpose before secondary preferences.

These explicit rules create suggestions, never participant actions or verified facts.
They are intentionally separate from the frozen source-only v1 audit protocol.
"""
import re

VERSION='purpose_first_commonsense_v2_20261128'
READING={'城市书房','百姓书屋','图书馆','阅读驿站','书房书屋（官方名录）'}
SPORT={'运动场','体育中心','体育场','健身场所','游泳场馆'}
GREEN={'公园','园林','植物园','绿地'}
FOOD={'餐饮店','咖啡饮品店','冰淇淋店'}
RETAIL={'商业区域','购物中心','步行区域','商业街'}
PLAY={'游戏娱乐场所','游乐场','水上乐园','保龄球馆','KTV','电影院','剧院'}
KNOWN=READING|SPORT|GREEN|FOOD|RETAIL|PLAY|{'景点','观景点','博物馆','夜总会'}


def propose(query,record):
    """Return an explained recommendation, keeping inference distinct from evidence."""
    category=record.get('category','');name=record.get('name','')
    description=record.get('description','') or '';tags=record.get('source_tags',{})
    def result(grade,basis,intent,kind='source_category_and_primary_purpose'):
        return {'grade':grade,'basis':basis,'method':VERSION,'primary_intent':intent,
                'reasoning_kind':kind,'human_confirmed':False,'current_facilities_verified':False}
    def mismatch(intent):
        return result(0,f'本次主要找{intent}，此记录主要类别是“{category}”，主要用途不匹配；不据此断言其绝无附属设施。',intent) if category in KNOWN else result(None,'主要类别未识别，现有信息不足以判断核心用途。',intent)
    named=re.fullmatch(r'我想去(?!一个)(.+)',query.strip())
    if named:
        target=named[1].strip()
        if name==target:return result(2,'来源名称与指定名称相同；实体身份和现状未独立核实。','指定名称')
        if name and (name in target or target in name):return result(None,'名称仅部分重合，别名关系待核实。','指定名称')
        return result(0,'来源名称与指定名称不匹配，未见同一实体证据。','指定名称')
    if any(w in query for w in ('书屋','书房','图书馆','藏书')):
        if category not in READING:return mismatch('书房、书屋或图书馆')
        quantities=re.findall(r'(?:座位数|藏书量)\s*[:：]\s*\d+',description)
        detail='；来源已有'+ '、'.join(quantities) if quantities else ''
        preferences=any(w in query for w in ('充足','丰富','比较多','十点','座位'))
        return result(1 if preferences else 2,'阅读场所这一主要需求匹配'+detail+'。数量充足程度、未核实的时间等次要要求单列，不把整条改成未知，也不沿用旧数值阈值。','阅读场所')
    if '约会' in query:
        if category in SPORT:return result(1,'可把一起打球或运动作为约会方式；这是用途层面的常识推断，双方运动兴趣、开放和预约情况仍需确认。','共同活动约会','explicit_commonsense_inference')
        if category in READING:return result(1,'一起阅读可以是一种约会方式；需考虑双方兴趣，并遵守场所的安静要求。','共同活动约会','explicit_commonsense_inference')
        if category in GREEN|FOOD|RETAIL|PLAY|{'景点','博物馆','观景点'}:
            return result(1,'可以围绕散步、用餐、观赏或娱乐安排共同活动；是否符合两人的约会偏好尚未确认，不能只因缺“约会”标签判未知。','共同活动约会','explicit_commonsense_inference')
        return result(None,'尚缺可进行何种共同活动的信息。','共同活动约会')
    if '唱歌' in query:
        if tags.get('amenity')=='karaoke_box' or category=='KTV':return result(2,'KTV类别直接支持唱歌这一用途；设备现状和开放时间另行确认。','唱歌')
        if category in PLAY:return result(1,'娱乐用途相关，但没有明确唱歌项目。','娱乐并偏好唱歌')
        return mismatch('唱歌或娱乐设备')
    if any(w in query for w in ('运动场','运动健身','篮球','网球')):
        if category in SPORT:
            desired='basketball' if '篮球' in query else 'tennis' if '网球' in query else None
            if not desired:return result(2,'体育或健身类别符合运动健身用途；不保证开放权限和收费。','运动健身')
            if tags.get('sport')==desired:return result(2,'运动场类别和来源明确记载的运动项目均匹配。','运动场及指定项目')
            return result(1,'运动场这一主要用途匹配；指定篮球或网球偏好未被来源支持，其他项目也不抹去主要用途的部分匹配。','运动场及指定项目')
        if category in GREEN and '运动健身' in query:return result(1,'公园可作为步行等轻运动的候选；不据此虚构球场或健身设备。','运动健身','explicit_commonsense_inference')
        return mismatch('运动场或健身场所')
    if any(w in query for w in ('商业街','桌游')):
        if category in RETAIL:return result(1,'商业或步行区域与逛街用途相关；是否为商业街及是否有桌游店仍需具体来源，不虚构店铺。','逛街并偏好桌游')
        return mismatch('商业街')
    if any(w in query for w in ('餐饮','美食','甜品')):
        if category in FOOD:
            if ('甜品' in query and (category=='冰淇淋店' or tags.get('amenity')=='ice_cream')):
                return result(2,'餐饮类别和明确冰淇淋用途支持甜品偏好；不推断其他菜单。','餐饮和甜品')
            return result(1,'用餐这一主要用途匹配；特色美食或甜品的具体菜单尚未明确。','餐饮和具体偏好')
        if category in RETAIL:return result(1,'商业区域可作为寻找餐饮的候选方向；具体店铺或菜单并未核实。','寻找餐饮','explicit_commonsense_inference')
        return mismatch('用餐或餐饮店铺')
    if any(w in query for w in ('绿植','园林','大自然','花草')):
        if category in GREEN:
            return result(1 if '野餐' in query else 2,'公园、绿地类别支持绿植休闲这一主要用途；'+('是否允许野餐、场地条件未明确，保留为次要未知，不把整条判未知。' if '野餐' in query else '不宣称已核实具体植物、设施或当前状态。'),'绿植园林','source_category_with_commonsense_use')
        return mismatch('绿植园林休闲')
    if any(w in query for w in ('散步','休闲步道','吹吹风')):
        if category in GREEN|{'步行区域','商业街'}:
            return result(1 if '湖景' in query else 2,'公园或步行区域符合散步用途；'+('湖景和具体步道尚待证据。' if '湖景' in query else '不需要来源额外写出“适合散步”，具体通行和现状仍另查。'),'散步','source_category_with_commonsense_use')
        return mismatch('散步或休闲步道')
    if any(w in query for w in ('玩水','游泳')):
        if category in {'水上乐园','游泳场馆'}:return result(2,'明确水上活动类别匹配；开放、安全条件和收费未核实。','水上活动')
        return mismatch('水上活动')
    if '聊天' in query:
        if category in FOOD|GREEN:return result(2,'餐饮或公园通常可支持共同交谈；这是一般用途推断，具体环境、座位和安静程度并未核实。','朋友交谈','explicit_commonsense_inference')
        if category in {'KTV','电影院','剧院'}:return result(1,'可共同娱乐，但唱歌或观影的主要环境未必适合持续闲谈。','朋友交谈','explicit_commonsense_inference')
        if category in READING:return result(0,'本记录是阅读场所，持续聊天不符合主要使用情境；不推断实际噪声或分区。','朋友交谈','explicit_commonsense_inference')
        return result(None,'缺少可供共同交谈的使用情境信息。','朋友交谈')
    if '看书' in query:
        if category in READING:return result(1,'阅读用途匹配；具体安静程度和座位未核实。','看书放松')
        if category in GREEN|{'咖啡饮品店'}:return result(1,'可以考虑自带书阅读放松；座位、环境及安静程度仍需确认。','自带书阅读','explicit_commonsense_inference')
        return mismatch('看书放松')
    if '野餐' in query:
        if category in GREEN:return result(1,'公园绿地是可考虑的野餐候选用途；允许野餐与具体场地条件仍未知。','野餐','explicit_commonsense_inference')
        return mismatch('野餐休闲')
    if any(w in query for w in ('儿童游乐','娱乐设施','娱乐设备')):
        if category in PLAY:
            if '儿童' in query and category not in {'游乐场','水上乐园'}:return result(1,'娱乐用途相关，但是否面向儿童及具体亲子活动未明确。','儿童游乐')
            return result(1 if '亲子' in query else 2,'游乐或娱乐类别匹配；亲子活动、安全年龄和实际设施情况需单列核实。','娱乐游乐')
        if category in GREEN|SPORT:return result(None,'主要休闲类别有信息，但请求明确要求娱乐设施，尚无相应设施记载。','娱乐设施')
        return mismatch('娱乐或儿童游乐设施')
    return result(None,'尚未识别主要用途，需要补充需求或来源；不自动填0。','未识别')
