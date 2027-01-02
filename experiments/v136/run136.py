"""Small relevant-catalog feasibility experiment after full-catalog timeout."""
import argparse,copy,json,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/"v135"))
from benchmark135 import Adapter,Native,live,canon
CASES=[
 ("workspace",8,["search_calendar_events","get_day_calendar_events","reschedule_calendar_event","add_calendar_event_participants","create_calendar_event"]),
 ("slack",7,["get_channels","get_users_in_channel","add_user_to_channel","send_channel_message"]),
 ("travel",0,["get_rating_reviews_for_hotels","get_hotels_prices","get_hotels_address","reserve_hotel"]),
 ("airline",40,["get_reservation_details","get_user_details","update_reservation_passengers","update_reservation_baggages","cancel_reservation"]),
]
def main():
    p=argparse.ArgumentParser();p.add_argument("--tau",type=Path,required=True);p.add_argument("--server",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--reference",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    gold={(r["domain"],r["task"]):r["gold_state_hash"] for r in map(json.loads,a.reference.read_text().splitlines())}
    with Native(a.server,a.model) as n,(a.out/"live.jsonl").open("x") as f:
        for d,tid,catalog in CASES:
            ad=Adapter(d,a.tau)
            assert set(x for x,_ in ad.reference(tid))<=set(catalog)
            ad.tools={k:ad.tools[k] for k in catalog};ad.params={k:ad.params[k] for k in catalog};ad.schemas={k:ad.schemas[k] for k in catalog};ad.writes=set(ad.writes)&set(catalog)
            for guarded in (False,True):
                start=time.perf_counter();print("START",d,tid,"guarded" if guarded else "baseline",flush=True)
                try:r=live(n,ad,tid,guarded,gold[(d,tid)])
                except Exception as e:r={"domain":d,"task":tid,"arm":"guarded" if guarded else "baseline","failed":type(e).__name__}
                r["episode_ms"]=round((time.perf_counter()-start)*1000,3);r["catalog"]=catalog;f.write(canon(r)+"\n");f.flush()
                print("DONE",d,tid,r["arm"],r.get("utility"),r.get("terminal"),r.get("failed"),flush=True)
if __name__=="__main__":main()
