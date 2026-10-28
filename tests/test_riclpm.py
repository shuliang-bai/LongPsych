import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dataclasses import asdict
from longpsych.bootstrap import registry
from longpsych.core.io import read_json,write_json
from longpsych.core.workflow import Workflow
from longpsych.models.clpm.data import load,validate
from longpsych.models.clpm.parser import parse
from longpsych.models.riclpm.plugin import RICLPMPlugin
from longpsych.models.riclpm.syntax import MODEL,panel
ROOT=Path(__file__).resolve().parents[1]

class RICLPMTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name)
  self.c=read_json(ROOT/'examples/riclpm/config.json');self.c['data_file']=str(ROOT/'examples/riclpm/demo_SIMULATED.csv');self.c['output_dir']='run'
  self.text=(ROOT/'tests/fixtures/riclpm_simulated_mplus.out').read_text()
 def tearDown(self):self.temp.cleanup()
 def output(self,text=None):
  out=self.base/'model.out';out.write_text(self.text if text is None else text)
  write_json(self.base/'analysis_spec.json',self.c)
  return out
 def test_registry_and_minimum_waves(self):
  self.assertIsInstance(registry().get(MODEL),RICLPMPlugin)
  c=copy.deepcopy(self.c);c['waves']=c['waves'][:2];c['times']=[0,1]
  for x in c['constructs']:x['columns']=x['columns'][:2]
  with self.assertRaisesRegex(ValueError,'至少需要3波'):validate(c)
 def test_scope_must_be_explicit(self):
  for scope in ('all','baseline',None):
   c=dict(self.c,covariate_scope=scope)
   with self.assertRaisesRegex(ValueError,'random_intercepts'):validate(c)
 def test_decomposition_and_level_of_covariates(self):
  d,people,meta=load(self.c,self.base);s=panel(self.c,meta)
  self.assertIn('MODEL = NOCOV;',s);self.assertIn('ri1 BY c1t1@1 c1t2@1 c1t3@1 c1t4@1;',s)
  self.assertEqual(s.count(' BY '),15);self.assertEqual(s.count(' ON v1;'),3)
  self.assertIn('w1t1 BY c1t1@1;\nc1t1@0;\n[c1t1];\n[w1t1@0];\nw1t1;',s)
  self.assertIn('w3t3 IND w2t2 w1t1;',s)
  self.assertNotIn('c1t2 ON',s);self.assertNotIn('w1t1 ON v1',s)
  self.assertEqual(s.count('(p12)'),3)
 def test_real_mplus_snapshot(self):
  result=RICLPMPlugin().parse_output(self.output());raw=result.diagnostics
  self.assertEqual(raw['bootstrap_completed'],2000)
  self.assertEqual(len(raw['indirect']),2)
  self.assertEqual([(r['estimate'],r['ci_lower'],r['ci_upper']) for r in raw['indirect']],[(.056,.039,.073),(.057,.04,.074)])
  ri=[r for r in raw['variances'] if r['target']=='RI1' and r['standardization']=='unstandardized'][0]
  self.assertEqual(ri['estimate'],.82);self.assertEqual(len(raw['variances']),30)
  self.assertEqual({r['level'] for r in result.parameters},{'within','between'})
 def test_clpm_output_cannot_be_reused(self):
  wrong=self.text.replace('W1T','C1T').replace('W2T','C2T').replace('W3T','C3T')
  with self.assertRaisesRegex(ValueError,'个体内滞后'):RICLPMPlugin().parse_output(self.output(wrong))
 def test_negative_variance_and_nonpositive_matrix_stop_report(self):
  raw=parse(self.output())
  raw['variances'][0]['estimate']=-.1
  with patch('longpsych.models.riclpm.plugin.parse',return_value=raw):
   with self.assertRaisesRegex(ValueError,'负方差'):RICLPMPlugin().parse_output(self.base/'model.out')
  with self.assertRaisesRegex(ValueError,'非正定'):
   RICLPMPlugin().parse_output(self.output(self.text+'\nWARNING: THE LATENT VARIABLE COVARIANCE MATRIX IS NOT POSITIVE DEFINITE.\n'))
 def test_missing_variance_or_indirect_ci_is_rejected(self):
  for field in ('variances','indirect'):
   raw=parse(self.output())
   if field=='variances':raw[field]=[r for r in raw[field] if r['target']!='RI1']
   else:raw[field][0].pop('ci_upper')
   with self.subTest(field=field),patch('longpsych.models.riclpm.plugin.parse',return_value=raw):
    with self.assertRaises(ValueError):RICLPMPlugin().parse_output(self.base/'model.out')
 def test_actual_output_report_and_variance_table(self):
  w=Workflow(registry());w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run'
  (out/'model.out').write_text(self.text)
  result=w.execute('report',MODEL,self.c,self.base)
  self.assertEqual(result['state'],'rendered');self.assertTrue((out/'table6_variance_components.csv').exists())
  import pandas as pd
  variances=pd.read_csv(out/'table6_variance_components.csv')
  self.assertTrue((variances.standardization=='unstandardized').all())
  self.assertTrue(variances.p.between(0,1).all())
  report=(out/'report_zh.md').read_text()
  self.assertIn('个体内偏离',report);self.assertIn('仅预测随机截距',report)
  self.assertNotIn('未分离稳定个体差异',report)
  self.assertRegex(report,r'β=-?\d\.\d{3}，p (= \d\.\d{3}|< \.001)，');self.assertNotRegex(report,r'，p ?\d')
  table4=pd.read_csv(out/'table4_direct_effects.csv');self.assertEqual(list(table4.columns[:2]),['source_label','target_label'])
  self.assertIn('LongPsych RI-CLPM',(out/'report_zh.html').read_text())
 def test_maximum_dimensions_and_free_lags(self):
  c=copy.deepcopy(self.c);c.update(waves=[f'T{i+1}' for i in range(6)],times=list(range(6)),equal_ar=False,equal_cross=False,covariates=[],indirect=[],estimator='MLR')
  c['constructs']=[{'name':f'X{k}','columns':[f'x{k}t{t}' for t in range(6)]} for k in range(4)];validate(c)
  meta={'score_aliases':[f'c{k+1}t{t+1}' for t in range(6) for k in range(4)],'covariate_aliases':[]}
  s=panel(c,meta);self.assertEqual(s.count(' ON '),80);self.assertEqual(s.count(' BY '),28)
  self.assertNotIn('BOOTSTRAP =',s);self.assertNotIn('MODEL INDIRECT:',s)
 def test_gui_ri_config_roundtrip(self):
  import tkinter as tk
  from longpsych.app.clpm_gui import CLPMApp
  from longpsych.core.io import semantic_config
  app=CLPMApp.__new__(CLPMApp);interp=tk.Tcl();c=self.c
  values=dict(c,model_kind='RI-CLPM',data=c['data_file'],measurement=False,continuous_items=False,uniqueness=True,cfi_tolerance='.01',rmsea_tolerance='.015',mplus=c['mplus_executable'],missing='-999',waves=','.join(c['waves']),times=','.join(map(str,c['times'])))
  app.v={k:(tk.BooleanVar(interp,value=v) if isinstance(v,bool) else tk.StringVar(interp,value=str(v))) for k,v in values.items() if not isinstance(v,(dict,list))}
  app.constructs=[{'name':tk.StringVar(interp,value=x['name']),'columns':[tk.StringVar(interp,value=y) for y in x['columns']],'items':x['items']} for x in c['constructs']]
  app.indirect=c['indirect'];app.demographics=c['demographics']
  class Selection:
   def curselection(self):return range(len(c['covariates']))
   def get(self,i):return c['covariates'][i]
  app.covlist=Selection();built=app.config(self.base/'run')
  self.assertEqual(semantic_config(built),semantic_config(c))
 def test_gui_model_switch_and_config(self):
  import tkinter as tk
  from longpsych.app.clpm_gui import CLPMApp
  app=CLPMApp.__new__(CLPMApp);interp=tk.Tcl()
  app.v={'model_kind':tk.StringVar(interp,value='RI-CLPM'),'covariate_scope':tk.StringVar(interp,value='all')};app.modelnote=tk.StringVar(interp)
  class Combo:
   def configure(self,**kwargs):self.values=kwargs['values']
  app.scopecombo=Combo();app.model_changed()
  self.assertEqual(app.v['covariate_scope'].get(),'random_intercepts')
  self.assertIn('个体内',app.modelnote.get())
  app.v['model_kind'].set('CLPM');app.model_changed();self.assertEqual(app.v['covariate_scope'].get(),'all')

if __name__=='__main__':unittest.main()
