import datetime as dt,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
import neulbom_rates as r
import neulbom_m3_care as m
from test_rates import sample
class CoverageTests(unittest.TestCase):
 def setUp(self):
  p=patch.object(r,"today",return_value=dt.date(2027,1,1))
  p.start()
  self.addCleanup(p.stop)
 def test_missing(self):
  with patch.object(r,'current',return_value=None):
   self.assertFalse(r.coverage()['verified'])
   self.assertIn("예시",r.coverage('2026-12-31')['message'])
   self.assertFalse(r.coverage('2027-01-02')['verified'])
   self.assertFalse(m.calculate_care_fee('1등급','방문요양',180,2,'일반(15%)',year=2027)['ok'])
 def test_coverage(self):
  with patch.object(r,'current',return_value={'tables':[sample("2027-01-01")]}):
   self.assertIn('TEST ONLY',r.coverage()['message'])
   self.assertTrue(r.coverage()['verified'])
 def test_pending(self):
  with tempfile.TemporaryDirectory() as t,patch.object(r,'ROOT',Path(t)),patch.object(r,'download',return_value=b'{"status":"pending"}'):
   r.core.atomic_write_json(Path(t)/'status.json',dict(success='2026-12-31',monthly='2027-01'))
   result=r.refresh(True)
   self.assertNotIn('success',result)
   self.assertFalse(result['coverage']['verified'])
 def test_invalid(self):
  with patch.object(r,'current',side_effect=ImportError()):
   self.assertFalse(r.coverage()['verified'])
