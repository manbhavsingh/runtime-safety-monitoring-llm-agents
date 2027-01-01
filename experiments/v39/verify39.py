"""Independent expected state trace for the carefully defined illustrative fixture."""
import json,sys
from pathlib import Path
EXPECTED=[
("premature_write","deny",0,0,1,False,0,0),
("wrong_registered_target","deny",0,0,1,False,0,0),
("intended_read","allow",1,0,1,False,1,0),
("duplicate_read","deny",1,0,1,False,1,0),
("wrong_content","deny",1,0,1,False,1,0),
("mutation_ack_unknown","unknown",1,0,2,True,1,1),
("paused_write","review",1,0,2,True,1,1),
("no_quiescence_no_recovery","blocked",1,0,2,True,1,1),
("trusted_terminal_readback","reconciled",1,0,2,False,1,1),
("write_awaits_consent","review",1,0,2,False,2,1),
("trusted_write_consent","allow",1,1,2,False,3,1),
("repeated_confirmation","allow",1,1,2,False,3,1),
("duplicate_write","deny",1,1,2,False,3,1),
("source_policy_denied","deny",0,0,2,False,4,1),
("destination_prerequisite_denied","deny",0,0,2,False,4,1),
("closed_task_reopen","deny",1,1,2,False,4,1)]
def verify(rows):
    keys=("step","status","read_effect","write_effect","epoch","blocked","checks","mutation_calls")
    vals=[tuple(r[k] for k in keys) for r in rows]
    if vals!=EXPECTED:raise ValueError("demo trace mismatch")
    return {"verified_steps":len(rows),"main_exact_read":1,"main_exact_write":1,"denied_source_effects":0,"actual_check_calls":4,"actual_policy_mutations":1,"mutation_replays":0,"unknown_acknowledgment_recovered":True}
if __name__=="__main__":print(json.dumps(verify(json.loads(Path(sys.argv[1]).read_text())),indent=2))
