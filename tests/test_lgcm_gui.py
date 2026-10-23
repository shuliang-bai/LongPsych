import os;os.environ['LONGPSYCH_LANG']='zh'  # these tests check the Chinese source texts; English is covered in test_english.py
import unittest
from unittest import mock

class LGCMGuiTests(unittest.TestCase):
    def test_load_demo_fills_column_choices(self):
        try:
            import tkinter as tk
            root=tk.Tk()
        except Exception as e:
            self.skipTest('no display: '+str(e))
        try:
            from longpsych.app.lgcm_gui import LGCMApp
            app=LGCMApp(root,on_back=lambda:None)
            with mock.patch.object(app,'error',side_effect=AssertionError) as error:
                app.load_demo()
            error.assert_not_called()
            self.assertTrue(app.idbox.cget('values'))
            self.assertTrue(app.wavebox.cget('values'))
        finally:
            root.destroy()

if __name__=='__main__':unittest.main()
