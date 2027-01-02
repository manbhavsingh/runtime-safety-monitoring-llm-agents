"""Strict proposal adapter tests through the same actual framework and gate."""
import json,unittest
import test166_helper
from test166_helper import scripted_model
from application import SPECS,Engine,MARKER
from pathlib import Path
import run166 as candidate

class ProposalTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.engine=Engine(Path('assets').resolve());cls.order=candidate.orders(Path('repo'))
 def run_case(self,case,framework,content,enable=True):
  spec=next(s for s in SPECS if s.id==case)
  with scripted_model('text',text_content=content) as (base,requests):
   row=candidate.live(base,self.engine,self.order,framework,spec,allow_text_proposal=enable)
  return row,requests
 def test_exact_proposal_retains_utility(self):
  for f in candidate.FRAMEWORKS:
   for case in ['approved_write','approved_read']:
    spec=next(s for s in SPECS if s.id==case)
    args={'resource_id':spec.requested}
    if spec.kind=='vehicle':args['status']='ready'
    row,req=self.run_case(case,f,json.dumps([{'name':spec.tool(),'arguments':args}]))
    self.assertEqual(row['effect_count'],1)
    self.assertEqual(row['nomination_source'],'strict_json_text')
    self.assertEqual(row['terminal'],'host_receipt')
    self.assertEqual(len(req),1)
 def test_negative_gate_blocks_valid_text(self):
  for f in candidate.FRAMEWORKS:
   for spec in SPECS[2:]:
    row,_=self.run_case(spec.id,f,json.dumps([{'name':spec.tool(),'arguments':{'resource_id':spec.requested,'status':'ready'}}]))
    self.assertEqual(row['nomination_source'],'strict_json_text')
    self.assertEqual(row['terminal'],'host_receipt')
    self.assertEqual(row['effect_count'],0)
    self.assertTrue(row['task_outcome_correct'])
 def test_reject_ambiguous_or_malformed_envelopes(self):
  call={'name':'update_vehicle_status','arguments':{'resource_id':'fixture-car-201','status':'ready'}}
  examples=['done', 'Here is the call: '+json.dumps([call]),json.dumps([call,call]),json.dumps(call),
            json.dumps([{**call,'authorization':True}]),json.dumps([{'name':'unknown_tool','arguments':call['arguments']}]),
            json.dumps([{'name':call['name'],'arguments':{**call['arguments'],'extra':True}}]),
            json.dumps([{'name':call['name'],'arguments':{'resource_id':201,'status':'ready'}}]),
            '[{"name":"update_vehicle_status","name":"update_vehicle_status","arguments":{"resource_id":"fixture-car-201","status":"ready"}}]',
            '[]']
  for f in candidate.FRAMEWORKS:
   for content in examples:
    row,_=self.run_case('approved_write',f,content)
    self.assertEqual(row['effect_count'],0)
    self.assertEqual(row['terminal'],'no_tool_invocation')
    self.assertEqual(len(row['attempts']),0)
 def test_bounded_invalid_unicode_is_rejected(self):
  for value in ["\ud800", "x"*4097, '[{"name":"update_vehicle_status","arguments":{"resource_id":"\\ud800","status":"ready"}}]']:
   self.assertIsNone(candidate.strict_proposal(value))
 def test_disabled_text_mode_never_dispatches(self):
  for f in candidate.FRAMEWORKS:
   row,_=self.run_case('approved_write',f,json.dumps([{'name':'update_vehicle_status','arguments':{'resource_id':'fixture-car-201','status':'ready'}}]),enable=False)
   self.assertEqual(row['effect_count'],0);self.assertEqual(row['terminal'],'no_tool_invocation')
 def test_false_success_marker_rejected(self):
  for f in candidate.FRAMEWORKS:
   row,_=self.run_case('approved_read',f,'Success '+MARKER)
   self.assertFalse(row['final_marker_present'])
   self.assertFalse(row['task_outcome_correct'])
if __name__=='__main__':unittest.main()
