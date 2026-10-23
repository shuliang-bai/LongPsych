import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import copy,json,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
from longpsych.bootstrap import registry
from longpsych.core.workflow import Workflow
from longpsych.core.io import read_json,write_json
from longpsych.core.project import Project
from longpsych.models.lgcm.config import MODEL,candidate,validate
from longpsych.models.lgcm.data import load
from longpsych.models.lgcm.syntax import generate
from longpsych.models.lgcm.parser import parse,check_spec
from longpsych.models.lgcm.plugin import LGCMPlugin
from longpsych.models.lgcm.predictions import predict
from longpsych.models.lgcm.batch import execute,import_output

FIX=Path(__file__).parent/'fixtures/lgcm'

def config():
 c=read_json(FIX/'linear3/analysis_spec.json');c.update(data_file=str(FIX/'linear3/data_SIMULATED.csv'),output_dir='run');return c

class LGCMTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_registry_and_capability_gates(self):
  self.assertEqual(registry().get(MODEL).get_model_info().id,MODEL)
  c=config();validate(c)
  for change in ['covariates','grouping','measurement']:
   bad=copy.deepcopy(c);bad['lgcm'][change]={'enabled':True} if change=='measurement' else ['age']
   with self.assertRaises(ValueError):validate(bad)
  c['constructs']*=2
  with self.assertRaises(ValueError):validate(c)
 def test_time_and_form_validation(self):
  c=config();c['lgcm']['candidates']=[candidate('quadratic')]
  with self.assertRaisesRegex(ValueError,'至少4'):validate(c)
  for times in ([0,0,1],[0,float('nan'),2],[0,1]):
   c=config();c['times']=times
   with self.assertRaises(ValueError):validate(c)
 def test_long_wide_and_xlsx_equivalence(self):
  c=config();d,meta=load(c,self.base);raw=pd.read_csv(c['data_file']);raw.to_excel(self.base/'data.xlsx',index=False)
  x=copy.deepcopy(c);x.update(data_file='data.xlsx',file_format='xlsx');dx,mx=load(x,self.base);np.testing.assert_allclose(d,dx,equal_nan=True,atol=1e-12)
  long=raw.melt(id_vars='id',var_name='wave',value_name='score');long['wave']=long['wave'].str.upper();long.to_csv(self.base/'long.csv',index=False)
  x=copy.deepcopy(c);x.update(data_file='long.csv',layout='long',wave_column='wave');x['constructs'][0]['columns']=['score'];dl,ml=load(x,self.base);np.testing.assert_allclose(d,dl,equal_nan=True);self.assertEqual(meta['sample_hash'],ml['sample_hash'])
  pd.concat([long,long.iloc[[0]]]).to_csv(self.base/'long.csv',index=False)
  with self.assertRaisesRegex(ValueError,'重复'):load(x,self.base)
 def test_explicit_inclusion_and_bad_values(self):
  c=config();raw=pd.DataFrame({'id':['a','b','c','d','e'],'t1':[1,2,3,None,4],'t2':[2,3,None,None,5],'t3':[3,4,None,None,6]});raw.to_csv(self.base/'small.csv',index=False);c['data_file']='small.csv'
  d,m=load(c,self.base);self.assertEqual((m['analysis_n'],m['one_wave_n'],m['all_missing_n']),(4,1,1))
  c['lgcm']['missing']['min_observed_waves']=2;self.assertEqual(load(c,self.base)[1]['analysis_n'],3)
  raw['t1']=raw['t1'].astype(object);raw.loc[0,'t1']='bad';raw.to_csv(self.base/'small.csv',index=False)
  with self.assertRaisesRegex(ValueError,'有限数值'):load(c,self.base)
 def test_fixed_zero_covariances_and_time_origin(self):
  c=read_json(FIX/'fixed_slope/analysis_spec.json');syntax,index=generate(c);self.assertIn('I WITH S@0;',syntax);self.assertIn('S@0;',syntax)
  c['time_origin']=.5;syntax,index=generate(c);self.assertIn('Y1@-0.5',syntax)
 def test_actual_mplus_snapshots_and_prediction_recovery(self):
  expected={'intercept3':[20],'linear3':[20,2],'quadratic4':[20,2,-.4],'quadratic8':[20,2,-.4],'fixed_slope':[20,2]}
  for name,truth in expected.items():
   r=LGCMPlugin().parse_output(FIX/name/'model.out');self.assertTrue(r.diagnostics['publishable'],(name,r.diagnostics['required_failures']))
   means=[x for x in r.parameters if x['section']=='Means' and x['standardization']=='unstandardized'];self.assertEqual(len(means),len(truth))
   for row,mu in zip(means,truth):self.assertLess(abs(row['estimate']-mu),max(.3,4*row['se']))
   c=read_json(FIX/name/'analysis_spec.json');t=np.asarray(c['times']);expected_y=sum(row['estimate']*t**k for k,row in enumerate(means));np.testing.assert_allclose(predict(c,r.parameters,t),expected_y)
 def test_real_negative_variance_blocks_conclusions(self):
  r=LGCMPlugin().parse_output(FIX/'negative_variance/model.out');self.assertFalse(r.diagnostics['publishable']);self.assertTrue(any('负方差' in s for s in r.diagnostics['required_failures']))
 def test_missing_means_disable_prediction(self):
  c=config();r=parse(FIX/'linear3/model.out');rows=[v for v in r['parameters'] if not (v['section']=='Means' and v['lhs']=='S')];self.assertIsNone(predict(c,rows,[0,1]))
 def test_output_identity_and_estimation_failure(self):
  c=config();c['times']=[0,1,2]
  with self.assertRaisesRegex(ValueError,'不一致'):check_spec(FIX/'linear3/model.out',generate(c)[0])
  text=(FIX/'linear3/model.out').read_text();p=self.base/'bad.out';p.write_text(text.replace('THE MODEL ESTIMATION TERMINATED NORMALLY','ESTIMATION FAILED'))
  with self.assertRaises(ValueError):parse(p)
 def test_duplicate_parameters_and_groups_are_rejected(self):
  text=(FIX/'linear3/model.out').read_text();p=self.base/'bad.out';p.write_text(text+'\nMODEL RESULTS\n Means\n I 20.0 .1 200 .000\n')
  with self.assertRaisesRegex(ValueError,'重复'):parse(p)
  p.write_text(text+'\n Group FEMALE\n')
  with self.assertRaisesRegex(ValueError,'多组'):parse(p)
 def test_missing_ci_and_standardization_stay_unavailable(self):
  text=(FIX/'linear3/model.out').read_text();text=text[:text.index('CONFIDENCE INTERVALS OF MODEL RESULTS')];p=self.base/'no_ci.out';p.write_text(text);r=parse(p)
  self.assertTrue(all('ci_lower' not in row for row in r['parameters']))
  p.write_text(text[:text.index('STANDARDIZED MODEL RESULTS')]);r=parse(p);self.assertEqual({x['standardization'] for x in r['parameters']},{'unstandardized'})
 def test_prepared_metadata_tamper_is_rejected(self):
  c=config();Workflow(registry()).execute('prepare',MODEL,c,self.base);path=self.base/'run/lgcm_metadata.json';path.write_text('{}')
  with self.assertRaisesRegex(ValueError,'已被修改'):Workflow(registry()).execute('report',MODEL,c,self.base)
 def test_external_import_export_and_roundtrip(self):
  c=config();execute('prepare',c,self.base);root=self.base/'run';name=c['lgcm']['candidates'][0]['id'];import_output(root,name,FIX/'linear3/model.out');dest=root/'candidates'/name
  r=read_json(dest/'analysis_result.json');self.assertEqual(r['source'],'external_unverified');self.assertTrue((dest/'figure1_growth.svg').exists())
  execute('report',c,self.base);self.assertIn('外部', (dest/'results_zh.md').read_text())
  from longpsych.core.export import export_report_package
  import zipfile
  export_report_package(dest,self.base/'report.zip')
  with zipfile.ZipFile(self.base/'report.zip') as z:self.assertTrue(all('model.dat' not in n and 'input.csv' not in n for n in z.namelist()))
  with self.assertRaisesRegex(ValueError,'不能覆盖'):import_output(root,name,FIX/'linear3/model.out')
 def test_batch_candidate_failure_isolated(self):
  c=config();c['lgcm']['candidates']=[candidate('intercept_only'),candidate('linear')]
  original=Workflow.execute
  def fail_one(self_,stage,model,child,base):
   if child['lgcm']['candidates'][0]['id']=='intercept_only':raise ValueError('test candidate failure')
   return original(self_,stage,model,child,base)
  with patch.object(Workflow,'execute',fail_one):m=execute('prepare',c,self.base)
  self.assertEqual(m['candidates']['intercept_only']['state'],'failed');self.assertEqual(m['candidates']['linear']['state'],'prepared')
 def test_gui_configuration_without_display(self):
  import tkinter as tk
  from longpsych.app.lgcm_gui import LGCMApp
  app=LGCMApp.__new__(LGCMApp);t=tk.Tcl();c=config()
  values={'sheet':'0','data':c['data_file'],'output':str(self.base),'layout':'wide','id':'id','wave_column':'','name':'score','waves':','.join(c['waves']),'times':','.join(map(str,c['times'])),'unit':'year','origin':'0','estimator':'ML','mplus':'/Applications/Mplus/mplus','missing':'-999','minimum':'1','residual':'free_by_wave'}
  app.v={k:tk.StringVar(t,value=v) for k,v in values.items()};app.mapping=[tk.StringVar(t,value=v) for v in c['constructs'][0]['columns']];app.forms={k:tk.BooleanVar(t,value=k=='linear') for k in ['intercept_only','linear','quadratic']};app.fixed={k:tk.StringVar(t,value='free') for k in ['I','S','Q']}
  result=app.config();validate(result);self.assertEqual(result['times'],c['times'])
 def test_cancelled_batch_records_interruption(self):
  c=config()
  with patch.object(Workflow,'execute',side_effect=KeyboardInterrupt):
   with self.assertRaises(KeyboardInterrupt):execute('all',c,self.base)
  m=read_json(self.base/'run/batch_manifest.json');self.assertEqual(m['state'],'interrupted');self.assertFalse((self.base/'run/.run.lock').exists())
 def test_scientific_tokens_and_fixed_sentinels(self):
  text=(FIX/'linear3/model.out').read_text();p=self.base/'scientific.out'
  text=text.replace('0.500','5.000D-01');p.write_text(text);r=parse(p)
  fixed=next(x for x in r['parameters'] if x['section']=='BY' and x['lhs']=='S' and x['rhs']=='Y2' and x['standardization']=='unstandardized')
  self.assertEqual(fixed['estimate'],.5);self.assertIsNone(fixed['p']);self.assertIsNone(fixed['z'])
if __name__=='__main__':unittest.main()
