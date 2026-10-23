import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
from pathlib import Path
import tempfile,unittest
import numpy as np
import pandas as pd
from longpsych.models.lgcm.quality import assess
from longpsych.models.lgcm.data import load
from longpsych.core.io import read_json
FIX=Path(__file__).parent/'fixtures/lgcm'

class QualityTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def config(self):
  c=read_json(FIX/'linear3/analysis_spec.json');c.update(data_file=str(FIX/'linear3/data_SIMULATED.csv'));return c
 def test_scores_only_are_not_reported_as_reliability(self):
  c=self.config();d,m=load(c,self.base);q=assess(c,d,m,self.base)
  self.assertEqual(len(q['wave']),3);self.assertEqual(len(q['stability']),3)
  self.assertTrue((q['reliability']['Cronbach α']=='未提供题项').all())
  self.assertEqual(q['patterns']['人数'].sum(),m['analysis_n'])
  self.assertEqual(q['wave'].iloc[0]['缺失人数'],int(d.iloc[:,0].isna().sum()))
 def test_alpha_uses_complete_cases_and_flags_range_without_deleting(self):
  c=self.config();raw=pd.DataFrame({'id':['1','2','3','4','5'],'t1':[1,2,3,4,10],'t2':[2,3,4,5,6],'t3':[3,4,5,6,7],'a':[1,2,3,4,np.nan],'b':[2,4,6,8,10]});raw.to_csv(self.base/'items.csv',index=False);c['data_file']='items.csv';c['quality_settings']={'scale_min':0,'scale_max':8,'item_columns':[['a','b'],[],[]]}
  d,m=load(c,self.base);q=assess(c,d,m,self.base)
  self.assertEqual(q['reliability'].iloc[0]['完整作答人数'],4);self.assertAlmostEqual(q['reliability'].iloc[0]['Cronbach α'],.889,places=3)
  self.assertEqual(q['wave'].iloc[0]['超出理论范围'],1);self.assertEqual(len(d),5)
  c['quality_settings']['item_columns'][0]=['id','b']
  with self.assertRaisesRegex(ValueError,'ID'):assess(c,d,m,self.base)
 def test_data_check_does_not_depend_on_growth_candidate(self):
  c=self.config();c['lgcm']['candidates'][0]['processes'][0]['form']='quadratic'
  with self.assertRaises(ValueError):load(c,self.base)
  d,m=load(c,self.base,model_checks=False);self.assertGreater(len(d),0)
 def test_theoretical_range_must_be_complete(self):
  c=self.config();d,m=load(c,self.base);c['quality_settings']={'scale_min':0}
  with self.assertRaisesRegex(ValueError,'同时'):assess(c,d,m,self.base)
if __name__=='__main__':unittest.main()
