"""CPU functional reproduction on public records, never a human relevance study."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from src.demo.server import ROOT,SearchEngine
from src.retrieval.recommendation import recommend,VERSION


def run(corpus,binding,job):
    spec=json.loads((ROOT/'configs/product_function_checks_20261129.json').read_text(encoding='utf-8'))
    engine=SearchEngine(corpus,job,encoder_enabled=False,facts_binding=binding)
    observations=[]
    try:
        for case in spec['cases']:
            before=len(list(job.glob('*.jsonl')))
            result=recommend(engine,case['query'],'bm25',top_k=10,allow_unverified=case.get('allow_unverified',False))
            rows=result['results']
            if case.get('clarify'):
                assert result['needs_confirmation'] and result['model_called'] is False and not rows
            else:
                assert not result['needs_confirmation'] and rows
                assert result['live_computation'] and not result['saved_results_used']
                if 'allowed' in case:assert all(r['category'] in case['allowed'] for r in rows)
                if 'first_sport' in case:assert case['first_sport'] in engine.records[rows[0]['poi_id']]['source_tags'].get('sport','')
                if 'all_sport' in case:assert all(case['all_sport'] in engine.records[r['poi_id']]['source_tags'].get('sport','') for r in rows)
                if 'unknown_contains' in case:assert all(any(case['unknown_contains'] in t for t in r['recommendation']['unverified']) for r in rows)
                if 'inference_contains' in case:assert any(case['inference_contains'] in t for t in rows[0]['recommendation']['commonsense_inference'])
                if case.get('allow_unverified'):assert result['unverified_hard_conditions_explicitly_relaxed']
            observations.append({'case_id':case['id'],'passed':True,'needs_confirmation':result['needs_confirmation'],
                'results':[{'poi_id':r['poi_id'],'category':r['category'],'assessment':r['recommendation']} for r in rows]})
    finally:engine.close()
    return {'scope':spec['scope'],'pipeline_version':VERSION,'method':'bm25','cases_passed':len(observations),
        'cases_total':len(spec['cases']),'corpus_sha256':hashlib.sha256(Path(corpus).read_bytes()).hexdigest(),
        'spec_sha256':hashlib.sha256((ROOT/'configs/product_function_checks_20261129.json').read_bytes()).hexdigest(),
        'human_labels_created':0,'model_inference':False,'observations':observations}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--record',action='store_true');args=parser.parse_args()
    spec=json.loads((ROOT/'configs/product_function_checks_20261129.json').read_text(encoding='utf-8'))
    (ROOT/'outputs').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='product_cpu_',dir=ROOT/'outputs') as folder:
        report=run(ROOT/spec['corpus_path'],ROOT/spec['facts_binding'],Path(folder))
    target=ROOT/'results/product_function_20261129.json'
    if args.record:
        if target.exists():raise ValueError('Preserve shipped observations; no overwrite')
        target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    elif target.exists():
        assert json.loads(target.read_text(encoding='utf-8'))==report,'Recorded functional result changed'
    print(json.dumps({k:v for k,v in report.items() if k!='observations'}))


if __name__=='__main__':main()
