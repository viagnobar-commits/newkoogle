import sys
import unittest
from unittest.mock import patch
import START_NEULBOM as d
class Dispatcher(unittest.TestCase):
    def test_detect_windows(self):
        with patch.object(d.sys,"platform","win32"), patch("sys.argv",["START_NEULBOM.py","--core-only"]), patch.object(d.subprocess,"call",return_value=0) as run:
            self.assertEqual(d.main(),0)
            cmd=run.call_args.args[0]
            self.assertIn("NK_START.cmd",cmd)
            self.assertIn("--core-only",cmd)
            self.assertEqual(run.call_args.kwargs["env"]["NK_PYTHON_EXE"],sys.executable)
    def test_detect_linux(self):
        with patch.object(d.sys,"platform","linux"), patch("sys.argv",["START_NEULBOM.py","--embedded"]), patch.object(d.subprocess,"call",return_value=0) as run:
            self.assertEqual(d.main(),0)
            cmd=run.call_args.args[0]
            self.assertEqual(cmd[0],"/bin/bash")
            self.assertIn("--embedded",cmd)
    def test_unsupported_no_install(self):
        with patch.object(d.sys,"platform","darwin"),patch("sys.argv",["START_NEULBOM.py"]),patch.object(d.subprocess,"call") as run:
            self.assertEqual(d.main(),2)
            run.assert_not_called()

if __name__=="__main__": unittest.main()
