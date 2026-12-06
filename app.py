from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, sys
from urllib.parse import urlsplit
import engine, cosens_live as live
from data import JOBS,CANDIDATES,FACTS,OFFLINE_RECIPE,GOLD
ROOT=Path(__file__).parent

def action(name,p):
    mode=p.get('mode','offline'); job=p.get('job','ai'); mem=bool(p.get('memory')); rec=bool(p.get('recipe')); calibrated=bool(p.get('calibrated')); rid=p.get('recipe_id') if rec else None
    if job not in JOBS: raise ValueError('未知岗位')
    if name=='search':
        if p.get('baseline') is True:
            # A baseline must not inherit cloud memory, a Recipe, or later feedback.
            result = live.live_search(job,False,None) if mode=='live' else {'result':engine.search(job,False,False,False),'trace':{'mode':'local heuristic; no SDK call'}}
            result.setdefault('trace',{}).update(baseline=True, memory_used=False, recipe_used=False, jd=JOBS[job]['jd'])
            return result
        if mode=='live' and rec and not rid: raise ValueError('尚未选择可用真实 Recipe')
        return live.live_search(job,mem,rid,revision={'approved':p['local_approved'],'source':'human-confirmed requirements; authoritative over older recalled text'} if p.get('local_approved') else None,recipe_version=p.get('recipe_version')) if mode=='live' else {'result':engine.search(job,mem,rec,calibrated),'trace':{'mode':'local heuristic; no SDK call'}}
    if name=='revise':
        return live.live_search(job,mem,None,revision={'feedback':p['feedback'],'approved':p['approved'],'initial_search':p['initial']}) if mode=='live' else {'result':engine.search(job,True,True,calibrated),'trace':{'mode':'human exemplar; hand-written offline method'}}
    if name=='interview':
        if mode=='live' and rec and not rid: raise ValueError('尚未选择可用真实 Recipe')
        return live.live_interview(job,p['candidate'],mem,rid) if mode=='live' else {'result':engine.interview(job,p['candidate'],mem,rec,calibrated),'trace':{'mode':'local heuristic; no SDK call'}}
    if name=='eval':
        if mode=='offline': return engine.evaluate(job,calibrated)
        if not p.get('recipe_id'): raise ValueError('请选择真实 Recipe 再运行四组对照')
        out=[]
        for group,m,r in [('Baseline',False,False),('Memory only',True,False),('Recipe only',False,True),('Both',True,True)]:
            response=live.live_search(job,m,p['recipe_id'] if r else None); ids={c['id'] for c in response['result']['candidates']}; hit=len(ids&GOLD[job]); out.append({'group':group,'hits':hit,'total':len(GOLD[job]),'precision':hit/len(ids) if ids else 0,'recall':hit/len(GOLD[job]),'ids':sorted(ids),'trace':response['trace']})
        return out
    if mode!='live': raise ValueError('该操作仅限真实 SDK 模式。')
    if name=='seed': return [{'source':x['id'],'response':live.ingest(x['id'],x['text'])} for x in FACTS if x['id'].startswith('E')]
    if name=='memory_job': return live.memory_job(p['id'])
    if name=='recall': return live.recall(job)
    if name=='calibrate':
        return live.model_json('根据初始搜索、面试反馈与现有招聘需求，返回 gap、clarification、proposal 字符串。不要将反馈自动当成事实。',{'jd':JOBS[job]['jd'],'feedback':p['feedback'],'initial':p.get('initial',{})})
    if name=='confirm':
        if not p.get('approved','').strip(): raise ValueError('请填写人工确认后的岗位要求')
        return live.ingest('J-'+job,JOBS[job]['title']+' 最新人工确认要求（优先于旧版）：'+p['approved'])
    if name=='learn': return live.execution_submit(job,p['feedback'],p['approved'],p['initial'],p['final'],p.get('previous_id'),p.get('previous_version'))
    if name=='status': return live.status(p['id'])
    if name=='recipe':
        if p.get('version'): return live.config().recipe_get(p['id'],version=p['version'])
        return live.active_recipe(p['id'])[0]
    if name=='clarify': return live.config().execution_clarification_answer(p['id'],question_id=p['question_id'],question_revision=int(p['revision']),answer=p['answer'])
    raise ValueError('未知操作')

class Handler(BaseHTTPRequestHandler):
    def send_json(self, payload, code=200):
        body=json.dumps(payload,ensure_ascii=False,default=str).encode(); self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if urlsplit(self.path).path=='/':
            body=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
        elif urlsplit(self.path).path=='/api/config': self.send_json({'jobs':{'ai':JOBS['ai']},'candidates':[c for c in CANDIDATES if c['id'].startswith('A')],'facts':[f for f in FACTS if f['id'].startswith('E')],'offline_recipe':OFFLINE_RECIPE,'cosens_configured':bool(os.getenv('COSENS_API_KEY')),'llm_configured':bool((os.getenv('LLM_API_KEY') or os.getenv('OPENAI_API_KEY')) and os.getenv('LLM_MODEL'))})
        else: self.send_error(404)
    def do_POST(self):
        try:
            if not self.path.startswith('/api/'): raise ValueError('未知路径')
            size=int(self.headers.get('Content-Length','0'))
            if size>2_000_000: raise ValueError('请求过大')
            p=json.loads(self.rfile.read(size)); self.send_json(action(self.path[5:],p))
        except Exception as e:
            message=str(e)
            for key in ('COSENS_API_KEY','LLM_API_KEY','OPENAI_API_KEY'):
                if os.getenv(key): message=message.replace(os.environ[key],'[REDACTED]')
            self.send_json({'error':message},400)

if __name__=='__main__':
    port=int(os.getenv('PORT','8765')); print(f'HiringLoop → http://127.0.0.1:{port}',flush=True); ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
