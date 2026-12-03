"""CPU-only arithmetic reproduction from saved ranks and upstream published qrels."""
import hashlib,json,math
from pathlib import Path
from statistics import mean
from src.evaluation.external_poi import score_judged_pool,paired_cluster_interval
ROOT=Path(__file__).resolve().parents[1]
def main():
    protocol=json.loads((ROOT/'configs/pointrec_external_20261203.json').read_text(encoding='utf-8'))
    raw=ROOT/'outputs/public_benchmark_review_20261203/qrels.trec'
    if hashlib.sha256(raw.read_bytes()).hexdigest()!=protocol['qrels_sha256']:raise ValueError('Pinned upstream qrels changed')
    grades={q:{} for q in protocol['query_ids']}
    for line in raw.read_text(encoding='utf-8').splitlines():
        q,_,pid,g=line.split()
        if q in grades:grades[q][pid]=int(g)
    observations=[json.loads(line) for line in (ROOT/'results/pointrec_observations_20261203.jsonl').read_text(encoding='utf-8').splitlines()]
    summary=json.loads((ROOT/'results/pointrec_summary_20261203.json').read_text(encoding='utf-8'))
    if len(observations)!=40 or {r['query_id'] for r in observations}!=set(grades):raise ValueError('Expected all40 frozen requests')
    for row in observations:
        for method,run in row['runs'].items():
            score=score_judged_pool(run['ranking'],grades[row['query_id']])
            for metric,value in score.items():
                saved=row['scores'][method][metric]
                if (value is None)!=(saved is None) or (value is not None and not math.isclose(value,saved,abs_tol=1e-12)):raise ValueError('Per-query arithmetic mismatch')
    for metric,saved in summary['summary'].items():
        rows=[r for r in observations if all(r['scores'][m][metric] is not None for m in protocol['methods'])]
        if [r['query_id'] for r in rows]!=saved['query_ids']:raise ValueError('Metric denominators differ')
        for method in protocol['methods']:
            if not math.isclose(mean(r['scores'][method][metric] for r in rows),saved['means'][method],abs_tol=1e-12):raise ValueError('Summary arithmetic mismatch')
    for name,metrics in summary['paired_cluster_bootstrap'].items():
        a,b=name.split('__minus__')
        for metric,saved in metrics.items():
            if paired_cluster_interval(observations,a,b,metric)!=saved:raise ValueError('Paired group interval mismatch')
    print(json.dumps({'status':'all120_saved_rankings_and_cluster_intervals_recomputed','new_model_inference':False,'new_human_labels':0,'scope':protocol['purpose']}))
if __name__=='__main__':main()
