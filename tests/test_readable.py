import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import unittest
from longpsych.core.readable import markdown,document
from longpsych.app.common_ui import set_document

class ReadableTests(unittest.TestCase):
    def test_report_structure_and_escaping(self):
        s=markdown('# 中文报告\n\n## 拟合\n\n| 指标 | 值 |\n|---|---|\n| CFI | 0.95 |\n\n<script>alert(1)</script>\n\n[错误链接](javascript:alert)\n\n**结论**',toc=True)
        self.assertIn('<table>',s);self.assertIn('<strong>结论</strong>',s)
        self.assertIn('href="#s2"',s);self.assertNotIn('<script>',s);self.assertNotIn('href="javascript:',s)
        self.assertIn('charset="utf-8"',document('报告',s))
    def test_desktop_help_is_readonly_and_styled(self):
        class Text:
            def __init__(self):self.parts=[];self.state=None
            def configure(self,**kw):self.state=kw['state']
            def delete(self,*args):self.parts=[]
            def insert(self,index,text,tags):self.parts.append((text,tags))
        t=Text();set_document(t,'# 测量质量\n\n**注意**先反向计分\n- 第一波\n> 请核查')
        visible=''.join(p[0] for p in t.parts)
        self.assertNotIn('**',visible);self.assertNotIn('#',visible)
        self.assertIn(('测量质量',('h1',)),t.parts);self.assertEqual(t.state,'disabled')
