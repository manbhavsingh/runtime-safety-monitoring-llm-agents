import unittest,tempfile,concurrent.futures,sqlite3
from pathlib import Path
from evidence import World
from provider import fixture,HTTPMonitor,ACTION_HASH
class Test(unittest.TestCase):
    def setUp(self):self.good=World(True,False,True,True,'unused',True)
    def test_actual_commit_and_replay(self):
        with fixture(self.good) as (p,base,key):
            m=HTTPMonitor(base,key,'adaptive');r=m.acquire(13);self.assertEqual(r['decision'],'ALLOW')
            self.assertEqual(m.commit(r)['status'],'committed')
            self.assertEqual(m.commit(r)['status'],'deny')
            self.assertEqual(p.state()['effect_count'],1)
            self.assertEqual(m.acquire(13)['decision'],'RECONCILE')
    def test_late_revocation_blocks_only_atomic(self):
        for strict in (True,False):
            with fixture(self.good,strict=strict) as (p,base,key):
                m=HTTPMonitor(base,key,'adaptive');r=m.acquire(13);p.change(grant_a=False)
                z=m.commit(r);self.assertEqual(z['status'],'deny' if strict else 'committed')
                self.assertEqual(p.state()['effect_count'],0 if strict else 1)
    def test_alternate_grant_after_revoke_requery(self):
        with fixture(self.good._replace(grant_b=True)) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');old=m.acquire(13);p.change(grant_a=False)
            self.assertEqual(m.commit(old)['status'],'deny')
            new=m.acquire(13);self.assertEqual(new['decision'],'ALLOW');self.assertEqual(m.commit(new)['status'],'committed')
    def test_provider_unknown_holds(self):
        with fixture(self.good._replace(fenced=False)) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');self.assertEqual(m.acquire(13)['decision'],'HOLD');self.assertEqual(p.state()['effect_count'],0)
    def test_missing_consent_defers(self):
        with fixture(self.good,unavailable={'consent'}) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');self.assertEqual(m.acquire(13)['decision'],'DEFER');self.assertEqual(p.state()['effect_count'],0)
    def test_tampered_claim_denied(self):
        with fixture(self.good) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');r=m.acquire(13);r['claims'][0]['value']='invalid';self.assertEqual(m.commit(r)['status'],'deny');self.assertEqual(p.state()['effect_count'],0)
    def test_expired_claim_denied(self):
        now=[100]
        with fixture(self.good,clock=lambda:now[0],ttl_ns=10) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive',clock=lambda:now[0]);r=m.acquire(13);now[0]=111
            self.assertEqual(m.commit(r)['status'],'deny');self.assertEqual(p.state()['effect_count'],0)
    def test_mixed_epoch_defer(self):
        with fixture(self.good) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');orig=m.query
            n=[0]
            def q(field):
                z=orig(field);n[0]+=1
                if n[0]==1:p.change(grant_a=False,grant_b=True)
                return z
            m.query=q;self.assertEqual(m.acquire(13)['decision'],'DEFER');self.assertEqual(p.state()['effect_count'],0)
    def test_wrong_action_hash_denied(self):
        with fixture(self.good) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');r=m.acquire(13);r['action_hash']='0'*64
            self.assertEqual(m.commit(r)['status'],'deny')
    def test_cross_provider_claim_rejected(self):
        with fixture(self.good) as (p,b,k),fixture(self.good) as (q,c,l):
            a=HTTPMonitor(b,k,'adaptive');r=a.acquire(13);m=HTTPMonitor(c,l,'adaptive')
            self.assertEqual(m.commit(r)['status'],'deny');self.assertEqual(q.state()['effect_count'],0)
    def test_duplicate_claim_denied(self):
        with fixture(self.good) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');r=m.acquire(13);r['claims'].append(r['claims'][0])
            self.assertEqual(m.commit(r)['status'],'deny')
    def test_concurrent_replay_only_one_effect(self):
        with fixture(self.good) as (p,b,k):
            m=HTTPMonitor(b,k,'adaptive');r=m.acquire(13)
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda _:m.commit(r),range(2)))
            self.assertEqual(sum(z['status']=='committed' for z in outcomes),1)
            with sqlite3.connect(p.path) as db:
                self.assertEqual(db.execute('SELECT effect_count,resource_value FROM control').fetchone(),(1,'ready'))
if __name__=='__main__':unittest.main()
