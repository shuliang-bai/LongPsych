import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import copy,importlib.util,json,os,re,shutil,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import pandas as pd
from longpsych.bootstrap import registry,DEFAULT_MODEL
from longpsych.models.dsem.plugin import DSEMPlugin
from longpsych.models.dsem.legacy import pipeline as legacy
from longpsych.core.workflow import Workflow
from longpsych.core.project import Project
from longpsych.core.io import read_json,sha256,write_json
from longpsych.core.export import export_report_package
from longpsych.core.registry import ModelRegistry
from longpsych.core.contracts import ModelInfo
from longpsych.app.gui import build_config
ROOT=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('baseline',ROOT/'tests/baseline/pipeline_v02.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
FIXTURE='''THE MODEL ESTIMATION TERMINATED NORMALLY
MODEL RESULTS
 Posterior One-Tailed 95% C.I.
 Estimate S.D. P-Value Lower 2.5% Upper 2.5% Significance
Within Level
Between Level
 Means
 AX 0.35 0.05 0.000 0.25 0.45 *
 AY 0.40 0.05 0.000 0.30 0.50 *
 XY 0.15 0.04 0.001 0.07 0.23 *
 YX -0.10 0.06 0.05 -0.22 0.02
 Variances
 AX 0.02 0.01 0.01 0.001 0.04 *
TECHNICAL 1 OUTPUT
'''
class LongPsychTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name)
  self.c=read_json(ROOT/'examples/dsem/config.json');self.c['data_file']=str(ROOT/'examples/dsem/demo_SIMULATED.csv');self.c['output_dir']='run'
  self.assertEqual(self.c['estimation']['random_effect_covariance'],'free')  # the example matches the GUI default
  self.c['estimation']['random_effect_covariance']='zero'  # v0.2 baseline for the regression tests
  self.plugin=DSEMPlugin();self.w=Workflow(registry())
 def tearDown(self):self.temp.cleanup()
 def prepare(self):return self.w.execute('prepare',DEFAULT_MODEL,self.c,self.base)
 def test_01_adapter_regression(self):
  a=self.base/'old';b=self.base/'new';a.mkdir();b.mkdir()
  old.prepare(self.c,self.base,a);bundle=self.plugin.prepare_data(self.c,self.base,b)
  for name in [p.name for p in a.iterdir() if p.name!='run_manifest.json']:
   new=(b/name).read_bytes()
   # 0.5.0 quotes category labels so '类别1 35人' no longer reads as '类别135人'.
   if name=='participants_zh.md':new=re.sub('中“([^”]*)”：'.encode(),'中\\1'.encode(),new)
   self.assertEqual((a/name).read_bytes(),new,name)
  for out in (a,b):(out/'model.out').write_text(FIXTURE)
  old.report(self.c,a);self.plugin.generate_results(self.c,bundle)
  # 0.5.0 adds one paragraph naming the random-effect covariance specification; everything else must match v0.2.
  note=('\n\n'+legacy.covariance_note(self.c)).replace('\n',os.linesep).encode()  # text-mode writes use CRLF on Windows
  for name in ('table3_lag_effects.csv','figure3_lag_effects.png','results_zh.md','report_zh.md'):
   new=(b/name).read_bytes()
   if name.endswith('.md'):self.assertEqual(new.count(note),1,name);new=re.sub('中“([^”]*)”：'.encode(),'中\\1'.encode(),new.replace(note,b''))
   self.assertEqual((a/name).read_bytes(),new,name)
 def test_random_effect_covariance_choice(self):
  self.prepare();inp=(self.base/'run/model.inp').read_text();self.assertIn('xy WITH yx@0;',inp)
  c=copy.deepcopy(self.c);c['estimation']['random_effect_covariance']='free';c['output_dir']='free'
  self.w.execute('prepare',DEFAULT_MODEL,c,self.base);inp=(self.base/'free/model.inp').read_text()
  self.assertIn('x y ax ay xy yx WITH x y ax ay xy yx;',inp);self.assertNotIn('@0',inp)
  self.assertIn('自由估计',(self.base/'free/methods_zh.md').read_text())
 def test_02_sid_all_roles(self):
  d=pd.read_csv(self.c['data_file']);baseline=self.base/'base';baseline.mkdir();old.prepare(self.c,self.base,baseline)
  expected=(baseline/'model.dat').read_bytes()
  for role,col in [('x','status'),('y','selfesteem'),('id','id'),('time','day')]:
   with self.subTest(role=role):
    c=copy.deepcopy(self.c);data=self.base/(role+'.csv');d.rename(columns={col:'sid'}).to_csv(data,index=False);c['data_file']=str(data)
    if role in ('x','y'):c[role]['column']='sid'
    else:c[role]='sid'
    out=self.base/role;out.mkdir();self.plugin.prepare_data(c,self.base,out)
    self.assertEqual(expected,(out/'model.dat').read_bytes())
 def test_03_project_report_and_export(self):
  m=self.prepare();self.assertEqual(m['state'],'prepared');out=self.base/'run'
  (out/'model.out').write_text(FIXTURE);m=self.w.execute('report',DEFAULT_MODEL,self.c,self.base)
  self.assertEqual(m['state'],'rendered');self.assertEqual(m['output_provenance']['source'],'external_unverified')
  result=read_json(out/'analysis_result.json');self.assertEqual(result['parameters'][2]['substantive_level'],'within_person')
  self.assertIn('外部导入',(out/'report_zh.md').read_text())
  archive=export_report_package(out,self.base/'report.zip')
  with zipfile.ZipFile(archive) as z:
   self.assertIn('table1_demographics.csv',z.namelist())
   self.assertFalse(any('input.csv' in n or 'PRIVATE' in n or 'manifest' in n or n=='model.dat' for n in z.namelist()))
 def test_04_tampered_data_rejected(self):
  self.prepare();p=self.base/'run/data/input.csv';p.write_text(p.read_text()+'\n')
  with self.assertRaisesRegex(ValueError,'快照'):self.w.execute('report',DEFAULT_MODEL,self.c,self.base)
 def test_05_tampered_syntax_rejected(self):
  self.prepare();p=self.base/'run/model.inp';p.write_text(p.read_text()+'\n')
  with self.assertRaisesRegex(ValueError,'model.inp'):self.w.execute('report',DEFAULT_MODEL,self.c,self.base)
 def test_06_missing_mplus_failure_recorded(self):
  self.prepare()
  with self.assertRaises(ValueError):self.w.execute('estimate',DEFAULT_MODEL,self.c,self.base)
  m=read_json(self.base/'run/project_manifest.json');self.assertEqual(m['state'],'failed');self.assertTrue(m['errors'])
  self.assertTrue((self.base/'run/model.dat').exists())
 def test_07_invalid_output_rejected(self):
  self.prepare();(self.base/'run/model.out').write_text(FIXTURE.replace('TERMINATED NORMALLY','FAILED'))
  with self.assertRaises(ValueError):self.w.execute('report',DEFAULT_MODEL,self.c,self.base)
  self.assertFalse((self.base/'run/results_zh.md').exists())
 def test_08_moved_run(self):
  self.prepare();shutil.move(self.base/'run',self.base/'moved');c=dict(self.c,output_dir='moved',data_file=str(self.base/'moved/data/input.csv'))
  (self.base/'moved/model.out').write_text(FIXTURE)
  m=self.w.execute('report',DEFAULT_MODEL,c,self.base);self.assertEqual(m['state'],'rendered')
 def test_09_registry_contract(self):
  class Broken:pass
  with self.assertRaises(TypeError):ModelRegistry().register(Broken())
  class Dummy:
   def get_model_info(self):return ModelInfo('test.only','0.0.1')
  from longpsych.core.registry import REQUIRED
  for name in REQUIRED:
   if name!='get_model_info':setattr(Dummy,name,lambda *args,**kw:None)
  r=ModelRegistry();r.register(Dummy());self.assertEqual(r.get('test.only').get_model_info().id,'test.only')
  with self.assertRaises(ValueError):r.get('not.available')
 def test_10_gui_config_to_core(self):
  v={'data':self.c['data_file'],'id':'id','time':'day','x':'status','y':'selfesteem','slots':'40','chains':'4','iterations':'10000','xlabel':'尊重','ylabel':'自尊','missing':'-999，NA','sample':'模拟数据','unit':'一天','seed':'20260928','mplus':''}
  c=build_config(v,[],self.base/'ui');self.assertEqual(self.w.execute('prepare',DEFAULT_MODEL,c,self.base)['state'],'prepared')
 def test_11_duplicate_guard(self):
  d=pd.read_csv(self.c['data_file']);p=self.base/'dup.csv';pd.concat([d,d.iloc[:1]]).to_csv(p,index=False);self.c['data_file']=str(p)
  with self.assertRaisesRegex(ValueError,'Duplicate'):self.prepare()
 def test_12_lock_and_nonoverwrite(self):
  self.prepare();before=sha256(self.base/'run/model.dat')
  with self.assertRaises(ValueError):self.prepare()
  self.assertEqual(before,sha256(self.base/'run/model.dat'))
  with Project(self.base/'run').lock():
   with self.assertRaises(RuntimeError):self.w.execute('report',DEFAULT_MODEL,self.c,self.base)
 def test_13_bound_output_tamper(self):
  self.prepare();out=self.base/'run';(out/'model.out').write_text(FIXTURE)
  Project(out).update(output_provenance={'source':'internal_bound','output_sha256':sha256(out/'model.out')})
  (out/'model.out').write_text(FIXTURE+'\n')
  with self.assertRaisesRegex(ValueError,'被替换'):self.w.execute('report',DEFAULT_MODEL,self.c,self.base)
 @unittest.skipIf(os.name=='nt','POSIX fixture runner; not actual Mplus')
 def test_14_process_binding_stub(self):
  stub=self.base/'fake_mplus';stub.write_text('#!/usr/bin/env python3\nfrom pathlib import Path\nPath("model.out").write_text('+repr(FIXTURE)+')\nprint("TEST STUB ONLY")\n');stub.chmod(0o755)
  self.c['mplus_executable']=str(stub);m=self.w.execute('all',DEFAULT_MODEL,self.c,self.base)
  self.assertEqual(m['state'],'rendered');self.assertEqual(m['output_provenance']['source'],'internal_bound')
  self.assertFalse(read_json(self.base/'run/analysis_result.json')['diagnostics']['automatic_convergence_verified'])
if __name__=='__main__':unittest.main()
