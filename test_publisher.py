import unittest,tempfile,json,base64
from pathlib import Path
from unittest.mock import patch
import publisher as p
import new_koogle_core as core
from test_rates import sample

class PublisherTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for mod,attr,path in [(p,"HOME","home"),(core,"TRUST_FILE","pins"),(p.settings,"ROOT","settings"),(p.rates,"ROOT","rates")]:
            f=patch.object(mod,attr,self.root/path)
            f.start()
            self.addCleanup(f.stop)
        self.pw="temporary-test-123"
        self.k=p.create("settings",self.pw)
        self.d=dict(schema="newkoogle/data-1",settings=p.settings.DEFAULTS,revision=1,note="test",reviewed=True)
        core.TRUST_FILE.write_text(json.dumps(dict(settings=p.public(self.k))))
    def test_backup(self):
        src=p.HOME/"settings.pem"
        self.assertIn(b"ENCRYPTED PRIVATE",src.read_bytes())
        with self.assertRaises(ValueError):p.unlock(src,"wrong")
        p.backup("settings",self.root,self.pw)
        with self.assertRaises(FileExistsError):p.backup("settings",self.root,self.pw,True)
        src.unlink()
        p.backup("settings",self.root,self.pw,True)
        self.assertEqual(p.public(p.unlock(src,self.pw)),p.public(self.k))
    def test_client(self):
        env=p.sign("설정",self.d,self.k)
        self.assertEqual(p.settings.verified(env),self.d)
        with self.assertRaises(ValueError):p.sign("설정",self.d,self.k,env)
        p.settings.verified(p.sign("설정",dict(self.d,revision=2),self.k,env))
        p.save(p.settings.ROOT/"publisher.pub",b"wrong")
        with self.assertRaises(ValueError):p.settings.verified(env)
    def test_help(self):
        d=dict(schema="newkoogle/help-1",revision=1,reviewed=True,pages={k:dict(lines=["test"],tips={}) for k in p.helpdata.GUIDES})
        self.assertEqual(p.helpdata.verified(p.sign("도움말",d,self.k)),d)
    def test_rates(self):
        data=dict(schema=1,revision=1,tables=[sample()])
        env=p.sign("수가",data,self.k)
        core.TRUST_FILE.write_text(json.dumps(dict(rates=p.public(self.k))))
        self.assertEqual(p.rates.verify(env),data)
        with self.assertRaises(ValueError):p.sign("수가",dict(data,revision=2,tables=[sample(unit=42)]),self.k,env)
    def test_publish(self):
        remote={p.BUNDLE:"{}","updates/catalog.json":'{"status":"pending"}',"updates/help.json":'{"status":"pending"}'}
        def fake(route,payload=None):
            if route.endswith("commits/main"):return {"sha":"base"}
            if route=="graphql":
                inp=payload["variables"]["i"]
                self.assertEqual(inp["expectedHeadOid"],"base")
                for item in inp["fileChanges"]["additions"]:
                    remote[item["path"]]=base64.b64decode(item["contents"]).decode()
                return {"data":{"createCommitOnBranch":{"commit":{"oid":"new"}}}}
            path=route.split("/contents/")[1].split("?")[0]
            if path=="updates":return []
            return {"content":base64.b64encode(remote[path].encode()).decode()}
        with patch.object(p,"api",fake):
            p.commit(*p.plan("설정",self.k))
            p.commit(*p.plan("설정",self.k,self.d))
            self.assertNotIn("PRIVATE",str(remote))
            self.assertEqual(p.settings.verified(json.loads(remote["updates/catalog.json"])),self.d)
            with self.assertRaises(ValueError):p.plan("설정",p.Ed25519PrivateKey.generate())
