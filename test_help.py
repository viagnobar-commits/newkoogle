import base64
from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as u
import new_koogle_help as guide
import new_koogle_hub as hub
import new_koogle_m1_portal as portal
import new_koogle_m3_care as care
import new_koogle_m4_music as music
import new_koogle_m5_security as security
import new_koogle_m6_updater as updater
from tv_m2.web.tv_page import render_tv_html
from tv_m2.web.remote_page import render_remote_html
from tv_m2.web.subscribe_page import render_subscribe_html

def pages():
    return dict(hub=hub.HTML_HUB,manual=hub.MANUAL_HTML,m1=portal.HTML_M1,m2=render_tv_html("http://127.0.0.1:8892/remote","0000"),
        remote=render_remote_html(),subscribe=render_subscribe_html(),m3=care.HTML_M3,m4=music.HTML_M4,m5=security.HTML_M5,m6=updater.HTML_M6)

class Controls(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields=[]
        self.buttons=0
        self.triggers=0
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="button":
            self.buttons+=1
            if "data-nkhelp" in d:self.triggers+=1
        if tag in ("input","textarea","select") and d.get("type")!="hidden":
            self.fields.append(d.get("id",""))

class HelpTests(unittest.TestCase):
    def setUp(self):
        trust=patch("new_koogle_core.TRUST_FILE",Path(__file__).with_name("unused-test-pins.json"))
        trust.start()
        self.addCleanup(trust.stop)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher=patch.object(u,"ROOT",Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.key=Ed25519PrivateKey.generate()
        (u.ROOT/"publisher.pub").write_bytes(base64.b64encode(self.key.public_key().public_bytes_raw()))
    def env(self,revision=1):
        data={"schema":"newkoogle/help-1","reviewed":True,"revision":revision,
            "pages":{k:{"lines":["시험 문구 <script>"],"tips":{"c-date":"제공일 확인"}} for k in guide.GUIDES}}
        return {"data":data,"signature":base64.b64encode(self.key.sign(u.canonical(data))).decode()}
    def test_pages(self):
        self.assertEqual(set(pages()),set(guide.GUIDES))
        for key,src in pages().items():
            with self.subTest(key=key):
                out=guide.render(src,key)
                parsed=Controls()
                parsed.feed(out)
                self.assertEqual(parsed.triggers,1)
                self.assertEqual(out.count('id="help-modal"'),1)
                self.assertEqual(out.count('id="tip-enabled"'),1)
                self.assertFalse(set(parsed.fields)-set(guide.FIELDS),str(parsed.fields))
                self.assertIn("e.key==='F1'",out)
    def test_manual(self):
        out=guide.render(hub.MANUAL_HTML,"manual")
        self.assertLess(out.index('id="nk-latest"'),out.index('id="manual-body"'))
        self.assertIn('nk_manual_html_v1',out)
        self.assertIn('window.print()',out)
    def test_signed(self):
        guide.install(self.env())
        for key,src in pages().items():
            out=guide.render(src,key)
            self.assertIn("시험 문구 &lt;script&gt;",out)
            self.assertNotIn("시험 문구 <script>",out)
    def test_tampering(self):
        guide.install(self.env())
        x=self.env(2)
        x["data"]["pages"]["m6"]["lines"]=["altered"]
        with self.assertRaises(Exception):guide.install(x)
        self.assertEqual(guide.read()["revision"],1)
    def test_replay(self):
        guide.install(self.env())
        guide.install(self.env(2))
        with self.assertRaises(ValueError):guide.install(self.env())
        self.assertTrue((u.ROOT/"help.previous.json").exists())
    def test_partial_rejected(self):
        d=self.env()["data"]
        del d["pages"]["remote"]
        with self.assertRaises(ValueError):guide.validate(d)
    def test_offline(self):
        guide.install(self.env())
        with patch.object(u,"download",side_effect=OSError()):
            self.assertIn("실패",guide.check())
        self.assertEqual(guide.read()["revision"],1)
    def test_rollback(self):
        guide.install(self.env())
        with patch.object(guide,"read",side_effect=[self.env()["data"],ValueError()]):
            with self.assertRaises(ValueError):guide.install(self.env(2))
        self.assertEqual(guide.read()["revision"],1)
