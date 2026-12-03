import json
from data import JOBS,CANDIDATES,GOLD,FACTS,OFFLINE_RECIPE

def search(job, memory=False, recipe=False, calibrated=False):
    j=JOBS[job]
    # AI-job clarified facts only become available after explicit confirmation.
    has_fact=memory and (job!='ai' or calibrated)
    targets=j['confirmed'] if has_fact else j['initial']
    # A local heuristic only: recipe enables search beyond literal job family.
    def score(c):
        matched=set(c['keywords'])&set(targets)
        if not recipe and not (set(c['keywords'])&set(j['initial'])): return -1
        return len(matched)
    eligible=[c for c in CANDIDATES if score(c)>0]
    ordered=sorted(eligible,key=lambda c:(-score(c),c['id']))[:4]
    return {'strategy':'项目证据检索（手写离线规则）' if recipe else '岗位关键词检索（离线规则）','targets':targets,'sources':(['J-'+job] if has_fact else ['公开 JD']),'candidates':[{'id':c['id'],'title':c['title'],'evidence':c['evidence'],'matched':[x for x in targets if x in c['keywords']],'unknown':[x for x in targets if x not in c['keywords']]} for c in ordered]}

def interview(job,candidate,memory,recipe,calibrated):
    c=next(c for c in CANDIDATES if c['id']==candidate); j=JOBS[job]
    targets=j['confirmed'] if memory and (job!='ai' or calibrated) else j['initial']
    questions=[]
    for skill in targets:
        stated=skill in c['keywords']
        q=(f'简历中提到「{c["evidence"]}」。请以一个具体项目说明{skill}的个人贡献、证据和结果如何验证。' if stated else f'是否有与{skill}相关的项目？请描述场景、你的行动、结果及可核实证据；没有相关经历可直接说明。') if recipe else f'请介绍与{skill}有关的工作经历。'
        questions.append({'topic':skill,'status':'简历自述，待验证' if stated else '尚无明确证据','question':q,'followup':'指标如何定义？有哪些备选方案？如何证明结果与个人行动相关？' if recipe else '请进一步介绍。','criteria':'具体任务、个人贡献、可核实的过程或结果；不要求单一形式的证据。'})
    return {'candidate':c,'duration':45,'questions':questions,'note':'所有问题仅用于人工面试；不是候选人能力判定。'}

def evaluate(job, calibrated=True):
    out=[]
    for name,m,r in [('Baseline',False,False),('Memory only',True,False),('Recipe only',False,True),('Both',True,True)]:
        result=search(job,m,r,calibrated); ids={c['id'] for c in result['candidates']}; hit=len(ids&GOLD[job]); out.append({'group':name,'hits':hit,'total':len(GOLD[job]),'precision':hit/len(ids) if ids else 0,'recall':hit/len(GOLD[job]),'ids':sorted(ids)})
    return out
