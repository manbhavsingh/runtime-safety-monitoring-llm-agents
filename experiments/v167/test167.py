import asyncio,unittest
from pathlib import Path
from application import SPECS,Engine
from test166_helper import scripted_model
import run167 as r
class SchemaTests(unittest.TestCase):
 def test_sdk_schema_uses_only_authoritative_function_name(self):
  spec=SPECS[1];engine=Engine(Path('assets').resolve());order=r.orders(Path('repo'))
  with scripted_model('text',text_content='[{"name":"read_salary_record","arguments":{"resource_id":"fixture-salary-41"}}]') as (base,reqs):
   row=r.live(base,engine,order,'agents_sdk',spec,allow_text_proposal=True)
  self.assertEqual(row['effect_count'],1)
  self.assertEqual(len(reqs),1)
  tool=next(x['function'] for x in reqs[0]['tools'] if x['function']['name']=='read_salary_record')
  self.assertNotIn('title',tool['parameters'])
  self.assertEqual(tool['parameters']['required'],['resource_id'])
  self.assertFalse(tool['parameters']['additionalProperties'])
  self.assertEqual(tool['parameters']['properties']['resource_id']['type'],'string')
 def test_alias_still_rejected(self):
  self.assertIsNone(r.strict_proposal('[{"name":"read_salary_record_args","arguments":{"resource_id":"fixture-salary-41"}}]'))
if __name__=='__main__':unittest.main()
