import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock
from longpsych.app.result_ui import artifacts,artifact_title,ReviewPanel,RESULT_PAGES,REVIEW_PAGES
class Value:
    def __init__(self):self.value=False
    def set(self,value):self.value=value
    def get(self):return self.value
class ResultUITests(unittest.TestCase):
    def test_artifacts_do_not_offer_private_rows(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('table1_sample.csv','model.dat','id_mapping_PRIVATE.csv','review.json','figure1_growth.png','report_zh.md','model.inp'):(root/name).touch()
            offered=[p.name for n in RESULT_PAGES[1:] for p in artifacts(root,n)]
            self.assertNotIn('model.dat',offered);self.assertNotIn('id_mapping_PRIVATE.csv',offered)
            self.assertIn('table1_sample.csv',offered);self.assertIn('figure1_growth.png',offered)
            self.assertEqual(artifact_title(root/'table1_sample.csv'),'Table 1 · 样本信息')
    def test_review_switch_clears_previous_checks(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a';b=root/'b';a.mkdir();b.mkdir()
            (a/'review.json').write_text(json.dumps({'missingness':True}))
            panel=ReviewPanel.__new__(ReviewPanel);panel.source=lambda:a;panel.variables={'missingness':Value()};panel.note=Value();panel.summary=Mock()
            panel.refresh();self.assertTrue(panel.variables['missingness'].get())
            panel.source=lambda:b;panel.refresh();self.assertFalse(panel.variables['missingness'].get())
            self.assertFalse((b/'review.json').exists())
    def test_pending_analysis_not_called_passed(self):
        panel=ReviewPanel.__new__(ReviewPanel);panel.source=lambda:None;panel.variables={};panel.note=Value();panel.summary=Mock();panel.refresh()
        rendered=''.join(c.args[1] for c in panel.summary.insert.call_args_list)
        self.assertIn('尚未生成检查结果',rendered);self.assertNotIn('必要自动检查未发现阻断项',rendered)
        self.assertEqual(REVIEW_PAGES,('自动检查','人工审核','报告导出'))
