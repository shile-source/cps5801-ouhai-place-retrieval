"""One guarded new benchmark run; no labels, old results, or runtime code edited."""
import argparse,hashlib,itertools,json,math,platform,shutil,time
from pathlib import Path
from statistics import mean
from urllib.request import urlopen
import psutil
from src.demo.server import SearchEngine
from src.demo.runtime_policy import validated,FILES
from src.evaluation.external_poi import score_judged_pool,paired_cluster_interval

ROOT=Path(__file__).resolve().parents[1];JOB=ROOT/'outputs/pointrec_experiment_20261203'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--fresh-workstation',action='store_true');args=parser.parse_args()
    spec=json.loads((JOB/'protocol.json').read_text(encoding='utf-8'));queries=json.loads((JOB/'queries.json').read_text(encoding='utf-8'))
    for name,key in [('corpus.json','corpus_sha256'),('queries.json','queries_sha256')]:
        if sha(JOB/name)!=spec[key]:raise ValueError('Frozen benchmark inputs changed')
    if (ROOT/'data/clean/activity_review_v0_6_20261126/poi_candidates.json').exists():
        if not validated():raise ValueError('Current healthy runtime receipt not valid; no model retry')
    elif not args.fresh_workstation or (ROOT/'outputs/residency_repair_20261127/runtime_stop.json').exists():
        raise ValueError('Public checkout requires explicit fresh-workstation one-load check with no prior stop')
    if (JOB/'runtime_stop.json').exists() or (JOB/'single_run_claim.json').exists():raise ValueError('Earlier benchmark run exists; no automatic retry')
    try:
        with urlopen('http://127.0.0.1:8770/api/status',timeout=5) as f:live=json.load(f)
        if live['active_dense_backend'] is not None:raise ValueError('Live demo has active dense worker; wait for healthy idle release')
    except OSError as e:
        from urllib.error import URLError
        reason=e.reason if isinstance(e,URLError) else e
        if not isinstance(reason,ConnectionRefusedError):raise
    workers=[p.pid for p in psutil.process_iter(['cmdline']) if 'src.demo.encoder_worker' in (p.info['cmdline'] or [])]
    if workers:raise ValueError('A model worker is already running; do not displace it')
    if shutil.disk_usage('C:/').free<5*1024**3 or shutil.disk_usage('D:/').free<10*1024**3:raise ValueError('Space preflight failed')
    protected=[*(ROOT/f for f in FILES),ROOT/'data/labels/pilot_human_v0_1_20261102/human_actions.jsonl',ROOT/'data/labels/adjudication_first_rater_12_v1_20261126/decisions.jsonl',ROOT/'data/labels/user30_activity151_spotcheck_v1_20261127/decisions.jsonl']
    originals={str(p.relative_to(ROOT)):sha(p) for p in protected if p.exists()}
    with (JOB/'single_run_claim.json').open('x',encoding='utf-8') as f:json.dump({'authorization':'User explicitly requested resolving evaluation gap using public already-labeled data, 3 December 2026','protocol_sha256':sha(JOB/'protocol.json'),'maximum_model_loads':1,'automatic_retries':0,'protected_originals':originals},f,indent=2)
    engine=SearchEngine(JOB/'corpus.json',JOB,min_c_gib=5,encoder_enabled=True,allow_bge=True,safe_streaming=True,dense_precision='float16',dense_idle_seconds=60,stop_checkpoint=JOB/'runtime_stop.json')
    state={'status':'running','new_human_labels':0,'scope':spec['purpose'],'model_loads':0};rows=[];pids=[]
    try:
        # Compute lexical rankings on exactly the per-query judged pool. IDF is from the same shared union profile corpus.
        lexical={}
        for q in queries:
            allowed=set(q['eligible_ids']);lexical[q['query_id']]={}
            for method,obj in [('keyword',engine.keyword),('bm25',engine.bm25)]:
                began=time.perf_counter();results=obj.search(q['text'],len(allowed),predicate=lambda p:p.poi_id in allowed)
                lexical[q['query_id']][method]={'ranking':[r.poi_id for r in results],'search_ms':(time.perf_counter()-began)*1000,'scores':[r.score for r in results]}
                score_judged_pool(lexical[q['query_id']][method]['ranking'],q['grades'])
        (JOB/'lexical_rankings.json').write_text(json.dumps(lexical,indent=2),encoding='utf-8')
        print('Lexical rankings saved; one guarded BGE-M3 load starting.',flush=True)
        with engine.lock:
            engine.worker_backend='bge_m3';load_ms=engine._load_encoder('bge_m3');state['model_loads']=1
            pids=[engine.worker.pid,*[p.pid for p in psutil.Process(engine.worker.pid).children(recursive=True)]]
            dense_config=engine.worker_info
            if dense_config['documents_truncated_at_128']!=0:raise ValueError('Shared document budget failed')
            engine.last_dense_activity=time.monotonic()
        for index,q in enumerate(queries):
            with engine.lock:
                engine.storage_guard();engine.worker.stdin.write(json.dumps({'query':q['text'],'top_k':len(q['eligible_ids']),'eligible_ids':q['eligible_ids']},ensure_ascii=False)+'\n');engine.worker.stdin.flush();message=engine._receive();engine.storage_guard();engine.last_dense_activity=time.monotonic()
            if message.get('type')!='result':raise ValueError('Dense result missing')
            raw=lexical[q['query_id']];raw['bge_m3']={'ranking':[r['poi_id'] for r in message['rows']],'scores':[r['score'] for r in message['rows']],'search_ms':message['search_ms']}
            scores={m:score_judged_pool(raw[m]['ranking'],q['grades']) for m in spec['methods']}
            row={'query_id':q['query_id'],'intent_group':q['intent_group'],'main_category':q['main_category'],'pool_size':len(q['grades']),'runs':raw,'scores':scores}
            rows.append(row)
            with (JOB/'observations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
            print('Completed benchmark query',index+1,'/',len(queries),flush=True)
        metrics=list(rows[0]['scores'][spec['methods'][0]]);summary={}
        for metric in metrics:
            valid=[r for r in rows if all(r['scores'][m][metric] is not None for m in spec['methods'])]
            summary[metric]={'query_ids':[r['query_id'] for r in valid],'n':len(valid),'means':{m:mean(r['scores'][m][metric] for r in valid) if valid else None for m in spec['methods']}}
        intervals={a+'__minus__'+b:{metric:paired_cluster_interval(rows,a,b,metric) for metric in metrics} for a,b in itertools.combinations(spec['methods'],2)}
        qmap={q['query_id']:q for q in queries};sensitivity={}
        for method in spec['methods']:
            ss=[score_judged_pool(row['runs'][method]['ranking'],qmap[row['query_id']]['vote_code_sensitivity_grades']) for row in rows]
            sensitivity[method]={metric:mean(s[metric] for s in ss if s[metric] is not None) if any(s[metric] is not None for s in ss) else None for metric in metrics}
        report={'scope':spec['purpose'],'protocol_sha256':sha(JOB/'protocol.json'),'new_human_labels':0,'query_count':len(rows),'distinct_source_requests':spec['distinct_source_requests'],'summary':summary,'paired_cluster_bootstrap':intervals,'vote_tie_code_sensitivity':sensitivity,'dense_configuration':dense_config,'cold_load_ms':load_ms,'latency_note':'single query measurements; no speed superiority claim from this benchmark','hardware':platform.platform(),'limitations':spec['limits'],'does_not_establish_local_Chinese_effectiveness':True}
        (JOB/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        state.update(status='completed',queries=len(rows),observations_sha256=sha(JOB/'observations.jsonl'))
    except Exception as e:
        state.update(status='stopped_no_retry',error=str(e));engine._record_failure('bge_m3',e);raise
    finally:
        engine.close()
        deadline=time.monotonic()+8
        while any(psutil.pid_exists(pid) for pid in pids) and time.monotonic()<deadline:time.sleep(.2)
        state['worker_pids']=pids
        state['model_processes_exited']=all(not psutil.pid_exists(pid) for pid in pids)
        state['protected_originals_unchanged']=all(sha(ROOT/p)==digest for p,digest in originals.items())
        state['c_free_bytes']=shutil.disk_usage('C:/').free;state['d_free_bytes']=shutil.disk_usage('D:/').free
        (JOB/'status.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    if not state['model_processes_exited'] or not state['protected_originals_unchanged']:raise ValueError('Final preservation/process-exit audit failed')
    print(json.dumps(state),flush=True)

if __name__=='__main__':main()
