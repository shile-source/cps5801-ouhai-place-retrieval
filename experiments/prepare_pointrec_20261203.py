"""Private external benchmark preparation; no relabeling or model inference."""
import hashlib,json,zipfile
from pathlib import Path
from collections import Counter
from tokenizers import Tokenizer

ROOT=Path(__file__).resolve().parents[1]
JOB=ROOT/'outputs/public_benchmark_review_20261203'
OUT=ROOT/'outputs/pointrec_experiment_20261203'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=True)
    if (OUT/'protocol.json').exists():raise ValueError('Frozen protocol already exists; preserve it')
    needs=json.loads((JOB/'infoneeds.json').read_text(encoding='utf-8'))
    selected=sorted(needs,key=lambda q:hashlib.sha256(('5801|'+q).encode()).hexdigest())[:40]
    initial_selection=list(selected)
    qrels={q:{} for q in needs}
    all_qrels={}
    for line in (JOB/'qrels.trec').read_text(encoding='utf-8').splitlines():
        q,_,p,g=line.split();all_qrels[q,p]=int(g)
        if q in qrels:qrels[q][p]=int(g)
    # Independently reproduce the publisher's vote-consolidation rule.
    min_votes=999;vote_pairs=0;majority_tie_differences=0;code_grades={}
    for line in (JOB/'assessments.tsv').read_text(encoding='utf-8').splitlines():
        q,p,scores=line.split('\t');scores=[int(v) for v in scores.split()]
        min_votes=min(min_votes,len(scores));counts=Counter(scores);diff=max(scores)-min(scores)
        if diff<=1:g=counts.most_common()[0][0]
        elif diff==2:g=round(sum(scores)/len(scores))
        elif len(scores)>=5 and len(scores)-counts.most_common()[0][1]<=1:g=counts.most_common()[0][0]
        else:g=int(round(sum(scores)/len(scores)))
        code_grades[q,p]=g
        if all_qrels[q,p]!=g:
            tied=[v for v,count in counts.items() if count==max(counts.values())]
            if diff<=1 and len(tied)>1 and all_qrels[q,p] in tied:majority_tie_differences+=1
            else:raise ValueError('Unexplained disagreement between published qrels and raw votes')
        vote_pairs+=1
    archive=JOB/'pointrec-source.zip';receipt=json.loads((JOB/'archive_receipt.json').read_text(encoding='utf-8'))
    if sha(archive)!=receipt['sha256']:raise ValueError('Downloaded archive changed')
    tree=json.loads((JOB/'tree.json').read_text(encoding='utf-8'));expected={x['path']:x['sha'] for x in tree['tree'] if x['type']=='blob'}
    wanted={p for pool in qrels.values() for p in pool};found={};record_sources={}
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            rel='/'.join(name.split('/')[1:])
            if not rel.startswith('poi_dataset/') or not rel.endswith('.json'):continue
            body=z.read(name)
            if hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()!=expected[rel]:raise ValueError('Upstream Git blob mismatch')
            values=json.loads(body)
            for pid in wanted.intersection(values):
                if pid in found and found[pid]!=values[pid]:raise ValueError('Conflicting duplicated POI record')
                found[pid]=values[pid];record_sources[pid]=rel
    missing=wanted-set(found)
    unavailable={q:sorted(set(pool)-set(found)) for q,pool in qrels.items() if set(pool)-set(found)}
    selected=[q for q in sorted(needs,key=lambda q:hashlib.sha256(('5801|'+q).encode()).hexdigest()) if q not in unavailable][:40]
    if len(selected)!=40:raise ValueError('Fewer than40 complete upstream query pools; stop')
    audit={'initial_selection':initial_selection,'initial_missing_profile_pairs':{q:unavailable[q] for q in initial_selection if q in unavailable},'all_missing_poi_ids':sorted(missing),
           'excluded_whole_queries_missing_profiles':unavailable,'rule':'Before any model rankings, select first40 hash-ordered requests with every published judged POI profile available. Never drop individual graded pairs or select by grade/model result.'}
    (OUT/'upstream_coverage_audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    retained={p for q in selected for p in qrels[q]};found={p:row for p,row in found.items() if p in retained}
    tokenizer=Tokenizer.from_file(str(ROOT/'models/bge-m3/694b61558aea4ae2512ed8d0e189d5cf8adc2259/tokenizer.json'))
    def shared_text(text):
        text=' '.join(text.split());ids=tokenizer.encode(text,add_special_tokens=False).ids
        if len(ids)>126:text=tokenizer.decode(ids[:126],skip_special_tokens=True)
        # Re-encoding can change boundaries. Enforce a shared textual budget before any method.
        while len(tokenizer.encode(text,add_special_tokens=True).ids)>128:text=text.rsplit(' ',1)[0]
        return text,len(ids)>126
    corpus=[];truncated=0
    for pid,row in sorted(found.items()):
        snippets=[]
        for item in (row.get('snippets') or []):
            if isinstance(item,dict):snippets.append(' '.join(str(item.get(k) or '') for k in ('title','snippet','Title','Snippet')))
            elif isinstance(item,str):snippets.append(item)
        fields=[str(row.get(k) or '') for k in ('name','main_category','sub_categories','address','city','country_code')]+snippets
        text,clipped=shared_text('\n'.join(fields));truncated+=clipped
        if not text:raise ValueError('Empty POI profile')
        corpus.append({'poi_id':pid,'name':'','category':'','address':'','description':text,'is_synthetic':False,'source_file':record_sources[pid]})
    queries=[];query_truncated=0
    for q in selected:
        row=needs[q];text,clipped=shared_text(str(row.get('Title') or '')+'\n'+str(row.get('Description') or ''));query_truncated+=clipped
        queries.append({'query_id':q,'text':text,'intent_group':q.split('-')[0],'main_category':row['Main Category'],'eligible_ids':sorted(qrels[q]),'grades':qrels[q],
                        'vote_code_sensitivity_grades':{p:code_grades[q,p] for p in qrels[q]}})
    for name,v in [('corpus.json',corpus),('queries.json',queries)]:
        (OUT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
    protocol={'purpose':'external_English_POI_judged_pool_ranking_NOT_Ouhai_Chinese_effectiveness','status':'frozen_before_new_model_rankings',
      'dataset':'POINTREC SIGIR2021','repository':'https://github.com/iai-group/sigir2021-pointrec','commit':receipt['commit'],
      'selection':'first40 ascending SHA256(5801|query_id) among queries with complete upstream POI profiles; frozen before model rankings; no grade/outcome-based filtering; whole excluded queries recorded','query_ids':selected,
      'upstream_coverage_audit_sha256':sha(OUT/'upstream_coverage_audit.json'),
      'methods':['keyword','bm25','bge_m3'],'model_id':'BAAI/bge-m3','revision':'694b61558aea4ae2512ed8d0e189d5cf8adc2259','precision':'float16','max_length':128,'batch_size':4,
      'candidate_policy':'All published judged candidates for each selected query; rank their full permutation. No unjudged documents added or imputed.',
      'profile_fields':['name','main_category','sub_categories','address','city','country_code','snippets.title','snippets.snippet'],
      'excluded_from_profile':['qrels','votes','query annotations','rating','review_count','price','positive/negative examples'],
      'text_budget':'same pre-truncated text for every method; <=128 BGE tokenizer tokens including special tokens',
      'grade_scale':[0,1,2,3],'gain':'linear_native_grade_matching_TREC_ndcg','binary_threshold':3,
      'metrics':['ndcg_at_5','precision_at_3','mrr_judged_pool','recall_at_5_judged_pool'],
      'undefined_metrics':'null; use identical non-null query intersection across methods',
      'bootstrap':{'unit':'original source-request ID prefix; related city variants stay together','paired':True,'repeats':10000,'seed':5801},
      'corpus_sha256':sha(OUT/'corpus.json'),'queries_sha256':sha(OUT/'queries.json'),'qrels_sha256':sha(JOB/'qrels.trec'),
      'raw_vote_audit':{'pairs':vote_pairs,'minimum_votes':min_votes,'all_non_tie_cases_reproduced_exactly':True,'majority_tie_code_differences':majority_tie_differences,
                        'primary_labels':'published qrels unchanged','sensitivity':'rerun metrics on provided-code first-occurrence tie consolidation; no model rerun'},
      'query_count':len(queries),'distinct_source_requests':len({q['intent_group'] for q in queries}),'unique_candidates':len(corpus),'judged_pairs':sum(len(q['grades']) for q in queries),
      'truncated_documents':truncated,'truncated_queries':query_truncated,'new_human_judgments':0,
      'limits':['English external benchmark, not new Chinese Ouhai labels','Judged-pool reranking, not full-city retrieval; pool selection can favor original systems','Pretrained-model data overlap unknown; not a newly unseen held-out claim','No model tuning or winner-driven selection','Repository has no explicit blanket license; raw data retained privately, not republished','Does not fulfill the original plan of two newly recruited local raters; method change must be disclosed'],
      'model_run_budget':{'maximum_loads':1,'automatic_retries':0,'c_min_gib':5,'d_min_gib':10,'c_decline_limit_gib':1}}
    (OUT/'protocol.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:protocol[k] for k in ('query_count','unique_candidates','judged_pairs','raw_vote_audit','truncated_documents','truncated_queries')}),flush=True)

if __name__=='__main__':main()
