import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_rates as r
import new_koogle_m3_care as m
from sign_rates import sign

def sample(day="2028-01-01",unit=12345):
    return dict(start=day,source=r.LAW,notice="TEST ONLY",reviewed=True,
        limits=dict.fromkeys(r.GRADES,1000000),care=dict.fromkeys(map(str,range(30,241,30)),unit),
        bath=dict.fromkeys(r.BATH,40000),extra=dict.fromkeys(["60","120","180","bath_worker"],1000),
        copay_bp=dict(zip(r.GROUPS,[1500,900,600,0])),insurance_bp100=1234)

class RateTests(unittest.TestCase):
    def setUp(self):
        trust=patch("new_koogle_core.TRUST_FILE",Path(__file__).with_name("unused-test-pins.json"))
        trust.start()
        self.addCleanup(trust.stop)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.day=dt.date(2028,1,1)
        for obj,attr,val in [(r,"ROOT",root/"fees"),(r.core,"BASE_DIR",root),(r.core,"BACKUP_DIR",root/"backup"),(r,"today",lambda:self.day)]:
            p=patch.object(obj,attr,val)
            p.start()
            self.addCleanup(p.stop)
        self.key=Ed25519PrivateKey.generate()
        self.env=sign(dict(schema=1,revision=1,tables=[sample()]),self.key)
        self.next=sign(dict(schema=1,revision=2,tables=[sample(),sample("2028-06-01",20000)]),self.key)
    def calc(self,**kw):
        return m.calculate_care_fee("1등급","방문요양",180,2,"일반(15%)",**kw)
    def test_missing(self):
        self.assertFalse(self.calc(year="2028")["ok"])
        self.assertFalse(self.calc(year="2027")["ok"])
        self.assertEqual(self.calc(year="2026")["unit_fee"],57020)
    def test_nl(self):
        with patch.object(m,"get_care_state",return_value={}):
            self.assertIn("중단",m.run_nl_care("2028년 1등급 수가 계산")["reply"])
            r.install(self.env)
            self.assertIn("TEST ONLY",m.run_nl_care("2028년 1월 1일 1등급 계산")["reply"])
    def test_dates(self):
        self.day=dt.date(2027,12,31)
        r.install(self.next)
        self.assertFalse(self.calc(service_date="2028-01-01")["ok"])
        self.day=dt.date(2028,6,1)
        self.assertEqual(self.calc()["unit_fee"],20000)
        self.assertEqual(self.calc(service_date="2028-05-31")["unit_fee"],12345)
        self.assertFalse(self.calc(year=2028)["ok"])
        self.assertFalse(self.calc(service_date="2028-06-01",year=2026)["ok"])
    def test_amounts(self):
        r.install(self.env)
        result=self.calc(severe_add=True)
        self.assertEqual(result["total_fee"],26690)
        self.assertEqual(result["nhis_pay"]+result["copay"],26690)
        self.assertEqual(m.calculate_care_fee("1등급",r.BATH[0],60,1,"기초수급(0%)",severe_add=True)["total_fee"],42000)
    def test_tamper(self):
        self.env["data"]["tables"][0]["limits"]["1등급"]=1
        with self.assertRaises(Exception):r.install(self.env)
        self.assertIsNone(r.current())
    def test_keys(self):
        r.install(self.env)
        with self.assertRaises(ValueError):r.install(sign(self.next["data"],Ed25519PrivateKey.generate()))
    def test_replay(self):
        r.install(self.env)
        r.install(self.next)
        self.assertTrue((r.ROOT/"backup-1.json").exists())
        with self.assertRaises(ValueError):r.install(self.env)
    def test_invalid(self):
        for key,value in [("care",{}),("source","https://example.org/"),("reviewed",False),("start","2028-02-31")]:
            with self.assertRaises(ValueError):sign(dict(schema=1,revision=1,tables=[dict(sample(),**{key:value})]),self.key)
    def test_rollback(self):
        r.install(self.env)
        with patch.object(r,"current",side_effect=[self.env["data"],ValueError()]):
            with self.assertRaises(ValueError):r.install(self.next)
        self.assertEqual(r.current()["revision"],1)
    def test_offline(self):
        r.install(self.env)
        with patch.object(r,"download",side_effect=OSError()),patch("new_koogle_m5_security.verify_modules_integrity",return_value={"mismatches":[],"status":"verified"}):
            self.assertIn("실패",r.refresh()["message"])
            self.assertEqual(self.calc()["unit_fee"],12345)
    def test_periodic(self):
        def fake(url):
            if url.endswith("publisher.pub"):return self.env["key"].encode()
            if url==r.FEED:return r.canonical(self.env)
            return (r.TITLE+" 보건복지부고시 제2028-1호").encode()
        with patch.object(r,"download",side_effect=fake) as dl,patch("new_koogle_m5_security.verify_modules_integrity",return_value={"mismatches":[],"status":"verified"}) as audit:
            self.assertEqual(r.refresh()["revision"],1)
            r.refresh()
            self.assertEqual(dl.call_count,3)
            self.day+=dt.timedelta(days=7)
            r.refresh()
            self.assertEqual(dl.call_count,5)
            self.day=dt.date(2028,2,1)
            r.refresh()
            self.assertEqual(audit.call_count,2)

    def test_reject_unregistered(self):
        with patch.object(r,"download",side_effect=[r.canonical(self.env),b"untrusted",OSError()]),patch("new_koogle_m5_security.verify_modules_integrity",return_value={"mismatches":[],"status":"verified"}):
            self.assertIn("실패",r.refresh()["message"])
            self.assertIsNone(r.current())
    def test_staff(self):
        row=sample()
        row["staff_pay"]=dict.fromkeys(["1","3","5","7","senior","rural"],500)
        r.install(sign(dict(schema=1,revision=1,tables=[row]),self.key))
        self.assertEqual(m.calc_staff_allowances(5,1970,True,True,60)["total_allowance"],1500)
    def test_backup_error(self):
        with patch.object(r.core,"backup_all_data",return_value={"ok":False}):
            with self.assertRaises(ValueError):r.install(self.env)
        self.assertIsNone(r.current())
