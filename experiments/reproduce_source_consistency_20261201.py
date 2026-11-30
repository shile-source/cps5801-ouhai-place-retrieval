"""Recompute the post-hoc source diagnostic from frozen public observations."""
import argparse
import hashlib
import json
from pathlib import Path
from src.data.fact_store import load_bound_facts
from src.evaluation.source_consistency import summarize
ROOT=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--record',action='store_true');args=parser.parse_args()
    p=ROOT/'configs/source_consistency_diagnostic_20261201.json';spec=json.loads(p.read_text(encoding='utf-8'))
    for field in ('corpus','queries','observations'):
        assert digest(ROOT/spec[field+'_path'])==spec[field+'_sha256'],'Frozen input changed'
    records={r['poi_id']:r for r in json.loads((ROOT/spec['corpus_path']).read_text(encoding='utf-8'))}
    facts=load_bound_facts(ROOT/spec['facts_binding'],ROOT/spec['corpus_path'],ROOT)
    queries=json.loads((ROOT/spec['queries_path']).read_text(encoding='utf-8'))
    observations=[json.loads(line) for line in (ROOT/spec['observations_path']).read_text(encoding='utf-8').splitlines()]
    result=summarize(spec,queries,records,facts,observations)
    result['input_sha256']={k:spec[k] for k in spec if k.endswith('_sha256')}
    result['analysis_spec_sha256']=digest(p)
    target=ROOT/'results/source_consistency_20261201.json'
    if args.record:
        with target.open('x',encoding='utf-8') as file:json.dump(result,file,ensure_ascii=False,indent=2);file.write('\n')
    else:
        expected=json.loads(target.read_text(encoding='utf-8'));assert result==expected,'Saved diagnostic changed'
    print(json.dumps({k:v for k,v in result.items() if k not in ('cases','limitations')},ensure_ascii=False))
if __name__=='__main__':main()
