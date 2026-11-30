"""Descriptive source-tag checks on preserved rankings, without relevance labels."""
import re


def source_status(record,facts,case):
    category=facts.get('category',{})
    if category.get('status')!='supported' or not category.get('evidence'):
        return 'unknown'
    if category['value'] not in case['source_categories']:
        return 'category_conflict'
    if case.get('sport'):
        sports={s.strip() for s in re.split('[;,]',(record.get('source_tags') or {}).get('sport',''))}
        if not sports or sports=={''}:return 'unknown'
        return 'supported' if case['sport'] in sports else 'sport_conflict'
    return 'supported'


def summarize(spec,queries,records,facts,observations):
    chosen={q['query_id']:q for q in queries['items'] if q['group']=='AI_authored_paraphrase'}
    cases={c['query_id']:c for c in spec['cases']}
    if set(cases)!=set(chosen) or len(cases)!=10:raise ValueError('Use every frozen paraphrase query')
    grouped={}
    for row in observations:
        if row.get('phase')=='measurement' and row.get('query_id') in cases:
            grouped.setdefault((row['method'],row['query_id']),[]).append(row)
    details=[];summary={}
    for method in spec['methods']:
        counts={'queries':0,'returned_slots':0,'supported_slots':0,'category_conflict_slots':0,
            'sport_conflict_slots':0,'unknown_slots':0,'first_supported_queries':0,
            'queries_with_any_supported':0,'retained_after_gate':0,'empty_after_gate_queries':0}
        for qid,case in cases.items():
            rows=grouped.get((method,qid),[])
            if len(rows)!=5 or {r['repeat'] for r in rows}!={0,1,2,3,4}:raise ValueError('Expected five preserved repeats')
            row=next(r for r in rows if r['repeat']==0)
            if len(row['results'])!=spec['top_k']:raise ValueError('Expected five original slots')
            if any(r['results']!=row['results'] for r in rows):raise ValueError('Preserved rankings are not stable')
            pool=[pid for pid,record in records.items() if source_status(record,facts[pid],case)=='supported']
            if not pool:raise ValueError('Diagnostic source target has no supported record')
            checks=[{'poi_id':r['poi_id'],'rank':r['rank'],'source_status':source_status(records[r['poi_id']],facts[r['poi_id']],case)} for r in row['results']]
            retained=[r['poi_id'] for r in checks if r['source_status']=='supported']
            counts['queries']+=1;counts['returned_slots']+=len(checks);counts['supported_slots']+=len(retained)
            for name in ('category_conflict','sport_conflict','unknown'):
                counts[name+'_slots']+=sum(r['source_status']==name for r in checks)
            counts['first_supported_queries']+=checks[0]['source_status']=='supported'
            counts['queries_with_any_supported']+=bool(retained)
            counts['retained_after_gate']+=len(retained);counts['empty_after_gate_queries']+=not retained
            details.append({'method':method,'query_id':qid,'supported_target_pool_size':len(pool),
                'original_top5':checks,'gated_ids_in_original_order':retained,
                'new_human_labels':0,'backfill_performed':False})
        assert sum(counts[k] for k in ('supported_slots','category_conflict_slots','sport_conflict_slots','unknown_slots'))==counts['returned_slots']
        summary[method]=counts
    return {'scope':spec['scope'],'query_count':10,'ranking_count':30,'ranking_repeats_deduplicated':True,
        'methods':summary,'cases':details,'limitations':spec['limitations'],
        'human_relevance_metrics_computed':False,'new_model_inference':False,'new_human_labels':0}
