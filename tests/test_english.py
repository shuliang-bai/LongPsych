import os,re,json,string,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from longpsych import i18n
from longpsych.i18n import using,tr,localize_example
from longpsych.bootstrap import registry,DEFAULT_MODEL
from longpsych.core.io import read_json
from longpsych.core.workflow import Workflow
from longpsych.models.clpm.data import MODEL as CLPM
from longpsych.models.mlm.data import MODEL as MLM
from longpsych.models.lgcm.batch import execute,import_output
import test_clpm,test_longpsych
ROOT=Path(__file__).resolve().parents[1]
CJK=re.compile(r'[　-〿一-鿿＀-￯]')
TEXT=('.md','.html','.csv','.svg','.txt')

def chinese_in(folder):
    found={}
    for p in Path(folder).rglob('*'):
        if p.suffix in TEXT and p.name not in ('input.csv',):
            hits=CJK.findall(p.read_text(encoding='utf-8'))
            if hits:found[p.name]=''.join(hits)[:40]
    return found

class EnglishTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.w=Workflow(registry())
 def tearDown(self):self.tmp.cleanup()
 def example(self,name):
  with using('en'):c=localize_example(read_json(ROOT/'examples'/name/'config.json'))
  c['data_file']=str(ROOT/'examples'/name/c['data_file']);c['output_dir']='run';c['language']='en';return c
 def test_catalog_placeholders_match(self):
  catalog=json.loads((ROOT/'longpsych/locales/en.json').read_text(encoding='utf-8'));fields=lambda s:sorted(f for _,f,spec,_ in string.Formatter().parse(s) if f is not None)
  for zh,en in catalog.items():
   if re.search(r'\{\d',zh):self.assertEqual(fields(zh),fields(en),zh)
 def test_clpm_report_in_english_while_interface_is_chinese(self):
  c=self.example('clpm');c['indirect']=[[0,0,1,2]];c['estimator']='ML'
  self.w.execute('prepare',CLPM,c,self.base);out=self.base/'run';(out/'model.out').write_text(test_clpm.fixture(c))
  c.pop('language');self.assertEqual(self.w.execute('report',CLPM,c,self.base)['state'],'rendered')
  self.assertEqual(chinese_in(out),{});self.assertIn('externally imported',(out/'report_zh.html').read_text())
 def test_chinese_run_stays_chinese_in_english_interface(self):
  c=read_json(ROOT/'examples/dsem/config.json');c['data_file']=str(ROOT/'examples/dsem/demo_SIMULATED.csv');c['output_dir']='run'
  self.w.execute('prepare',DEFAULT_MODEL,c,self.base);out=self.base/'run';(out/'model.out').write_text(test_longpsych.FIXTURE)
  with using('en'):self.w.execute('report',DEFAULT_MODEL,dict(c,language='en'),self.base)
  self.assertIn('外部导入',(out/'report_zh.md').read_text())
 def test_mlm_and_lgcm_reports_in_english(self):
  c=self.example('mlm');self.w.execute('prepare',MLM,c,self.base);out=self.base/'run';(out/'model.out').write_text((ROOT/'tests/fixtures/mlm/mediation.out').read_text())
  self.w.execute('report',MLM,c,self.base);self.assertEqual(chinese_in(out),{})
  results=(out/'results_zh.md').read_text(encoding='utf-8');self.assertIn('- Within M ← CS: B = ',results);self.assertIn('- Derived effect Within-person indirect',results)
  fix=ROOT/'tests/fixtures/lgcm/linear3';c=read_json(fix/'analysis_spec.json');c.update(data_file=str(fix/'data_SIMULATED.csv'),output_dir='lgcm',language='en')
  execute('prepare',c,self.base);name=c['lgcm']['candidates'][0]['id'];import_output(self.base/'lgcm',name,fix/'model.out');execute('report',c,self.base)
  self.assertEqual(chinese_in(self.base/'lgcm'),{})
 def test_interface_language_setting(self):
  with patch.dict(os.environ,{'LONGPSYCH_HOME':str(self.base)}),patch.object(i18n,'_interface',None):
   os.environ.pop('LONGPSYCH_LANG',None)
   self.assertEqual(i18n.interface_language(),'zh');i18n.set_interface_language('en')
   self.assertEqual(read_json(self.base/'settings.json')['language'],'en');i18n._interface=None;self.assertEqual(i18n.interface_language(),'en')
   self.assertEqual(tr('结果已生成。'),'Results generated. ')
 def test_getting_started_guide(self):
  from longpsych.app.home import GUIDE
  with using('en'):
   for text in (GUIDE,'新手指南','图文快速上手','用户指南','开始使用'):self.assertFalse(CJK.search(tr(text)),text)
  with patch.dict(os.environ,{'LONGPSYCH_HOME':str(self.base)}),patch.object(i18n,'_interface',None):
   i18n.set_interface_language('en');i18n.save_user_setting('guide_shown',True)
   self.assertEqual(read_json(self.base/'settings.json'),{'language':'en','guide_shown':True})
 def test_guides_exist_in_both_languages(self):
  from longpsych.app.common_ui import doc_link
  docs=ROOT/'docs'
  for name,en in (('LongPsych_用户指南.html','LongPsych_User_Guide.html'),('LongPsych_快速上手.html','LongPsych_Quick_Start.html')):
   with using('en'):self.assertEqual(tr(name),en)
   for lang in ('zh','en'):
    with using(lang):
     page=(docs/tr(name)).read_text(encoding='utf-8')
     for src in re.findall(r'src="([^"]+)"',page):self.assertTrue((docs/src).exists(),src)
  for lang in ('zh','en'):
   with using(lang):
    page=(docs/tr('LongPsych_用户指南.html')).read_text(encoding='utf-8')
    for section in ('clpm','ri-clpm','lgcm','dsem','mlm','troubleshooting'):self.assertIn(f'id="{section}"',page)
    self.assertTrue(doc_link('LongPsych_用户指南.html','lgcm').endswith('#lgcm'))
