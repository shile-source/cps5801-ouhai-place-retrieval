import copy
import pytest
from src.evaluation.source_consistency import source_status,summarize


def test_source_sport_and_category_unknowns_are_not_human_nonrelevance():
    fact={'category':{'status':'supported','value':'运动场','evidence':[{'source':'synthetic'}]}}
    case={'source_categories':['运动场'],'sport':'basketball'}
    assert source_status({'source_tags':{}},fact,case)=='unknown'
    assert source_status({'source_tags':{'sport':'tennis'}},fact,case)=='sport_conflict'
    assert source_status({'source_tags':{'sport':'basketball;tennis'}},fact,case)=='supported'
    conflict=copy.deepcopy(fact);conflict['category']['status']='conflicting'
    assert source_status({'source_tags':{'sport':'basketball'}},conflict,case)=='unknown'
    assert source_status({},fact,{'source_categories':['公园']})=='category_conflict'


def test_diagnostic_requires_the_complete_frozen_query_group():
    with pytest.raises(ValueError,match='every frozen'):
        summarize({'cases':[]},{'items':[{'query_id':'F11','group':'AI_authored_paraphrase'}]}, {}, {}, [])


def diagnostic_fixture():
    queries={'items':[{'query_id':f'F{i:02d}','group':'AI_authored_paraphrase'} for i in range(11,21)]}
    spec={'scope':'synthetic_test_only','methods':['bm25'],'top_k':5,'limitations':[],
        'cases':[{'query_id':q['query_id'],'source_categories':['博物馆']} for q in queries['items']]}
    records={str(i):{'source_tags':{}} for i in range(6)}
    facts={str(i):{'category':{'status':'supported','value':'公园' if i<5 else '博物馆','evidence':[{'synthetic':True}]}} for i in range(6)}
    ranking=[{'poi_id':str(i),'rank':i+1,'score':0.0} for i in range(5)]
    observations=[{'phase':'measurement','method':'bm25','query_id':q['query_id'],'repeat':r,'results':copy.deepcopy(ranking)} for q in queries['items'] for r in range(5)]
    return spec,queries,records,facts,observations


def test_repeated_rankings_count_once_and_gate_does_not_backfill():
    result=summarize(*diagnostic_fixture())
    counts=result['methods']['bm25']
    assert counts['queries']==10 and counts['returned_slots']==50
    assert counts['supported_slots']==0 and counts['empty_after_gate_queries']==10
    assert all(r['supported_target_pool_size']==1 and not r['gated_ids_in_original_order'] for r in result['cases'])


def test_diagnostic_rejects_a_changed_repeat_instead_of_choosing_one():
    args=diagnostic_fixture();args[-1][1]['results'][0]['score']=1.0
    with pytest.raises(ValueError,match='not stable'):summarize(*args)
