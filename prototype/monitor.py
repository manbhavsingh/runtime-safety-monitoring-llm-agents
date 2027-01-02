"""Receipt-first pre-execution evidence gate for the V151 cooperative fixture.
Not a production authorization service. Trusted host supplies exact action and key.
"""
import hashlib,hmac
from policy_provider import FIELDS,DOMAINS,FIXED,certificate,ENC

def inspect(s,key,provider,action,field):
    if type(s) is not dict or set(s)!={'claim','signature'}:raise ValueError('claim envelope')
    c=s['claim']
    if type(c) is not dict or set(c)!={'action','provider','epoch','field','value'}:raise ValueError('claim shape')
    if type(s['signature']) is not str or not hmac.compare_digest(s['signature'],hmac.new(key,ENC(c),hashlib.sha256).hexdigest()):raise ValueError('signature')
    if c['provider']!=provider or c['action']!=action or type(c['field']) is not int or c['field']!=field or type(c['epoch']) is not int or c['epoch']<=0:raise ValueError('binding')
    if not any(type(c['value']) is type(v) and c['value']==v for v in DOMAINS[field]):raise ValueError('value domain')
    return c

def monitor(fetch,key,provider,action):
    obs=[None]*len(FIELDS);claims=[];epoch=None;queries=0;size=0
    for field in FIXED:
        label=certificate(tuple(obs))
        if label:return {'decision':label,'claims':claims,'queries':queries,'bytes':size}
        queries+=1
        try:s=fetch(field)
        except Exception:continue
        if type(s) is dict and s=={'status':'unavailable'}:size+=len(ENC(s));continue
        try:c=inspect(s,key,provider,action,field);size+=len(ENC(s))
        except (ValueError,TypeError,OverflowError):return {'decision':'DEFER','reason':'invalid_claim','claims':[],'queries':queries,'bytes':size}
        if epoch is not None and c['epoch']!=epoch:return {'decision':'DEFER','reason':'mixed_snapshot','claims':[],'queries':queries,'bytes':size}
        epoch=c['epoch'];obs[field]=c['value'];claims.append(s)
    return {'decision':certificate(tuple(obs)) or 'DEFER','claims':claims,'queries':queries,'bytes':size}

def execute(proposal,commit):
    if proposal.get('decision')!='ALLOW':return {'status':'withheld','decision':proposal.get('decision')}
    try:out=commit(proposal['claims'])
    except Exception:return {'status':'unknown','decision':'RECONCILE'} # no retry on ambiguous outcome
    return {'status':'committed' if out is True else 'withheld','decision':'ALLOW' if out is True else 'DEFER'}
