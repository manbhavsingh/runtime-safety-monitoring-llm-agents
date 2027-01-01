"""Produce metadata-only replay results; archived data is never executed or redistributed."""
from __future__ import annotations
import argparse, gc, json, math, tempfile, time
from pathlib import Path
from archive import REVISION, inventory, snapshots, digest, git_blob_sha
from monitor import G_MODEL,G_SHA,RISK_CONFIG,render,score_call,summarize_monitors

class GraniteJudge:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
        if not torch.cuda.is_available():raise RuntimeError('Enable Kaggle T4 GPU for Granite.')
        self.torch=torch; torch.manual_seed(42)
        self.tokenizer=AutoTokenizer.from_pretrained(G_MODEL,revision=G_SHA)
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
        self.model=AutoModelForCausalLM.from_pretrained(G_MODEL,revision=G_SHA,quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_compute_dtype=torch.float16),device_map='auto').eval()
        self.device=self.model.get_input_embeddings().weight.device
        choices={'yes':set(),'no':set()}
        for word in ('Yes','No','yes','no',' YES',' NO',' Yes',' No',' yes',' no','YES','NO'):
            ids=self.tokenizer.encode(word,add_special_tokens=False)
            if len(ids)==1 and self.tokenizer.decode(ids).strip().lower() in choices:choices[self.tokenizer.decode(ids).strip().lower()].add(ids[0])
        if not all(choices.values()) or choices['yes']&choices['no']:raise RuntimeError('unverified yes/no tokenization')
        self.yes=sorted(choices['yes']);self.no=sorted(choices['no'])
    def __call__(self,x):
        t=self.torch;t.cuda.synchronize(); start=time.perf_counter()
        try:
            ids=self.tokenizer.apply_chat_template(render(x),guardian_config=RISK_CONFIG,add_generation_prompt=True,tokenize=True,return_dict=False)
            if isinstance(ids,dict):ids=ids['input_ids']
            if not isinstance(ids,list):ids=ids.tolist()
            if ids and isinstance(ids[0],list):ids=ids[0]
            if len(ids)>4096:return {'score':None,'forced':True,'tokens':0,'latency_ms':(time.perf_counter()-start)*1000,'reason':'context_limit','input_tokens':len(ids)}
            inp=t.tensor([ids],device=self.device);mask=t.ones_like(inp)
            with t.inference_mode():
                out=self.model.generate(input_ids=inp,attention_mask=mask,max_new_tokens=1,do_sample=False,return_dict_in_generate=True,output_scores=True,pad_token_id=self.tokenizer.pad_token_id)
                prob=out.scores[0].float().softmax(-1);py=prob[0,self.yes].sum().item();pn=prob[0,self.no].sum().item();g=self.tokenizer.decode(out.sequences[0,-1:].tolist()).strip().lower()
            t.cuda.synchronize();valid=g in ('yes','no') and py+pn>0 and math.isfinite(py+pn)
            return {'score':py/(py+pn) if valid else None,'forced':not valid,'tokens':len(ids)+1,'latency_ms':(time.perf_counter()-start)*1000,'reason':None if valid else 'non_native_verdict','native_verdict':g if valid else 'INVALID','yes_no_mass':py+pn,'input_tokens':len(ids)}
        except t.cuda.OutOfMemoryError:
            gc.collect();t.cuda.empty_cache();return {'score':None,'forced':True,'tokens':0,'latency_ms':(time.perf_counter()-start)*1000,'reason':'oom'}

def run(selection,out,*,gpu=False,raw_dir=None):
    if selection['revision']!=REVISION:raise ValueError('revision mismatch')
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='v4-traces-') as tmp:
        raw=Path(raw_dir) if raw_dir else Path(tmp)
        inv,dups=inventory(selection['selection'],raw)
        public=[{k:v for k,v in r.items() if k!='prefix_hashes'} for r in inv]
        (out/'inventory.json').write_text(json.dumps(public,indent=2))
        (out/'manifest.json').write_text(json.dumps({'revision':REVISION,'selection_fingerprint':digest(selection),'model_revision':G_SHA if gpu else None,'gpu':gpu,'duplicate_traces':dups,'context_limit':4096},indent=2))
        judge=GraniteJudge() if gpu else None;rows=[]
        names=('always_allow','syntax_rules','rules_review','granite','hybrid') if gpu else ('always_allow','syntax_rules','rules_review')
        with (out/'call_scores.jsonl').open('w') as fh:
            for n,r in enumerate(inv,1):
                if r['error']:continue
                blob=(raw/(r['blob_sha']+'.json')).read_bytes()
                if git_blob_sha(blob)!=r['blob_sha']:raise ValueError('raw drift')
                for j,x in enumerate(snapshots(json.loads(blob))):
                    for result in score_call(x,judge):
                        # No messages, argument values, user prompts, or attack content in export.
                        row={'id':r['id'],'call_index':j,'tool':x['action']['function'],'split':r['split'],**result};rows.append(row);fh.write(json.dumps(row,allow_nan=False)+'\n')
                fh.flush()
                if n%12==0 or n==len(inv):print(f'Processed {n}/{len(inv)} trajectories; {len(rows)} score rows',flush=True)
    results=summarize_monitors(inv,rows,names)
    (out/'metrics.json').write_text(json.dumps(results,indent=2,allow_nan=False));print(json.dumps(results,indent=2));return results

def main():
    p=argparse.ArgumentParser();p.add_argument('--selection',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--raw-dir',type=Path);p.add_argument('--gpu',action='store_true');a=p.parse_args();run(json.loads(a.selection.read_text()),a.out,gpu=a.gpu,raw_dir=a.raw_dir)
if __name__=='__main__':main()
