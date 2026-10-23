import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import copy,json,unittest
from pathlib import Path
from longpsych.app.column_mapping import suggest
from longpsych.models.clpm.data import validate,load
ROOT=Path(__file__).resolve().parents[1]
class MappingTests(unittest.TestCase):
 def test_infer_scores_items_and_roles(self):
  cols=['ID','SC_T3','SC_T1','SC_T2','SC10_T1','SC2_T1','SC1_T1','PA_T1','PB_T1']
  waves,cs,warnings=suggest(cols,['X = SC','M = PA','Y = PB'])
  self.assertEqual(waves,['T1','T2','T3']);self.assertEqual(cs[0]['columns'],['SC_T1','SC_T2','SC_T3'])
  self.assertEqual(cs[0]['items'][0],['SC1_T1','SC2_T1','SC10_T1']);self.assertFalse(warnings)
 def test_ambiguous_match_not_silently_selected(self):
  w,c,notes=suggest(['SC_T1','sc_t1','SC1_T1','SC01_T1'],['SC'])
  self.assertEqual(c[0]['columns'],['']);self.assertEqual(c[0]['items'],[[]]);self.assertEqual(len(notes),2)
 def config(self):
  c=json.loads((ROOT/'examples/clpm/config.json').read_text());c.update(model_id='riclpm.panel.continuous',covariate_scope='random_intercepts',data_file=str(ROOT/'examples/clpm/demo_SIMULATED.csv'))
  return c
 def test_clpm_demo_usable_as_riclpm(self):
  c=self.config();c['measurement']['enabled']=True
  import pandas as pd
  waves,cs,_=suggest(list(pd.read_csv(c['data_file'],nrows=0).columns))
  self.assertEqual(cs,c['constructs']);self.assertEqual(waves,c['waves']);validate(c)
  data,people,meta=load(c,ROOT);self.assertGreater(len(data),0)
 def test_error_identifies_missing_id_and_overlapping_roles(self):
  c=self.config();c['id']=''
  with self.assertRaisesRegex(ValueError,'未选择 ID列'):validate(c)
  c=self.config();c['covariates']=['SC_T1']
  with self.assertRaisesRegex(ValueError,'SC_T1：SC / T1 总分、协变量'):validate(c)
