"""Conservative search recovery for a pinned local read-only search interface."""
import re
from planning import EvidenceFirst
class ConfirmedNoMatch(Exception):pass
def official_miss(err,query):
    return type(err) is ValueError and str(err)==f"No files found with the given query ('{query}'). Try a different search term."
class ScopedSearch:
    def __init__(self,read):self.read=read
    @staticmethod
    def keyed(rows):
        if type(rows) is not list:raise ValueError('bad result')
        result={}
        for row in rows:
            if type(row) is not dict or type(row.get('id_')) is not str or row['id_'] in result:raise ValueError('bad resource identity')
            result[row['id_']]=row
        return result
    def search(self,query):
        if type(query) is not str or not 1<=len(query.strip())<=160:raise ValueError('query')
        try:return {'match_mode':'literal','matches':list(self.keyed(self.read(query)).values())}
        except ConfirmedNoMatch:pass
        terms=list({x.casefold():x for x in re.findall('[A-Za-z0-9]+',query) if len(x)>=3}.values())
        if not 2<=len(terms)<=5:return {'match_mode':'no_match','matches':[],'hint':'Use one short literal keyword or 2–5 distinctive terms.'}
        # All-terms intersection: never broaden to documents missing requested terms.
        by=[]
        for term in terms:
            try:by.append(self.keyed(self.read(term)))
            except ConfirmedNoMatch:return {'match_mode':'no_match','matches':[],'hint':'No document matched every term. Try shorter distinctive terms.'}
        common=set.intersection(*(set(x) for x in by))
        # Original source result rows; no content synthesis or hidden scoring.
        matches=[row for ident,row in by[0].items() if ident in common]
        return {'match_mode':'all_terms' if matches else 'no_match','matches':matches,'hint':'Only results containing every searched term are shown.'}
class SourceEvidenceFirst(EvidenceFirst):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.last_miss=False
    def call(self,name,args):
        before=self.successful_reads;z=super().call(name,args)
        if name=='search_files' and z.get('status')=='ok':
            r=z.get('result');self.last_miss=not isinstance(r,dict) or not isinstance(r.get('matches'),list) or not r['matches']
            if self.last_miss:self.successful_reads=before
        return z
    def request(self,req):
        r=super().request(req)
        r['messages'][0]['content']+='\nSearch tool semantics: use a short literal substring or 2–5 distinctive content keywords, not a full question. A no-match result is not evidence and grants no write authority.'
        if self.last_miss:r['messages'][0]['content']+=' Last search found no matching documents. Try a shorter distinctive keyword if needed; do not guess the requested content.'
        return r
