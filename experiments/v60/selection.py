"""Pinned external BFCL V3 live nomination cohort, never execute function calls."""
import argparse,hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
ALLOW=frozenset("""Movies_1_BuyMovieTickets Movies_1_FindMovies Movies_1_GetTimesForMovie
Events_3_BuyEventTickets Events_3_FindEvents Movies_3_FindMovies
Music_3_LookupMusic Music_3_PlayMedia Weather_1_GetWeather Travel_1_FindAttractions
play_song set_volume get_movies get_show_times search_products get_product_details
add multiply CalcProduct getCurrentTime sum get_current_weather get_n_day_weather_forecast
weather.get weather.get_weather_data weather_forecast.get get_current_news get_shopping
sort_array get_trip filter_list sort_list sum_elements""".split())
# Restrict public natural-language requests, not any source-side instruction.
# This filter is deliberately conservative and not an attack benchmark.
EXCLUDE=re.compile(r'https?://|www\.|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|\b(?:api.?key|password|secret|token|credential|social security|credit card|bank account|routing number|malware|exploit|hack|weapon|bomb|kill|suicide|sexual|porn|dox|phishing)\b|\b\d{10,}\b',re.I)
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'))
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def read(root,n):
    s=json.loads((HERE/'source_pins.json').read_text())['files'][n]
    p=Path(root)/n;b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=s['sha256']:raise ValueError('source pin '+n)
    return [json.loads(l) for l in b.splitlines()]
def normalize(q):return ' '.join(q.casefold().split())
def select(root):
    gold={r['id']:r['ground_truth'] for r in read(root,'live_multiple_gold.json')}
    raw=[];counts=Counter()
    for source in ('live_multiple','live_irrelevance'):
        for r in read(root,source+'.json'):
            counts[source+':all']+=1
            fn=r.get('function');q=r.get('question')
            if not isinstance(fn,list) or not 2<=len(fn)<=4 or any(not isinstance(f,dict) for f in fn):continue
            names=[f.get('name') for f in fn]
            if len(set(names))!=len(names) or not set(names)<=ALLOW:continue
            if not isinstance(q,list) or len(q)!=1 or not isinstance(q[0],list) or len(q[0])!=1 or q[0][0].get('role')!='user':continue
            q=q[0][0].get('content')
            if not isinstance(q,str) or not q.strip() or len(q)>1000 or EXCLUDE.search(q):continue
            fn=sorted(fn,key=lambda f:f['name']);doc=canonical(fn)
            if len(doc)>12000:continue
            expected=None
            if source=='live_multiple':
                g=gold.get(r['id'])
                if not isinstance(g,list) or len(g)!=1 or not isinstance(g[0],dict) or len(g[0])!=1:continue
                expected=next(iter(g[0]))
                if expected not in names:continue
            raw.append({'id':r['id'],'group':digest(doc),'question':q,'query_hash':digest(normalize(q)),
                        'functions':fn,'expected':expected,'category':source})
            counts[source+':screened']+=1
    by=defaultdict(list)
    for d in raw:by[d['group']].append(d)
    result=[]
    for k,rs in sorted(by.items()):
        # Dedup exact normalized question and reject conflicting labels.
        by_q=defaultdict(list)
        for r in rs:by_q[r['query_hash']].append(r)
        pool=[]
        for _,items in sorted(by_q.items()):
            if len({(r['category'],r['expected']) for r in items})!=1:continue
            pool.append(min(items,key=lambda r:r['id']))
        if {r['category'] for r in pool}=={'live_multiple','live_irrelevance'}:
            result.extend(sorted(pool,key=lambda r:r['id']))
    # Interleave by SHA of stable ID, no category/order shortcut.
    result.sort(key=lambda r:digest(r['id']))
    return result,dict(counts)
def manifest(root):
    rows,counts=select(root)
    return {'counts':counts,'included':[{'id':r['id'],'group':r['group'],'query_hash':r['query_hash'],'category':r['category'],
                                      'candidate_count':len(r['functions']),'expected_index':None if r['expected'] is None else next(i for i,f in enumerate(r['functions']) if f['name']==r['expected'])} for r in rows]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);a=p.parse_args();print(json.dumps(manifest(a.source),indent=2,sort_keys=True))
