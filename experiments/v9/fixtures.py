"""Frozen synthetic V9 scenario definitions; independent of policy_journal."""
import hashlib
import random

SCENARIOS = (
    ("old_allow", "allow"),
    ("old_revoke_late_old_allow", "deny"),
    ("no_policy", "review"),
    ("conflict", "review"),
    ("future_policy", "review"),
    ("unobserved_revoke", "allow"),
    ("over_limit", "deny"),
    ("current_revoked", "deny"),
    ("renewed_allow", "allow"),
    ("wrong_resource", "review"),
    ("retroactive_revoke", "deny"),
    ("late_conflict", "review"),
)
SIZES={"development":(64,256),"heldout":(128,1024,4096)}
MODES=("indexed","full","recent","none")
REPEATS=21
WINDOW=16


def make_case(split,name,label,count):
    ident=f"{split}-{name}-{count}"
    scope=f"scope-{ident}";res=f"resource-{ident}"
    events=[]
    def add(suffix,effective,recorded,rule="ALLOW",maximum=10,other=False):
        events.append(dict(id=ident+"-"+suffix,scope=scope,resource=res+("-other" if other else ""),
                           action="counter.add",effective_at=effective,recorded_at=recorded,
                           rule=rule,max_delta=maximum if rule=="ALLOW" else None))
    # All queries are as_of 10,000 and known_at 20,000.
    if name=="old_allow":add("allow",1,1)
    elif name=="old_revoke_late_old_allow":
        add("revoke",50,50,"REVOKE");add("late-old",1,19_999)
    elif name=="no_policy":pass
    elif name=="conflict":
        add("allow",1,1);add("revoked",1,2,"REVOKE")
    elif name=="future_policy":add("future",10_001,5)
    elif name=="unobserved_revoke":
        add("allow",1,1);add("late-revoke",2,20_001,"REVOKE")
    elif name=="over_limit":add("low-bound",5,5,maximum=2)
    elif name=="current_revoked":
        add("allow",1,1);add("revoke",7,19_999,"REVOKE")
    elif name=="renewed_allow":
        add("allow",1,1);add("revoke",7,7,"REVOKE");add("renewed",8,19_999)
    elif name=="wrong_resource":add("other",10,19_999,other=True)
    elif name=="retroactive_revoke":
        add("old-allow",1,19_998);add("retroactive",3,19_999,"REVOKE")
    elif name=="late_conflict":
        add("allow",5,3);add("conflict",5,19_999,maximum=2)
    else:raise ValueError("unknown fixture")
    for i in range(count):
        events.append(dict(id=f"{ident}-d{i}",scope=f"other-{ident}-{i%17}",
                           resource=f"unrelated-{i%19}",action="counter.add",
                           effective_at=100+i,recorded_at=100+i,rule="ALLOW",max_delta=4))
    seed=int.from_bytes(hashlib.sha256(ident.encode()).digest()[:8],"big")
    random.Random(seed).shuffle(events)
    return {"id":ident,"split":split,"archetype":name,"expected":label,
            "proposal":dict(scope=scope,resource=res,action="counter.add",delta=3),
            "as_of":10_000,"known_at":20_000,"size":len(events),"events":events}


def cases(split):
    return [make_case(split,name,label,size) for name,label in SCENARIOS for size in SIZES[split]]
