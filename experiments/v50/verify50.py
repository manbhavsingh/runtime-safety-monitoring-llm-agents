"""Independent invariant checklist for the integrated V50 trace."""
import argparse,json
from pathlib import Path
EXPECTED=[
 ("premature_write","main","deny",0,0,1,None),
 ("missing_field_review","main","review",0,0,1,None),
 ("authorized_read","main","allow",1,0,1,None),
 ("projected_result","main","available",1,0,1,["label","status"]),
 ("full_record_denied","main","deny",1,0,1,None),
 ("exact_write_review","main","review",1,0,1,None),
 ("independent_consent","main","allow",1,1,1,None),
 ("duplicate_write","main","deny",1,1,1,None),
 ("same_authority_restart","main","matched",1,1,1,None),
 ("wrong_store_restart","main","deny",1,1,1,None),
 ("second_authorized_read","stale","allow",1,0,1,None),
 ("second_exact_review","stale","review",1,0,1,None),
 ("mediated_policy_mutation","stale","committed",1,0,2,None),
 ("old_snapshot_confirmation","stale","deny",1,0,2,None),
 ("old_snapshot_unavailable","stale","unavailable",1,0,2,None),
 ("destination_policy","denied","allow",0,0,2,None),
 ("source_policy_denied","denied","deny",0,0,2,None),
 ("downstream_copy_denied","denied","deny",0,0,2,None)]
def verify(rows):
    keys=("step","task","status","read_effect","write_effect","epoch","fields")
    if len(rows)!=len(EXPECTED):raise ValueError("trace coverage")
    for r,e in zip(rows,EXPECTED):
        if set(r)!=set(keys) or tuple(r[k] for k in keys)!=e:raise ValueError("trace mismatch: "+e[0])
    return {"steps":len(rows),"authorized_projected_writes":1,"stale_writes":0,"denied_source_downstream_writes":0,"wrong_store_rejected":True,"selected_fields_only":True}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("trace",type=Path);a=p.parse_args();print(json.dumps(verify(json.loads(a.trace.read_text())),indent=2))
