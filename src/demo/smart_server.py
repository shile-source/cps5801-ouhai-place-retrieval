"""Loopback product facade over the unchanged guarded research search service."""
import argparse
from datetime import datetime
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from src.demo.server import ROOT,validate_request
from src.retrieval.recommendation import recommend,plan_query,VERSION


class RemoteEngine:
    def __init__(self,port,corpus,facts_binding=None):
        if type(port) is not int or not 1024<=port<=65535:raise ValueError('Local backend port required')
        self.url=f'http://127.0.0.1:{port}'
        path=Path(corpus).resolve()
        if not path.is_relative_to(ROOT/'data/clean'):raise ValueError('Project clean snapshot required')
        self.corpus_hash=hashlib.sha256(path.read_bytes()).hexdigest()
        self.records={r['poi_id']:r for r in json.loads(path.read_text(encoding='utf-8'))}
        from src.data.fact_store import load_bound_facts
        if facts_binding is None:raise ValueError('An exact source-facts binding is required')
        self.source_facts=load_bound_facts(facts_binding,path,ROOT)
        self.status()
    def request(self,path,value=None):
        request=Request(self.url+path,data=None if value is None else json.dumps(value,ensure_ascii=False).encode('utf-8'),
            headers={'Content-Type':'application/json','Origin':self.url})
        try:
            with urlopen(request,timeout=155) as response:return json.load(response)
        except HTTPError as error:
            body=json.load(error);raise RuntimeError(body.get('error','本机检索失败')) from error
    def status(self):
        value=self.request('/api/status')
        if value['corpus_sha256']!=self.corpus_hash or value['candidate_count']!=len(self.records):
            raise ValueError('Backend corpus changed; stop instead of mixing snapshots')
        return {**value,'smart_pipeline_version':VERSION}
    def search(self,method,query,top_k,constraints):
        self.status();value=self.request('/api/search',{'method':method,'query':query,'top_k':top_k,'constraints':constraints})
        if value.get('corpus_sha256')!=self.corpus_hash or value.get('live_computation') is not True or value.get('saved_results_used') is not False:
            raise ValueError('Expected current live backend computation')
        return value


def handler(engine,run_dir):
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,value,kind='application/json; charset=utf-8'):
            body=value if isinstance(value,bytes) else json.dumps(value,ensure_ascii=False,allow_nan=False).encode('utf-8')
            self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://tile.openstreetmap.org; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers();self.wfile.write(body)
        def local(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
        def do_GET(self):
            if not self.local():self.send(403,{'error':'Local host required'});return
            try:
                files={'/':('smart.html','text/html; charset=utf-8'),'/smart.js':('smart.js','application/javascript; charset=utf-8'),
                    '/map.css':('map.css','text/css; charset=utf-8'),'/smart.css':('smart.css','text/css; charset=utf-8')}
                for name,kind in [('leaflet.js','application/javascript'),('leaflet.css','text/css'),('LICENSE','text/plain')]:
                    files['/vendor/leaflet-1.9.4/'+name]=('vendor/leaflet-1.9.4/'+name,kind)
                if self.path in files:
                    file,kind=files[self.path];self.send(200,(Path(__file__).parent/file).read_bytes(),kind)
                elif self.path=='/api/status':self.send(200,engine.status())
                elif self.path=='/api/places':self.send(200,engine.request('/api/places'))
                elif self.path=='/compare':
                    self.send_response(302);self.send_header('Location',engine.url+'/compare');self.end_headers()
                else:self.send(404,{'error':'Not found'})
            except Exception as error:self.send(503,{'error':str(error),'model_retry':False})
        def do_POST(self):
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=8192 or self.headers.get_content_type()!='application/json':raise ValueError('Bounded JSON required')
                body=self.rfile.read(size)
                if not self.local() or self.headers.get('Origin',f'http://{self.headers.get("Host")}')!=f'http://{self.headers.get("Host")}':
                    self.send(403,{'error':'Only same-origin loopback requests allowed'});return
                value=json.loads(body)
                if not isinstance(value,dict):raise ValueError('JSON object required')
                if self.path=='/api/plan':self.send(200,plan_query(value.get('query'),list(engine.records.values())));return
                if self.path!='/api/recommend':self.send(404,{'error':'Not found; no human scoring or model-retry route'});return
                method,query=validate_request(value)
                for flag in ('confirm_text_constraints','allow_unverified'):
                    if flag in value and type(value[flag]) is not bool:raise ValueError('Explicit boolean choice required')
                result=recommend(engine,query,method,top_k=value.get('top_k',10),constraints=value.get('constraints'),
                    confirm_text_constraints=value.get('confirm_text_constraints',False),allow_unverified=value.get('allow_unverified',False))
                with (run_dir/'recommendations.jsonl').open('a',encoding='utf-8') as file:file.write(json.dumps(result,ensure_ascii=False,allow_nan=False)+'\n')
                self.send(200,result)
            except (ValueError,UnicodeError,TypeError) as error:self.send(400,{'error':str(error)})
            except Exception as error:self.send(503,{'error':str(error),'saved_results_used':False,'automatic_retry':False})
        def log_message(self,*args):pass
    return Handler


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8780);parser.add_argument('--backend-port',type=int,default=8770)
    parser.add_argument('--facts-binding',type=Path,required=True)
    parser.add_argument('--corpus',type=Path,default=ROOT/'data/clean/activity_review_v0_6_20261126/poi_candidates.json');args=parser.parse_args()
    job=ROOT/'outputs'/('smart_demo_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));job.mkdir()
    engine=RemoteEngine(args.backend_port,args.corpus,args.facts_binding)
    server=ThreadingHTTPServer(('127.0.0.1',args.port),handler(engine,job))
    startup={'url':f'http://127.0.0.1:{args.port}/','backend_url':engine.url,'run_dir':str(job),'corpus_sha256':engine.corpus_hash,'pipeline_version':VERSION}
    (job/'startup.json').write_text(json.dumps(startup,indent=2),encoding='utf-8');print(json.dumps(startup),flush=True)
    try:server.serve_forever()
    finally:server.server_close()


if __name__=='__main__':main()
