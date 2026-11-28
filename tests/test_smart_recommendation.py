import copy
from pathlib import Path
import json
from http.server import ThreadingHTTPServer
import threading
from urllib.error import HTTPError
from urllib.request import Request,urlopen
import pytest
from src.retrieval.recommendation import recommend,plan_query,evaluate_record
from src.demo.smart_server import handler


def record(pid,category,**extra):
    return dict(poi_id=pid,name='合成'+pid,category=category,address='',description='',**extra)


class FakeEngine:
    def __init__(self,records):self.records={r['poi_id']:r for r in records};self.calls=[];self.raw=None
    def search(self,method,query,top_k,constraints):
        self.calls.append((method,query,top_k,constraints))
        self.raw={'query':query,'method':method,'results':[{'poi_id':r['poi_id'],'rank':i+1,'score':float(9-i),**r} for i,r in enumerate(self.records.values())],
            'live_computation':True,'saved_results_used':False,'search_ms':1,'load_ms':0,'corpus_sha256':'synthetic'}
        return copy.deepcopy(self.raw)


def test_primary_purpose_removes_irrelevant_similarity_and_keeps_partial_evidence():
    engine=FakeEngine([record('park','公园'),record('book','百姓书屋')])
    value=recommend(engine,'找座位充足的书屋，希望藏书丰富','bm25')
    assert [r['poi_id'] for r in value['results']]==['book']
    assert value['primary_nonmatches_removed']==1 and engine.calls[0][2]==2
    assert value['results'][0]['recommendation']['unverified']
    assert engine.raw['results'][0]['poi_id']=='park'  # Frozen/raw rankings remain separate.
    value=recommend(engine,'希望有绿植园林，优先选择可以野餐的地方','bm25')
    assessment=value['results'][0]['recommendation']
    assert value['results'][0]['poi_id']=='park' and assessment['unverified']
    assert not any('已确认野餐' in s for s in assessment['primary_support'])
    assert not any('野餐' in s for s in assessment['preference_support'])
    assert any('野餐' in s for s in assessment['commonsense_inference'])


def test_date_can_include_sport_and_reading_but_never_promises_ambience():
    engine=FakeEngine([record('sport','运动场',source_tags={'sport':'basketball'}),record('book','城市书房'),record('park','公园')])
    value=recommend(engine,'想约会，最好能一起打篮球','bm25')
    assert value['plan']['primary']==['date'] and value['results'][0]['poi_id']=='sport'
    assert value['results'][0]['recommendation']['commonsense_inference']
    assert not any('约会' in s for s in value['results'][0]['recommendation']['primary_support'])
    assert any(row['poi_id']=='book' for row in value['results'])


def test_negation_facility_head_specific_sports_and_relative_quantity_order():
    rows=[record('park','公园'),record('ball','运动场',source_tags={'sport':'basketball'}),record('other','运动场',source_tags={'sport':'tennis'})]
    assert plan_query('找有篮球场的公园',rows)['primary']==['green']
    assert plan_query('想运动不要公园',rows)['primary']==['sport']
    assert [r['poi_id'] for r in recommend(FakeEngine(rows),'不要公园，只找篮球场','bm25')['results']]==['ball']
    a=record('a','城市书房');a['description']='座位数：20；藏书量：12000'
    b=record('b','百姓书屋');b['description']='座位数：60；藏书量：10000'
    assert recommend(FakeEngine([a,b]),'优先找座位充足的书屋，藏书也希望丰富','bm25')['results'][0]['poi_id']=='b'


def test_explicit_unverified_or_numeric_conditions_require_confirmation_without_a_model():
    engine=FakeEngine([record('book','图书馆')])
    value=recommend(engine,'找图书馆，座位至少40','bm25')
    assert value['needs_confirmation'] and not engine.calls
    value=recommend(engine,'找必须免费开放的公园','bge_m3')
    assert value['needs_confirmation'] and not engine.calls
    value=recommend(engine,'找必须免费开放的公园','bm25',allow_unverified=True)
    assert value['unverified_hard_conditions_explicitly_relaxed']
    assert recommend(engine,'找个好地方','bge_m3')['needs_confirmation']


def test_facade_is_local_and_has_no_human_or_automatic_model_retry_route(tmp_path):
    engine=FakeEngine([record('park','公园')])
    server=ThreadingHTTPServer(('127.0.0.1',0),handler(engine,tmp_path));thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}'
    def post(path,origin=None):
        headers={'Content-Type':'application/json','Origin':origin or base}
        return urlopen(Request(base+path,data=json.dumps({'query':'找公园','method':'bm25'}).encode(),headers=headers),timeout=3)
    try:
        with post('/api/recommend') as response:assert json.load(response)['results'][0]['poi_id']=='park'
        with pytest.raises(HTTPError) as error:post('/api/decision')
        assert error.value.code==404
        with pytest.raises(HTTPError) as error:post('/api/recommend','https://foreign.invalid')
        assert error.value.code==403
    finally:server.shutdown();server.server_close();thread.join(timeout=3)


def test_port_probe_distinguishes_listening_and_refused_loopback():
    import socket
    from src.demo.port_probe import probe
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0));port=listener.getsockname()[1];listener.listen()
        assert probe(port)==0
    assert probe(port)==1


def test_conflicting_category_cannot_be_promoted_to_supported_purpose():
    item=record('conflict','商业区域')
    facts={'category':{'status':'conflicting','value':None}}
    assert evaluate_record(plan_query('想逛街',[item]),item,facts)['fit']==0
    plan=plan_query('我想去'+item['name'],[item])
    assessed=evaluate_record(plan,item,facts)
    assert assessed['fit']==2 and any('冲突' in s for s in assessed['unverified'])
