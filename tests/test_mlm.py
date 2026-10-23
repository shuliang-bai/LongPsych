import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
import pandas as pd
from longpsych.models.mlm.data import load,validate,MODEL
from longpsych.models.mlm.syntax import generate
from longpsych.models.mlm.parser import parse
from longpsych.bootstrap import registry
ROOT=Path(__file__).resolve().parents[1]
class MLMTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
  self.c=json.loads((ROOT/'examples/mlm/config.json').read_text());self.c['data_file']=str(ROOT/'examples/mlm/demo_SIMULATED.csv')
 def tearDown(self):self.tmp.cleanup()
 def changed(self,change):
  d=pd.read_csv(self.c['data_file']);change(d);path=self.base/'data.csv';d.to_csv(path,index=False);self.c['data_file']=str(path)
 def test_registry_and_centering(self):
  self.assertEqual(registry().get(MODEL).get_model_info().id,MODEL)
  d,m,q=load(self.c,self.base);self.assertEqual(m['persons'],240);self.assertEqual(m['analysis_rows'],3360)
  self.assertTrue(np.allclose(d.groupby('sid').xw.mean(),0));self.assertTrue(np.allclose(d.groupby('sid').tt.mean(),0));self.assertAlmostEqual(d.groupby('sid').xb.first().mean(),0)
 def test_duplicate_refused_with_rows(self):
  def change(d):d.loc[1,'day']=d.loc[0,'day']
  self.changed(change)
  with self.assertRaisesRegex(ValueError,'时间重复'):load(self.c,self.base)
 def test_inconsistent_between_covariate(self):
  self.changed(lambda d:d.loc.__setitem__((0,'Age'),90))
  with self.assertRaisesRegex(ValueError,'不一致'):load(self.c,self.base)
 def test_complete_case_counts_and_centers(self):
  self.changed(lambda d:d.loc.__setitem__((0,'M'),np.nan));d,m,q=load(self.c,self.base)
  self.assertEqual(m['excluded_missing_rows'],1);self.assertEqual(len(d),3359);self.assertTrue(np.allclose(d.groupby('sid').xw.mean(),0))
 def test_missing_m_and_overlap_refused(self):
  self.c['m']=''
  with self.assertRaises(ValueError):validate(self.c)
  self.c['m']=self.c['x']
  with self.assertRaises(ValueError):validate(self.c)
 def test_no_within_variation_refused(self):
  self.changed(lambda d:d.loc.__setitem__((slice(None),'M'),d.groupby('ID')['M'].transform('mean')))
  with self.assertRaisesRegex(ValueError,'个体内变异'):load(self.c,self.base)
 def test_real_mplus_mediation_parse(self):
  folder=ROOT/'tests/fixtures/mlm';expected=(folder/'mediation.inp').read_text();rows,d=parse(folder/'mediation.out',expected,3360)
  self.assertTrue(d['publishable']);iw=next(r for r in rows if r['term']=='IW')
  self.assertAlmostEqual(iw['estimate'],.224);self.assertLess(iw['ci_lower'],iw['estimate']);self.assertGreater(iw['ci_upper'],iw['estimate']);self.assertTrue(all(r['p'] is None for r in rows if r['fixed']))
  with self.assertRaisesRegex(ValueError,'语法'):parse(folder/'mediation.out',expected.replace('MLR','ML'),3360)
  with self.assertRaisesRegex(ValueError,'样本数'):parse(folder/'mediation.out',expected,333)
 def test_negative_variance_diagnostic(self):
  folder=ROOT/'tests/fixtures/mlm';s=(folder/'mediation.out').read_text().replace('0.792','-0.792');path=self.base/'bad.out';path.write_text(s);rows,d=parse(path,(folder/'mediation.inp').read_text(),3360);self.assertFalse(d['publishable']);self.assertTrue(any('负方差' in x for x in d['required_failures']))
 def test_syntax_levels_and_random_slope(self):
  d,m,q=load(self.c,self.base);s=generate(self.c,m);self.assertIn('iw=aw*bw;',s);self.assertNotIn('WITHIN = xx',s)
  self.c['mode']='random_slope';s=generate(self.c,m);self.assertIn('sl | yy ON xw;',s);self.assertIn('yy WITH sl;',s)
  s=generate(self.c,m,'null');self.assertNotIn(' ON ',s)
