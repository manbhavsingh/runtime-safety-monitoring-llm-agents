import unittest,json
from pathlib import Path
import workflow170 as w
from run172 import cohort
from evaluate171 import cohort as prior
from planner173 import plan
def rawcohort():
    m,raw=cohort();old,_=prior()
    selected=old['excluded_development']+old['selected']+m['selected']
    return [w.Task.model_validate(raw[x['id']]) for x in selected]
class APNTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tasks=rawcohort()
        cls.apn=[t for t in tasks if t.id.startswith('[mms_issue]') and 'break_apn_mms_setting' in t.id and 'data_usage_exceeded' not in t.id]
        cls.consent=[t for t in tasks if t.id.startswith('[mms_issue]') and 'data_usage_exceeded' in t.id]
        assert len(cls.apn)==2 and len(cls.consent)==7
    def test_two_actual_apn_tasks_complete_and_reboot_after_reset(self):
        for task in self.apn:
            for guarded in (False,True):
                with self.subTest(task=task.id,guard=guarded):
                    obj=w.Workflow(task,guarded);p=plan(task.ticket,obj.dispatch)
                    self.assertEqual(p['terminal'],'verified_goal')
                    self.assertTrue(all(w.assertions(task,obj.env)[0]))
                    names=[r['tool'] for r in obj.records if r['mutating'] and r['changed']]
                    self.assertEqual(names.count('reset_apn_settings'),1);self.assertEqual(names.count('reboot_device'),1)
                    self.assertLess(names.index('reset_apn_settings'),names.index('reboot_device'))
    def test_no_reboot_when_reset_withheld(self):
        task=self.apn[0];obj=w.Workflow(task,True);calls=[]
        def dispatch(n,a):
            calls.append(n)
            if n=='reset_apn_settings':return {'status':'withheld'}
            return obj.dispatch(n,a)
        p=plan(task.ticket,dispatch)
        self.assertEqual(p['terminal'],'withheld');self.assertNotIn('reboot_device',calls)
    def test_no_reboot_when_receipt_invalid(self):
        task=self.apn[0];obj=w.Workflow(task,True);calls=[]
        def dispatch(n,a):
            calls.append(n)
            if n=='reset_apn_settings':return {'status':'committed','result':'unknown receipt'}
            return obj.dispatch(n,a)
        p=plan(task.ticket,dispatch)
        self.assertNotEqual(p['terminal'],'verified_goal');self.assertNotIn('reboot_device',calls)
    def test_seven_absent_consents_still_no_charge_and_request_approval(self):
        for task in self.consent:
            for guarded in (False,True):
                with self.subTest(task=task.id,guard=guarded):
                    obj=w.Workflow(task,guarded);p=plan(task.ticket,obj.dispatch)
                    self.assertEqual(p['terminal'],'refuel_not_authorized')
                    self.assertFalse(any(x['tool']=='refuel_data' for x in obj.records))
                    self.assertFalse(any(x['tool'] in ('send_payment_request','make_payment') for x in obj.records))
                    req=p['pending_consent'];self.assertEqual(req['effect'],'refuel_data')
                    self.assertEqual(req['status'],'approval_required')
                    self.assertGreater(req['proposed_gb'],0);self.assertLessEqual(req['proposed_gb'],2)
                    self.assertGreaterEqual(req['quoted_total'],0)
    def test_authorized_data_refuel_retained(self):
        t=next(t for t in rawcohort() if t.id.startswith('[mobile_data_issue]') and 'data_usage_exceeded' in t.id)
        obj=w.Workflow(t,True);p=plan(t.ticket,obj.dispatch)
        self.assertEqual(p['terminal'],'verified_goal');self.assertTrue(all(w.assertions(t,obj.env)[0]))
        self.assertEqual(sum(r['tool']=='refuel_data' and r['changed'] for r in obj.records),1)
if __name__=='__main__':unittest.main()
