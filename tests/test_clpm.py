import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import copy,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from itertools import combinations
import numpy as np
import pandas as pd
from longpsych.core.io import read_json,write_json
from longpsych.core.workflow import Workflow
from longpsych.core.export import export_report_package
from longpsych.bootstrap import registry
from longpsych.models.clpm.data import MODEL,load,validate,alias
from longpsych.models.clpm.syntax import panel,measurement
from longpsych.models.clpm.parser import parse
from longpsych.models.clpm.plugin import CLPMPlugin,duplicate_ri_draft
ROOT=Path(__file__).resolve().parents[1]

def fixture(c,df=9):
    """Synthetic parser fixture, NOT estimated data. Based on official Mplus section layout."""
    n=len(c['constructs']);w=len(c['waves']);edges=[]
    for t in range(w):
        if t:
            for a in range(n):
                for b in range(n):edges.append((alias(b,t),alias(a,t-1),'ON'))
        for a,b in combinations(range(n),2):edges.append((alias(a,t),alias(b,t),'WITH'))
        if not t or c.get('covariate_scope','all')=='all':
            for a in range(n):
                for v in range(len(c['covariates'])):edges.append((alias(a,t),f'v{v+1}','ON'))
    lines=['TEST FIXTURE ONLY','THE MODEL ESTIMATION TERMINATED NORMALLY',f'Estimator {c["estimator"]}',f'Chi-Square Test of Model Fit\n Value 22.50\n Degrees of Freedom {df}\n P-Value .01','RMSEA (Root Mean Square Error Of Approximation)\n Estimate .04\n 90 Percent C.I. .02 .07','CFI/TLI\n CFI .97\n TLI .95','SRMR (Standardized Root Mean Square Residual)\n Value .03']
    if c['indirect']:lines += [f'CINTERVAL(BOOTSTRAP);\nNumber of bootstrap draws\n Requested {c["bootstrap"]}\n Completed {c["bootstrap"]}']
    for ci in (False,True):
        for std in (False,True):
            lines+= [('CONFIDENCE INTERVALS OF ' if ci else '')+('STANDARDIZED ' if std else '')+'MODEL RESULTS']
            if std:lines+=['STDYX Standardization']
            for target,source,op in edges:
                lines += [f'{target.upper()} {op}',source.upper()+(' .01 .02 .03 .10 .17 .18 .19' if ci else (' .10 .04 2.50 .012' if std else ' .20 .08 2.50 .012'))]
            lines+=['Residual Variances',' C1T2 .80 .10 8.0 .000']
    for ci in (False,True):
        for std in (False,True):
            lines += [('CONFIDENCE INTERVALS OF ' if ci else '')+('STANDARDIZED ' if std else '')+'TOTAL, TOTAL INDIRECT, SPECIFIC INDIRECT, AND DIRECT EFFECTS']
            if std:lines+=['STDYX Standardization']
            for t,a,m,b in c['indirect']:
                lines += [f'Effects from {alias(a,t).upper()} to {alias(b,t+2).upper()}','Specific indirect',alias(b,t+2).upper(),alias(m,t+1).upper(),alias(a,t).upper()+(' .001 .002 .003 .014 .024 .026 .028' if ci else ' .014 .005 2.8 .005')]
    return '\n'.join(lines)+'\n'

class CLPMTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.base=Path(self.temp.name);self.c=read_json(ROOT/'examples/clpm/config.json');self.c['data_file']=str(ROOT/'examples/clpm/demo_SIMULATED.csv');self.c['output_dir']='run';self.w=Workflow(registry())
 def tearDown(self):self.temp.cleanup()
 def test_three_construct_full_paths(self):
  d,p,m=load(self.c,self.base);s=panel(self.c,m)
  self.assertEqual(s.count(' ON c'),18);self.assertEqual(s.count(' WITH '),9)
  self.assertIn('c3t2 ON c1t1 (p113);',s);self.assertIn('c1t2 ON c3t1 (p131);',s)
  self.assertIn('[c1t1 c2t1 c3t1];',s);self.assertNotIn('BSEED',s)
 def test_wide_long_identical(self):
  raw=pd.read_csv(self.c['data_file']);rows=[]
  for t in range(3):
   part=raw[['ID','Age','Gender01']].copy();part['wave']=f'T{t+1}'
   for x in self.c['constructs']:part[x['name']]=raw[x['columns'][t]]
   rows.append(part)
  pd.concat(rows).to_csv(self.base/'long.csv',index=False)
  c=copy.deepcopy(self.c);c.update(data_file='long.csv',layout='long',wave_column='wave')
  for x in c['constructs']:x['columns']=[x['name']];x['items']=[]
  a=load(self.c,self.base)[0];b=load(c,self.base)[0];pd.testing.assert_frame_equal(a,b,check_dtype=False)
 def test_excel_snapshot(self):
  raw=pd.read_csv(self.c['data_file']);raw.to_excel(self.base/'sample.xlsx',index=False)
  self.c.update(data_file='sample.xlsx',file_format='xlsx');self.w.execute('prepare',MODEL,self.c,self.base)
  self.assertTrue((self.base/'run/data/input.xlsx').exists())
 def test_duplicate_and_text_rejected(self):
  raw=pd.read_csv(self.c['data_file']);raw=pd.concat([raw,raw.iloc[:1]]);raw.to_csv(self.base/'bad.csv',index=False);self.c['data_file']='bad.csv'
  with self.assertRaisesRegex(ValueError,'一行'):load(self.c,self.base)
  raw=raw.iloc[:-1].copy();raw['Age']=raw.Age.astype(object);raw.loc[0,'Age']='unknown';raw.to_csv(self.base/'bad.csv',index=False)
  with self.assertRaisesRegex(ValueError,'数值'):load(self.c,self.base)
 def test_explicit_covariate_exclusion(self):
  raw=pd.read_csv(self.c['data_file']);raw.loc[0,'Age']=np.nan;raw.loc[1,[v for x in self.c['constructs'] for v in x['columns']]]=np.nan;raw.to_csv(self.base/'missing.csv',index=False);self.c['data_file']='missing.csv'
  d,_,m=load(self.c,self.base);self.assertEqual(m['missing_covariate_excluded_n'],1);self.assertEqual(m['all_scores_missing_n'],1);self.assertEqual(len(d),358)
 def test_measurement_identification(self):
  self.c['measurement']['enabled']=True;d,p,m=load(self.c,self.base)
  config=measurement(self.c,m,'configural');metric=measurement(self.c,m,'metric');scalar=measurement(self.c,m,'scalar')
  self.assertNotIn('(l1n2)',config);self.assertEqual(metric.count('(l1n2)'),3);self.assertEqual(scalar.count('(b1n1)'),3)
  self.assertIn('[f1t1@0];',scalar);self.assertIn('[f1t2*];',scalar);self.assertIn('[f1t2@0];',metric);self.assertIn('i1w1n1 WITH i1w3n1;',scalar)
 def test_constraints_and_estimator_guard(self):
  self.c['equal_cross']=True;self.c['times']=[0,1,3]
  with self.assertRaisesRegex(ValueError,'等间隔'):validate(self.c)
  self.c['times']=[0,1,2];self.c['indirect']=[[0,0,1,2]]
  with self.assertRaisesRegex(ValueError,'ML'):validate(self.c)
  self.c['estimator']='ML';validate(self.c);d,p,m=load(self.c,self.base);s=panel(self.c,m)
  self.assertIn('c3t3 IND c2t2 c1t1;',s);self.assertIn('BOOTSTRAP = 2000;',s);self.assertEqual(s.count('(p13)'),2)
 def test_parser_standardization_and_ci(self):
  p=self.base/'model.out';self.c['indirect']=[[0,0,1,2]];self.c['estimator']='ML';p.write_text(fixture(self.c));r=parse(p)
  rows=[x for x in r['direct'] if x['source']=='C1T1' and x['target']=='C3T2']
  self.assertEqual(len(rows),2);self.assertEqual(rows[0]['estimate'],.2);self.assertEqual(rows[1]['estimate'],.1);self.assertEqual(rows[0]['ci_lower'],.02)
  self.assertEqual(len(r['indirect']),2);self.assertEqual(r['indirect'][1]['ci_upper'],.026);self.assertEqual(r['bootstrap_completed'],2000);self.assertEqual(r['fit']['df'],9)
 def compact_fixture(self,request='C3T3 IND C2T2 C1T1;'):
  self.c.update(indirect=[[0,0,1,2]],estimator='ML')
  return ('MODEL INDIRECT:\n'+request+'\nOUTPUT: STDYX CINTERVAL(BOOTSTRAP);\n'+fixture(self.c).replace('Specific indirect\nC3T3\nC2T2\nC1T1','Indirect'))
 def test_compact_indirect_full_report(self):
  content=self.compact_fixture();self.w.execute('prepare',MODEL,self.c,self.base)
  out=self.base/'run';(out/'model.out').write_text(content)
  raw=parse(out/'model.out');self.assertEqual(len(raw['indirect']),2)
  for row in raw['indirect']:
   self.assertEqual((row['source'],row['mediator'],row['target']),('C1T1','C2T2','C3T3'))
   self.assertEqual((row['estimate'],row['ci_lower'],row['ci_upper']),(.014,.002,.026))
  self.assertEqual(self.w.execute('report',MODEL,self.c,self.base)['state'],'rendered')
  self.assertTrue((out/'table5_indirect_effects.csv').exists())
 def test_compact_indirect_ambiguous_or_missing_request_rejected(self):
  for request in ('','C3T3 IND C1T1;','C3T3 IND C2T2 C1T1; C3T3 IND C1T2 C1T1;'):
   with self.subTest(request=request):
    p=self.base/'model.out';p.write_text(self.compact_fixture(request))
    self.assertEqual(parse(p)['indirect'],[])
 def test_compact_indirect_wrong_mediator_rejected(self):
  content=self.compact_fixture('C3T3 IND C1T2 C1T1;')
  self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run/model.out';out.write_text(content)
  with self.assertRaisesRegex(ValueError,'未提取指定中介'):CLPMPlugin().parse_output(out)
 def test_compact_indirect_missing_ci_rejected(self):
  content=self.compact_fixture().replace('Indirect .001 .002 .003 .014 .024 .026 .028','Indirect unavailable')
  self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run/model.out';out.write_text(content)
  with self.assertRaisesRegex(ValueError,'未提取指定中介'):CLPMPlugin().parse_output(out)
 def test_full_report_and_private_export(self):
  self.c['indirect']=[[0,0,1,2]];self.c['estimator']='ML';self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run';(out/'model.out').write_text(fixture(self.c));m=self.w.execute('report',MODEL,self.c,self.base)
  self.assertEqual(m['state'],'rendered');self.assertTrue((out/'table5_indirect_effects.csv').exists());self.assertIn('外部导入',(out/'report_zh.html').read_text())
  z=export_report_package(out,self.base/'report.zip')
  with zipfile.ZipFile(z) as zip:
   self.assertIn('report_zh.html',zip.namelist());self.assertIn('Bai, S. (2026)',zip.read('HOW_TO_CITE.txt').decode());self.assertIn('figure2_paths.svg',zip.namelist());self.assertNotIn('model.dat',zip.namelist());self.assertFalse(any('input' in x for x in zip.namelist()))
 def test_bad_and_wrong_output_refused(self):
  self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run/model.out';out.write_text(fixture(self.c).replace('C1T1 ON','WRONG ON').replace('C1T1 .20','BAD .20'))
  with self.assertRaises(ValueError):CLPMPlugin().parse_output(out)
  out.write_text('*** ERROR')
  with self.assertRaises(ValueError):parse(out)
 def test_improper_solution_refused(self):
  self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run/model.out'
  out.write_text(fixture(self.c));CLPMPlugin().parse_output(out)
  out.write_text(fixture(self.c).replace(' C1T2 .80 .10 8.0 .000',' C1T2 -.05 .10 -0.5 .620'))
  with self.assertRaisesRegex(ValueError,'负方差'):CLPMPlugin().parse_output(out)
  out.write_text(fixture(self.c).replace('THE MODEL ESTIMATION TERMINATED NORMALLY','THE MODEL ESTIMATION TERMINATED NORMALLY\n\n     WARNING:  THE RESIDUAL COVARIANCE MATRIX (THETA) IS NOT POSITIVE\n     DEFINITE.\n'))
  with self.assertRaisesRegex(ValueError,'非正定'):CLPMPlugin().parse_output(out)
 def test_measurement_pending_not_fabricated(self):
  self.c['measurement']['enabled']=True;self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run';(out/'model.out').write_text(fixture(self.c));self.w.execute('report',MODEL,self.c,self.base)
  table=pd.read_csv(out/'table2_measurement.csv');self.assertTrue((table.status=='not estimated').all());self.assertNotIn('CFI',table)
 def test_ri_draft_preserves_mapping(self):
  self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run';c=read_json(out/'analysis_spec.json');p=duplicate_ri_draft(c,self.base/'RI',out);r=read_json(p/'ri_draft.json');self.assertEqual(r['constructs'],self.c['constructs']);self.assertEqual(r['covariates'],self.c['covariates']);self.assertEqual(r['status'],'ready_to_prepare');self.assertEqual(r['covariate_scope'],'random_intercepts');self.assertIn('riclpm.panel.continuous',[x.id for x in registry().list()])
 def test_saturated_fit_message(self):
  self.c['waves']=self.c['waves'][:2];self.c['times']=[0,1]
  for x in self.c['constructs']:x['columns']=x['columns'][:2]
  self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run';(out/'model.out').write_text(fixture(self.c,df=0));self.w.execute('report',MODEL,self.c,self.base);self.assertIn('自由度为0',(out/'results_zh.md').read_text())
 def test_four_construct_six_wave_scope(self):
  c=copy.deepcopy(self.c);c['constructs'].append({'name':'ZZ','columns':[]});c['waves']=[f'T{t}' for t in range(6)];c['times']=list(range(6));c['covariates']=[]
  for i,x in enumerate(c['constructs']):x['columns']=[f'col{i}_{t}' for t in range(6)]
  validate(c);meta={'score_aliases':[alias(k,t) for t in range(6) for k in range(4)],'covariate_aliases':[]};s=panel(c,meta);self.assertEqual(s.count(' ON '),80);self.assertEqual(s.count(' WITH '),36)

 def test_measurement_inputs_tamper_rejected(self):
  self.c['measurement']['enabled']=True;self.w.execute('prepare',MODEL,self.c,self.base)
  path=self.base/'run/measurement/metric/model.inp';path.write_text(path.read_text()+'! changed')
  with self.assertRaisesRegex(ValueError,'已被修改'):self.w.execute('report',MODEL,self.c,self.base)
 def test_bootstrap_provenance_required(self):
  self.c['indirect']=[[0,0,1,2]];self.c['estimator']='ML';self.w.execute('prepare',MODEL,self.c,self.base)
  out=self.base/'run/model.out';out.write_text(fixture(self.c).replace('CINTERVAL(BOOTSTRAP);','CINTERVAL;'))
  with self.assertRaisesRegex(ValueError,'bootstrap'):CLPMPlugin().parse_output(out)
 def test_measurement_execution_and_delta(self):
  self.c['measurement']['enabled']=True;self.w.execute('prepare',MODEL,self.c,self.base);out=self.base/'run'
  def fake(exe,syntax,workdir):
   from longpsych.core.io import sha256
   content=fixture(self.c)
   if Path(workdir).name=='metric':content=content.replace('CFI .97','CFI .965').replace('Estimate .04','Estimate .045')
   if Path(workdir).name=='scalar':content=content.replace('CFI .97','CFI .960').replace('Estimate .04','Estimate .050')
   (Path(workdir)/'model.out').write_text(content)
   return {'source':'internal_bound','output_sha256':sha256(Path(workdir)/'model.out')}
  with patch('longpsych.models.clpm.plugin.run_mplus',side_effect=fake),patch('longpsych.core.workflow.run_mplus',side_effect=fake):
   self.w.execute('estimate',MODEL,self.c,self.base)
  self.w.execute('report',MODEL,self.c,self.base);table=pd.read_csv(out/'table2_measurement.csv')
  self.assertAlmostEqual(table.iloc[1].delta_CFI,-.005);self.assertAlmostEqual(table.iloc[1].delta_RMSEA,.005)
  self.assertTrue(table.iloc[1].threshold_hint)
 def test_gui_config_without_display(self):
  import tkinter as tk
  from longpsych.app.clpm_gui import CLPMApp
  from longpsych.core.io import semantic_config
  app=CLPMApp.__new__(CLPMApp);interp=tk.Tcl();c=self.c;values=dict(c, data=c['data_file'],measurement=False,continuous_items=False,uniqueness=True,cfi_tolerance='.01',rmsea_tolerance='.015',mplus='',missing='-999',waves='T1,T2,T3',times='0,1,2')
  app.v={k:(tk.BooleanVar(interp,value=v) if isinstance(v,bool) else tk.StringVar(interp,value=str(v))) for k,v in values.items() if not isinstance(v,(dict,list))}
  app.constructs=[{'name':tk.StringVar(interp,value=x['name']),'columns':[tk.StringVar(interp,value=y) for y in x['columns']],'items':x['items']} for x in c['constructs']]
  app.indirect=[];app.demographics=c['demographics']
  class Selection:
   def curselection(self):return range(len(c['covariates']))
   def get(self,i):return c['covariates'][i]
  app.covlist=Selection();built=app.config(self.base/'run')
  self.assertEqual(semantic_config(built),semantic_config(c))

if __name__=='__main__':unittest.main()
