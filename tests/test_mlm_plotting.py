import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import unittest
from pathlib import Path
from longpsych.models.mlm.parser import parse
from longpsych.models.mlm.plotting import mediation_labels
class MediationPlotTests(unittest.TestCase):
 def setUp(self):
  p=Path(__file__).parent/'fixtures/mlm'
  self.rows,_=parse(p/'mediation.out',(p/'mediation.inp').read_text(),3360)
 def test_level_specific_paths_and_indirect(self):
  w=mediation_labels(self.rows,'WITHIN');b=mediation_labels(self.rows,'BETWEEN')
  self.assertIn('0.484',w[0]);self.assertIn('0.462',w[1]);self.assertIn('0.210',w[2]);self.assertIn('0.224',w[3])
  self.assertIn('0.583',b[0]);self.assertIn('0.509',b[1]);self.assertIn('0.302',b[2]);self.assertIn('0.297',b[3])
 def test_missing_is_not_zero(self):
  self.assertEqual(mediation_labels([],'WITHIN')[0],'a = —')
 def test_failed_diagnostics_remove_significance(self):
  self.assertNotIn('*',''.join(mediation_labels(self.rows,'WITHIN',False)))
