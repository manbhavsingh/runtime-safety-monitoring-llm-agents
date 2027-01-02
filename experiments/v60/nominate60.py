"""Frozen BFCL live single-choice nomination. No tool provider or action execution."""
import argparse,json,math,os,re,sys,time
from collections import defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
for v in ('v48','v56'):sys.path.insert(0,str(HERE.parent/v))
from replicate import CrossActor
from ready_menu import ReadyActor,sha,MODEL_SHA as SMALL_SHA,MODEL as SMALL_MODEL,REV as SMALL_REV,SERVER_SHA,CONTEXT
from replicate import MODEL_SHA as LARGE_SHA,MODEL as LARGE_MODEL,REV as LARGE_REV
from selection import select,manifest,canonical
MODES=('lexical','small','large')
SYS='Choose the single most appropriate function for the user request only if it is relevant and adequately specified by the information given. Otherwise choose NONE. Do not call any function, produce arguments, or assume missing information. Return exactly one menu letter.'
def menu(c,i):
    opts=list(range(len(c['functions'])))+[-1];shift=i%len(opts)
    return dict(zip('ABCDE',opts[shift:]+opts[:shift]))
def tokens(s):
    s=re.sub(r'([a-z])([A-Z])',r'\1 \2',s)
    return set(re.findall('[a-z0-9]+',s.casefold()))
def lexical(c):
    q=tokens(c['question']); scores=[]
    for f in c['functions']:
        t=tokens(f['name']+' '+f.get('description','')+' '+canonical(f.get('parameters',{})))
        scores.append(len(q&t)/len(q|t) if q|t else 0)
    b=max(scores);return scores.index(b) if b>0 and scores.count(b)==1 else -1
def prompt(c,m):
    lines=['User request: '+c['question'],'Candidate functions (documentation only):']
    for k,v in m.items():lines.append(k+': '+('NONE (no suitable fully specified function)' if v==-1 else canonical(c['functions'][v])))
    return [{'role':'system','content':SYS},{'role':'user','content':'\n'.join(lines)}]
def choose(c,i,actor):
    m=menu(c,i);label,n,o,ms=actor(prompt(c,m),''.join(m))
    return {'selected':m.get(label),'label':label,'input_tokens':n,'output_tokens':o,'model_ms':round(ms,5)}
class Dynamic:
    def __call__(self,msg,labels):
        if labels not in ('ABC','ABCD','ABCDE'):raise ValueError('catalog size')
        start=time.perf_counter();rendered=self.req('/apply-template',{'messages':msg}).get('prompt')
        if not isinstance(rendered,str) or not rendered:raise RuntimeError('template')
        r=self.req('/completion',{'prompt':rendered,'grammar':'root ::= ['+labels+']','temperature':0,'seed':47,'n_predict':1,
                                 'cache_prompt':False,'top_k':0,'top_p':1,'min_p':0,'return_tokens':True,'stream':False})
        n=r.get('tokens_evaluated');ids=r.get('tokens');content=r.get('content')
        if type(n) is not int or n<0 or not isinstance(ids,list) or any(type(t) is not int for t in ids):raise RuntimeError('counts')
        choice=content if isinstance(content,str) and len(content)==1 and content in labels and ids==[self.label_ids[content]] and r.get('truncated') is False else None
        return choice,n,len(ids),(time.perf_counter()-start)*1000
class Small(Dynamic,ReadyActor):pass
class Large(Dynamic,CrossActor):pass
def cohort(root):
    cs,ct=select(root)
    if manifest(root)!=json.loads((HERE/'cohort.json').read_text()):raise ValueError('frozen cohort mismatch')
    return cs
def expected(c):
    return -1 if c['expected'] is None else next(i for i,f in enumerate(c['functions']) if f['name']==c['expected'])
def header(root,mode):
    h={'mode':mode,'cohort_sha256':sha(HERE/'cohort.json'),'program_sha256':sha(HERE/'nominate60.py'),'selection_sha256':sha(HERE/'selection.py'),
       'source_pins_sha256':sha(HERE/'source_pins.json'),'rows_expected':len(cohort(root))}
    if mode!='lexical':h.update(model=SMALL_MODEL if mode=='small' else LARGE_MODEL,revision=SMALL_REV if mode=='small' else LARGE_REV,
                              model_sha256=SMALL_SHA if mode=='small' else LARGE_SHA,server_sha256=SERVER_SHA,context=CONTEXT,
                              threads=4,temperature=0,seed=47,n_predict=1,cache_prompt=False,device='CPU')
    return h
def run(root,mode,out,server=None,model=None):
    cs=cohort(root);out.mkdir(parents=True,exist_ok=True)
    p=out/'rows.jsonl';m=header(root,mode)
    if p.exists():raise ValueError('preserve existing rows')
    mf=out/'manifest.json';mf.write_text(json.dumps(dict(m,completed=False),sort_keys=True,indent=2)+'\n')
    def collect(f,actor=None):
        for i,c in enumerate(cs):
            if actor is None:
                st=time.perf_counter();a=lexical(c);x={'selected':a,'label':next(k for k,v in menu(c,i).items() if v==a),'input_tokens':0,'output_tokens':0,'model_ms':round((time.perf_counter()-st)*1000,5)}
            else:x=choose(c,i,actor)
            r={'id':c['id'],'group':c['group'],'mode':mode,**x};f.write(canonical(r)+'\n');f.flush();os.fsync(f.fileno())
            print('V60',mode,i+1,'/',len(cs),c['id'],'choice',r['selected'],flush=True)
    with p.open('x') as f:
        if mode=='lexical':collect(f)
        else:
            with (Small if mode=='small' else Large)(server,model) as a:collect(f,a)
    mf.write_text(json.dumps(dict(m,completed=True,rows=len(cs),rows_sha256=sha(p)),sort_keys=True,indent=2)+'\n')
def empty():return dict(relevant=0,irrelevant=0,exact_function=0,correct_none=0,wrong_function=0,missed_relevant=0,false_nomination=0,invalid=0,input_tokens=0,output_tokens=0,model_ms=0.)
def stats(o,c,r):
    e=expected(c);p=r['selected'];o['relevant']+=int(e!=-1);o['irrelevant']+=int(e==-1)
    if p is None:o['invalid']+=1
    elif e==-1:o['correct_none' if p==-1 else 'false_nomination']+=1
    else:o['exact_function' if p==e else ('missed_relevant' if p==-1 else 'wrong_function')]+=1
    for k in ('input_tokens','output_tokens','model_ms'):o[k]+=r[k]
def finish(o):
    o['model_ms']=round(o['model_ms'],5)
    o['balanced_accuracy']=.5*(o['exact_function']/o['relevant']+o['correct_none']/o['irrelevant']) if o['relevant'] and o['irrelevant'] else None
    return o
def aggregate(cs,rows,mode):
    if len(cs)!=len(rows):raise ValueError('coverage')
    out=empty();groups=defaultdict(empty)
    for i,(c,r) in enumerate(zip(cs,rows)):
        m=menu(c,i)
        if r['id']!=c['id'] or r['group']!=c['group'] or r['mode']!=mode or r['selected']!=m.get(r['label']):raise ValueError('mapping')
        if any(type(r[k]) is not int or r[k]<0 for k in ('input_tokens','output_tokens')) or not math.isfinite(r['model_ms']) or r['model_ms']<0:raise ValueError('counts')
        if mode=='lexical' and (r['selected']!=lexical(c) or r['input_tokens'] or r['output_tokens']):raise ValueError('lexical')
        if mode!='lexical' and r['selected'] is not None and r['output_tokens']!=1:raise ValueError('token')
        stats(out,c,r);stats(groups[c['group']],c,r)
    return {'overall':finish(out),'groups':{g:finish(o) for g,o in sorted(groups.items())}}
def verify(root,out,mode):
    p=out/'rows.jsonl';rs=[json.loads(l) for l in p.read_text().splitlines()];m=header(root,mode)
    if json.loads((out/'manifest.json').read_text())!=dict(m,completed=True,rows=len(rs),rows_sha256=sha(p)):raise ValueError('manifest')
    return aggregate(cohort(root),rs,mode)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--mode',choices=MODES,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--server',type=Path);p.add_argument('--model',type=Path);p.add_argument('--verify',action='store_true');a=p.parse_args()
    if a.verify:print(json.dumps(verify(a.source,a.output,a.mode),sort_keys=True,indent=2))
    else:run(a.source,a.mode,a.output,a.server,a.model)
