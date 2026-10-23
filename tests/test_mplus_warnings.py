import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import re,shutil,tempfile,unittest
from pathlib import Path
from longpsych.core.mplus import output_warnings,is_serious
from longpsych.models.lgcm.plugin import LGCMPlugin
from longpsych.models.mlm.parser import parse as parse_mlm
ROOT=Path(__file__).resolve().parents[1]
# Message layouts copied from Mplus 8.3 output.
PSI='''THE MODEL ESTIMATION TERMINATED NORMALLY

     WARNING:  THE LATENT VARIABLE COVARIANCE MATRIX (PSI) IS NOT POSITIVE
     DEFINITE.  THIS COULD INDICATE A NEGATIVE VARIANCE/RESIDUAL VARIANCE FOR A
     LATENT VARIABLE, A CORRELATION GREATER OR EQUAL TO ONE BETWEEN TWO LATENT
     VARIABLES, OR A LINEAR DEPENDENCY AMONG MORE THAN TWO LATENT VARIABLES.
     CHECK THE TECH4 OUTPUT FOR MORE INFORMATION.
     PROBLEM INVOLVING VARIABLE Q.



'''
CLUSTER='''*** WARNING
  One or more individual-level variables have no variation within a
  cluster for the following clusters.

     Variable   Cluster IDs with no within-cluster variation

      Y           202 130 348

   1 WARNING(S) FOUND IN THE INPUT INSTRUCTIONS

'''
TWO='''*** WARNING
  Input line exceeded 90 characters. Some input may be truncated.
*** WARNING
  Data set contains cases with missing on all variables.
  Number of deleted cases:  78
   2 WARNING(S) FOUND IN THE INPUT INSTRUCTIONS
'''

class MplusWarningTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_wrapped_messages_are_kept_whole(self):
  w=output_warnings(PSI);self.assertEqual(len(w),1);self.assertIn('NOT POSITIVE DEFINITE',w[0]);self.assertIn('VARIABLE Q',w[0]);self.assertTrue(is_serious(w[0]))
  w=output_warnings(CLUSTER);self.assertEqual(len(w),1);self.assertIn('no variation within a cluster',w[0]);self.assertIn('202 130 348',w[0]);self.assertFalse(is_serious(w[0]))
  w=output_warnings(TWO);self.assertEqual(len(w),2);self.assertIn('Number of deleted cases: 78',w[1])
 def test_lgcm_psi_warning_blocks_and_999_is_missing(self):
  fix=self.base/'q';shutil.copytree(ROOT/'tests/fixtures/lgcm/quadratic4',fix);p=fix/'model.out';text=p.read_text()
  self.assertTrue(LGCMPlugin().parse_output(p).diagnostics['publishable'])
  text=text.replace('THE MODEL ESTIMATION TERMINATED NORMALLY\n',PSI,1);lines=text.splitlines();start=next(i for i,l in enumerate(lines) if l.strip()=='STDYX Standardization')
  row=next(i for i in range(start,len(lines)) if re.fullmatch(r'\s+\w+(\s+-?\d+\.\d+){4}',lines[i]));name=lines[row].split()[0]
  lines[row]=f'    {name:<12}     999.000    999.000    999.000    999.000';p.write_text('\n'.join(lines)+'\n')
  r=LGCMPlugin().parse_output(p);d=r.diagnostics
  self.assertFalse(d['publishable']);self.assertTrue(any('NOT POSITIVE DEFINITE' in s for s in d['required_failures']))
  std=[x for x in r.parameters if x['standardization']=='STDYX' and x.get('source_line')==row+1]
  self.assertEqual(len(std),1);self.assertIsNone(std[0]['estimate']);self.assertIsNone(std[0]['se'])
 def test_lgcm_missing_standardized_section_blocks(self):
  fix=self.base/'q';shutil.copytree(ROOT/'tests/fixtures/lgcm/quadratic4',fix);p=fix/'model.out';lines=p.read_text().splitlines()
  start=next(i for i,l in enumerate(lines) if l.strip()=='STANDARDIZED MODEL RESULTS');end=next(i for i in range(start+1,len(lines)) if lines[i].strip() and not lines[i][:1].isspace() and lines[i].strip().isupper() and 'STANDARD' not in lines[i] and 'STDY' not in lines[i])
  p.write_text('\n'.join(lines[:start]+lines[end:])+'\n');d=LGCMPlugin().parse_output(p).diagnostics
  self.assertFalse(d['publishable']);self.assertTrue(any('STDYX' in s for s in d['required_failures']))
 def test_mlm_keeps_warning_text_without_blocking(self):
  folder=ROOT/'tests/fixtures/mlm';expected=(folder/'mediation.inp').read_text()
  p=self.base/'mediation.out';p.write_text((folder/'mediation.out').read_text().replace('INPUT READING TERMINATED NORMALLY\n',CLUSTER,1))
  rows,d=parse_mlm(p,expected,3360)
  self.assertTrue(d['publishable']);self.assertEqual(len(d['warnings']),1);self.assertIn('no variation within a cluster',d['warnings'][0])
if __name__=='__main__':unittest.main()
