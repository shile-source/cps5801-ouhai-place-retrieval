"""Independently audit saved benchmark arithmetic and delayed process shutdown."""
import hashlib,json,math
from pathlib import Path
from statistics import mean
import psutil
from sklearn.metrics import ndcg_score

ROOT=Path(__file__).resolve().parents[1];JOB=ROOT/'outputs/pointrec_experiment_20261203'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    spec=json.loads((JOB/'protocol.json').read_text(encoding='utf-8'));queries=json.loads((JOB/'queries.json').read_text(encoding='utf-8'));summary=json.loads((JOB/'summary.json').read_text(encoding='utf-8'))
    observations=[json.loads(x) for x in (JOB/'observations.jsonl').read_text(encoding='utf-8').splitlines()];qm={q['query_id']:q for q in queries}
    assert len(observations)==40 and {r['query_id'] for r in observations}==set(qm)
    assert sha(JOB/'corpus.json')==spec['corpus_sha256'] and sha(JOB/'queries.json')==spec['queries_sha256']
    for row in observations:
        q=qm[row['query_id']];grades=q['grades'];relevant={pid for pid,g in grades.items() if g==3}
        for method,run in row['runs'].items():
            ranking=run['ranking'];assert set(ranking)==set(grades) and len(ranking)==len(grades)
            # Independent library implementation: relevance order given by a strict ordinal ranking.
            ndcg=float(ndcg_score([[grades[p] for p in ranking]],[list(range(len(ranking),0,-1))],k=5,ignore_ties=True))
            p3=len(set(ranking[:3])&relevant)/3
            rr=1/(min([ranking.index(p)+1 for p in relevant])) if relevant else 0
            recall=len(set(ranking[:5])&relevant)/len(relevant) if relevant else None
            for metric,actual in [('ndcg_at_5',ndcg),('precision_at_3',p3),('mrr_judged_pool',rr),('recall_at_5_judged_pool',recall)]:
                saved=row['scores'][method][metric]
                assert (actual is None and saved is None) or math.isclose(actual,saved,abs_tol=1e-12)
    for metric,stat in summary['summary'].items():
        common=[r for r in observations if all(r['scores'][m][metric] is not None for m in spec['methods'])]
        assert [r['query_id'] for r in common]==stat['query_ids']
        for method in spec['methods']:assert math.isclose(mean(r['scores'][method][metric] for r in common),stat['means'][method],abs_tol=1e-12)
    claim=json.loads((JOB/'single_run_claim.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT/p)==h for p,h in claim['protected_originals'].items())
    samples=[json.loads(x) for x in (JOB/'runtime_telemetry.jsonl').read_text(encoding='utf-8').splitlines()]
    pids={r['worker_pid'] for r in samples if 'worker_pid' in r};alive=[pid for pid in pids if psutil.pid_exists(pid)]
    assert not alive
    assert not [p.pid for p in psutil.process_iter(['cmdline']) if 'src.demo.encoder_worker' in (p.info['cmdline'] or [])]
    result={'status':'saved_arithmetic_and_delayed_shutdown_verified','queries':40,'rankings':120,'ndcg_reference':'scikit-learn ndcg_score, native linear grades, k=5','all_other_metrics_independently_recomputed':True,
            'source_bindings_unchanged':True,'protected_originals_unchanged':True,'model_processes_exited_at_followup':True,'observed_worker_pids':sorted(pids),
            'earlier_exit_check':'Runner completed rankings/summary but immediate shutdown check returned false; original status/error preserved. Follow-up checks prove recorded worker PIDs and all project model workers absent. No model rerun.',
            'resource_samples':len(samples),'minimum_c_free_bytes':min(r['c_free_bytes'] for r in samples),'maximum_c_decline_bytes':max(max(0,(r.get('baseline_c_bytes') or r['c_free_bytes'])-r['c_free_bytes']) for r in samples),
            'summary_sha256':sha(JOB/'summary.json'),'observations_sha256':sha(JOB/'observations.jsonl'),'new_model_loads':0,'new_human_labels':0}
    (JOB/'completion_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))

if __name__=='__main__':main()
