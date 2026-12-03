"""Fetch pinned third-party research inputs privately; never grant redistribution rights."""
import argparse,hashlib,json,shutil,time
from pathlib import Path
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1];JOB=ROOT/'outputs/public_benchmark_review_20261203'
COMMIT='67b9ea53d74172d3312a8ab83de321852009ebb8'
FILES={'README.md':'README.md','infoneeds.json':'infoneeds.json','qrels.trec':'relevance/qrels.trec','assessments.tsv':'relevance/assessments.tsv','create_qrels.py.txt':'relevance/create_qrels.py'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--metadata-only',action='store_true');args=parser.parse_args();JOB.mkdir(exist_ok=True,parents=True)
    manifest=[]
    for name,rel in FILES.items():
        path=JOB/name;url='https://raw.githubusercontent.com/iai-group/sigir2021-pointrec/'+COMMIT+'/'+rel
        if not path.exists():
            with urlopen(Request(url,headers={'User-Agent':'CPS5801-benchmark-reproduction'}),timeout=30) as response:body=response.read(8*1024**2+1)
            if len(body)>8*1024**2:raise ValueError('Metadata download size limit')
            with path.open('xb') as f:f.write(body)
        manifest.append({'file':name,'url':url,'sha256':digest(path),'bytes':path.stat().st_size})
    if not args.metadata_only:
        tree=JOB/'tree.json'
        if not tree.exists():
            with urlopen(Request('https://api.github.com/repos/iai-group/sigir2021-pointrec/git/trees/'+COMMIT+'?recursive=1',headers={'User-Agent':'CPS5801-benchmark-reproduction'}),timeout=30) as response:body=response.read(8*1024**2+1)
            if len(body)>8*1024**2:raise ValueError('Tree metadata limit')
            tree.write_bytes(body)
        archive=JOB/'pointrec-source.zip';receipt=JOB/'archive_receipt.json';url='https://codeload.github.com/iai-group/sigir2021-pointrec/zip/'+COMMIT
        if not archive.exists():
            began=time.monotonic();size=0
            with urlopen(Request(url,headers={'User-Agent':'CPS5801-benchmark-reproduction'}),timeout=45) as response,archive.open('xb') as f:
                while True:
                    b=response.read(1024**2)
                    if not b:break
                    size+=len(b)
                    if size>550*1024**2 or shutil.disk_usage(ROOT).free<10*1024**3:raise ValueError('Download bound/storage guard')
                    f.write(b)
            receipt.write_text(json.dumps({'commit':COMMIT,'url':url,'bytes':size,'sha256':digest(archive),'elapsed_seconds':time.monotonic()-began,'redistribution_authorized':False},indent=2),encoding='utf-8')
        if not receipt.exists() or json.loads(receipt.read_text(encoding='utf-8'))['sha256']!=digest(archive):raise ValueError('Archive incomplete or unbound; inspect it before any retry')
    (JOB/'reproduction_download_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({'status':'pinned_source_inputs_available','metadata_only':args.metadata_only,'raw_data_redistribution_granted':False}))
if __name__=='__main__':main()
