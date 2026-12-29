import base64,copy,datetime,hashlib,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as u
from export_update import export

class UpdateTests(unittest.TestCase):
    def setUp(self):
        trust=patch("new_koogle_core.TRUST_FILE",Path(__file__).with_name("unused-test-pins.json"))
        trust.start()
        self.addCleanup(trust.stop)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        f=patch.object(u,"ROOT",Path(tmp.name))
        f.start()
        self.addCleanup(f.stop)
        self.key=Ed25519PrivateKey.generate()
        (u.ROOT/"publisher.pub").write_bytes(base64.b64encode(self.key.public_key().public_bytes_raw()))
        self.data={"revision":1,"schema":"newkoogle/data-1","reviewed":True,"note":"TEST",
                   "settings":dict(u.DEFAULTS,m1=6,m2=[{"name":"TEST","url":"https://www.youtube.com/@example/live"}],
                                   m4=["lyria-3.5"],m5=["test.invalid"])}
    def bundle(self):
        return {"data":copy.deepcopy(self.data),"signature":base64.b64encode(self.key.sign(u.canonical(self.data))).decode()}
    def test_signed(self):
        u.apply(self.bundle())
        self.assertEqual(u.setting("m1"),6)
        self.assertEqual(u.setting("m2")[0]["name"],"TEST")
        self.assertEqual(u.setting("m4"),["lyria-3.5"])
        from new_koogle_m5_security import check_url_safety
        self.assertFalse(check_url_safety("https://a.test.invalid")["safe"])
    def test_key_absent(self):
        (u.ROOT/"publisher.pub").unlink()
        with self.assertRaises(FileNotFoundError):u.apply(self.bundle())
    def test_bad_signature(self):
        x=self.bundle()
        x["data"]["revision"]=2
        with self.assertRaises(Exception):u.apply(x)
        self.assertIsNone(u.active())
    def test_replay(self):
        u.apply(self.bundle())
        self.data["revision"]=2
        u.apply(self.bundle())
        self.data["revision"]=1
        with self.assertRaises(ValueError):u.apply(self.bundle())
        self.assertTrue((u.ROOT/"backup-1.json").is_file())
    def test_bad_settings(self):
        for k,v in (("m1",0),("m6",55),("m2",[{"name":"example","url":"http://localhost/"}]),("m5",["*"]),("m4",["x"])):
            self.data["settings"]=dict(u.DEFAULTS,**{k:v})
            with self.assertRaises(ValueError):u.apply(self.bundle())
    def test_rollback(self):
        u.apply(self.bundle())
        self.data["revision"]=2
        with patch.object(u,"active",side_effect=[{"revision":1},ValueError()]):
            with self.assertRaises(ValueError):u.apply(self.bundle())
        self.assertEqual(u.active()["revision"],1)
    def test_release(self):
        b=b"print('test')"
        self.data["release"]=dict(version="40.0",commit="a"*40,sha256=hashlib.sha256(b).hexdigest())
        u.apply(self.bundle())
        with patch.object(u,"download",return_value=b"bad"):
            with self.assertRaises(ValueError):u.stage_release()
        with patch.object(u,"download",return_value=b):
            u.stage_release()
        with self.assertRaises(ValueError):export("40.1",u.ROOT)
        self.assertEqual(export("40.0",u.ROOT).read_bytes(),b)
        with self.assertRaises(FileExistsError):export("40.0",u.ROOT)
    def test_offline(self):
        u.apply(self.bundle())
        with patch.object(u,"download",side_effect=OSError()):
            u.refresh()
        self.assertEqual(u.setting("m1"),6)
        self.assertTrue(all("실패" in item["result"] for item in u.status()["sources"].values()))
    def test_document_change(self):
        with patch.object(u,"download",side_effect=[b'{"info":{"version":"1"}}',b'{"info":{"version":"2"}}',OSError()]):
            x=u.inspect_source("m2",{})
            y=u.inspect_source("m2",x)
            self.assertEqual(y["result"],"변경 감지")
            self.assertEqual(u.inspect_source("m2",y)["token"],"2")
    def test_schedule(self):
        with patch.object(u,"today",return_value=datetime.date(2028,1,1)) as t,patch.object(u,"download",return_value=b'{"status":"pending"}'),patch.object(u,"inspect_source",return_value={"result":"최초 확인"}) as lookup:
            u.refresh()
            u.refresh()
            self.assertEqual(lookup.call_count,len(u.SOURCES))
            t.return_value+=datetime.timedelta(days=1)
            u.refresh()
            self.assertEqual(lookup.call_count,len(u.SOURCES)+1)
