"""Isolated v40.5-review.3 source/monitor/security regressions. No production data or live API calls."""
import base64
import copy
import datetime as dt
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import neulbom_updates as u
import neulbom_m6_updater as m6
import neulbom_core as core
import neulbom_rates as rates
import neulbom_help as guide

def html(links="",content="Stable observation",banner=""):
    return ("<html><head><title>Public page</title></head><body><nav>"+banner+"</nav><main>"
            +"<p>"+content+" " + "Public official source description. "*20+"</p>"+links+
            "</main></body></html>").encode()

LAW_SEQ="2100000001234"
def law_index(notice="보건복지부고시 제2027-1호",seq=LAW_SEQ):
    return html('<input type="hidden" id="admRulSeq" value="'+seq+'">',content=rates.TITLE+" "+notice)
def law_body(content="base",notice="보건복지부고시 제2027-1호"):
    return html(content=rates.TITLE+" "+notice+" 제1조 "+content+" "+("합성 시험 자료 "*120))
def law_fetch(url,content="base"):
    if url==rates.LAW:return law_index()
    if url.endswith("admRulSeq="+LAW_SEQ):return law_body(content)
    raise AssertionError("unexpected law URL")
def rss(rows):
    from xml.etree.ElementTree import Element,SubElement,tostring
    root=Element("rss");channel=SubElement(root,"channel")
    SubElement(channel,"title").text="Google Search Central Documentation Updates"
    for guid,title,day,desc in rows:
        item=SubElement(channel,"item")
        for k,v in (("guid",guid),("title",title),("pubDate",day),("link","https://developers.google.com/search/updates#january-2027"),("description",desc)):
            SubElement(item,k).text=v
    return tostring(root,encoding="utf-8")

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.state=self.root/"updates";self.state.mkdir()
        self.day=dt.date(2027,1,2)
        self.key=Ed25519PrivateKey.generate()
        for obj,attr,value in [(u,"ROOT",self.state),(u,"today",lambda:self.day),(core,"TRUST_FILE",self.root/"absent.json")]:
            p=patch.object(obj,attr,value);p.start();self.addCleanup(p.stop)
        (self.state/"publisher.pub").write_bytes(base64.b64encode(self.key.public_key().public_bytes_raw()))
    def envelope(self,rev=1,release=None):
        data={"schema":"newkoogle/data-1","revision":rev,"reviewed":True,"note":"SYNTHETIC",
              "settings":dict(u.DEFAULTS,m1=6)}
        if release:data["release"]=release
        return {"data":data,"signature":base64.b64encode(self.key.sign(u.canonical(data))).decode()}
    def observe(self,key,raw,old=None):
        with patch.object(u,"download",return_value=raw):
            return u.inspect_source(key,old or {})
    def test_initial_observation_no_proposal(self):
        row=self.observe("m1",html('<a href="/search/notice">New document</a>'))
        self.assertEqual(row["result"],"최초 확인")
        self.assertEqual(row["documents"][0]["published"],None)
        self.assertIsNone(u._proposal("m1",{},row))
    def test_changed_document_creates_specific_proposal(self):
        a=self.observe("m1",html('<a href="/search/old">Old document</a>'))
        b=self.observe("m1",html('<a href="/search/old">Old document</a><a href="/search/new">New document <time itemprop="datePublished" datetime="2027-01-01">Jan 1</time></a>'),a)
        self.assertEqual(b["result"],"변경 감지")
        p=u._proposal("m1",a,b)
        self.assertEqual(p["new_document_count"],1)
        self.assertEqual(p["new_documents"][0]["published"],"2027-01-01")
        self.assertEqual(p["targets"],["neulbom_m1_portal.py"])
        self.assertTrue(p["regression"].startswith("미실행"))
        self.assertFalse(p["applied"])
        self.assertTrue(p["static_checks"][0]["syntax"]=="통과")
        s={};u._enqueue(s,p);u._enqueue(s,p)
        self.assertEqual(len(s["review_queue"]),1)
    def test_same_text_changed_href_detected(self):
        a=self.observe("m1",html('<a href="/search/old">Same document</a>'))
        b=self.observe("m1",html('<a href="/search/new">Same document</a>'),a)
        self.assertEqual(a["token"],b["token"])
        p=u._proposal("m1",a,b)
        self.assertEqual(p["new_document_count"],1)
        self.assertEqual(p["removed_document_count"],1)
        self.assertEqual(p["removed_documents"][0]["url"],"https://developers.google.com/search/old")
        self.assertIn("폐지",p["evidence_notice"])
        self.assertNotEqual(p["previous_digest"],p["current_digest"])
    def test_same_href_title_date_comparison(self):
        a=self.observe("m1",html('<a href="/search/notice">Old document</a>'))
        b=self.observe("m1",html('<a href="/search/notice">New document <time itemprop="datePublished" datetime="2027-01-01">Jan 1</time></a>'),a)
        p=u._proposal("m1",a,b)
        self.assertEqual((p["new_document_count"],p["removed_document_count"],p["modified_document_count"]),(0,0,1))
        self.assertEqual(p["modified_documents"][0]["after"]["published"],"2027-01-01")
    def test_migrate_review1_without_artificial_change(self):
        raw=html('<a href="/search/old">Same document</a>')
        old=self.observe("m1",raw)
        old["digest"]=old.pop("legacy_digest");old.pop("fingerprint_schema")
        new=self.observe("m1",raw,old)
        self.assertEqual(new["result"],"변동 없음")
        self.assertEqual(new["fingerprint_schema"],2)
        self.assertIsNone(u._proposal("m1",old,new))
        changed=self.observe("m1",html('<a href="/search/new">Same document</a>'),old)
        self.assertEqual(changed["result"],"변경 감지")
    def test_corrupt_state_not_overwritten(self):
        p=self.state/"state.json"
        for raw in (b"broken JSON",b'[]',b'{"sources":{"m1":{"ordinal":"bad"}}}',b'{"review_queue":[{"id":"bogus"}]}'):
            p.write_bytes(raw)
            self.assertTrue(u.status()["review"]["state_error"])
            with patch.object(u,"download") as fetch:
                with self.assertRaises(u.ReviewStateError):u.refresh(True)
                fetch.assert_not_called()
            with self.assertRaises(u.ReviewStateError):u.review_seen("a"*24)
            self.assertEqual(p.read_bytes(),raw)
    def test_worker_and_help_failures_do_not_block_other_sources(self):
        def inspect(key,old):
            if key=="hub":raise RuntimeError("synthetic worker failure")
            return dict(old,result="최초 확인",observed=False)
        with (patch.object(u,"download",return_value=b'{"status":"pending"}'),
              patch.object(guide,"check",side_effect=RuntimeError("synthetic help failure")),
              patch.object(u,"windows_release",return_value="offline"),
              patch.object(u,"inspect_source",side_effect=inspect)):
            u.refresh(True)
        state=u.status()
        self.assertIn("도움말 확인 실패",state["help"])
        self.assertIn("실패",state["sources"]["hub"]["result"])
        self.assertEqual(set(state["sources"]),set(u.SOURCES))
    def test_ordinary_time_not_treated_as_published(self):
        row=self.observe("m1",html('<a href="/search/new">A document <time datetime="2027-01-01">Jan 1</time></a>'))
        self.assertIsNone(row["documents"][0]["published"])
    def test_malicious_links_not_collected(self):
        links=''.join('<a href="'+url+'">Untrusted link</a>' for url in [
            'http://developers.google.com/http','https://evil.invalid/x','javascript:alert(1)',
            'https://developers.google.com@evil.invalid/x','https://developers.google.com:123/x',
            '/download.exe','/download.py','https://127.0.0.1/private'])
        row=self.observe("m1",html(links+'<a href="/search/valid">Valid document</a><script><a href="/search/hidden">Hidden link</a></script>'))
        self.assertEqual([d["url"] for d in row["documents"]],["https://developers.google.com/search/valid"])
    def test_ignore_header_and_script_change(self):
        old=self.observe("m1",html(content="Same content",banner="one"))
        new=self.observe("m1",html(content="Same content",banner="different <script>stuff</script>"),old)
        self.assertEqual(new["result"],"변동 없음")
    def test_unavailable_keeps_previous_success(self):
        old=self.observe("m1",html('<a href="/search/valid">Valid document</a>'))
        self.day+=dt.timedelta(days=1)
        with patch.object(u,"download",side_effect=OSError()):
            new=u.inspect_source("m1",old)
        self.assertEqual(new["documents"],old["documents"])
        self.assertEqual(new["success"],old["success"])
        self.assertFalse(new["observed"])
        self.assertIsNone(u._proposal("m1",old,new))
    def test_same_notice_content_change_still_review(self):
        with patch.object(u,"download",side_effect=lambda url:law_fetch(url,"첫 내용")):
            old=u.inspect_source("m3",{})
        with patch.object(u,"download",side_effect=lambda url:law_fetch(url,"변경 내용")):
            new=u.inspect_source("m3",old)
        self.assertEqual(old["token"],new["token"])
        p=u._proposal("m3",old,new);self.assertIsNotNone(p)
        self.assertIn("neulbom_rates.py",p["targets"]);self.assertFalse(p["applied"])
    def test_ministry_filters_unrelated_news(self):
        old=self.observe("m3_news",html('<a href="/board.es?list_no=1">장기요양 요양보호사 안내</a><a href="/board.es?list_no=2">다른 공지</a>'))
        new=self.observe("m3_news",html('<a href="/board.es?list_no=1">장기요양 요양보호사 안내</a><a href="/board.es?list_no=3">다른 발표</a>'),old)
        self.assertEqual(new["result"],"변동 없음")
        self.assertEqual(len(new["documents"]),1)
    def test_empty_ministry_list_is_not_proven_no_new_law(self):
        good=self.observe("m3_news",html('<a href="/board.es?list_no=1">장기요양 요양보호사 안내</a>'))
        row=self.observe("m3_news",html('<a href="/board.es?list_no=2">다른 공지</a>'),good)
        self.assertFalse(row["observed"])
        self.assertEqual(row["documents"],good["documents"])
        self.assertIn("실패",row["result"])
    def test_law_current_sequence_and_full_body(self):
        requests=[]
        def fetch(url):
            requests.append(url)
            return law_fetch(url)
        doc=rates.law_document(fetch)
        self.assertEqual(doc["notice"],"보건복지부고시 제2027-1호")
        self.assertEqual(doc["sequence"],LAW_SEQ)
        self.assertEqual(requests,[rates.LAW,"https://www.law.go.kr/LSW/admRulInfoR.do?admRulSeq="+LAW_SEQ])
    def test_law_rejects_malicious_sequence_and_mismatched_body(self):
        with self.assertRaises(ValueError):
            rates.law_document(lambda url:law_index(seq="https://evil.invalid/"))
        with self.assertRaises(ValueError):
            rates.law_document(lambda url:law_index() if url==rates.LAW else law_body(notice="보건복지부고시 제2027-2호"))
        with self.assertRaises(ValueError):
            rates.law_document(lambda url:law_index() if url==rates.LAW else law_index())
    def test_law_migration_same_notice_does_not_fake_change(self):
        old=dict(token="보건복지부고시 제2027-1호",digest="old",fingerprint_schema=2,documents=[])
        with patch.object(u,"download",side_effect=law_fetch):
            row=u.inspect_source("m3",old)
        self.assertEqual(row["result"],"수집 방식 변경 · 기준 확인")
        self.assertEqual(row["method"],"law_body")
        self.assertIsNone(u._proposal("m3",old,row))
    def test_ministry_explicit_registered_date_and_dedup(self):
        raw=html('<table><tr><td><a href="/board.es?list_no=1&amp;nPage=1">장기요양 요양보호사 안내</a></td><td data-label="등록일">2027-01-01</td></tr></table>')
        row=self.observe("m3_news",raw)
        self.assertTrue(row["observed"])
        self.assertEqual(len(row["documents"]),1)
        self.assertIsNone(row["documents"][0]["published"])
        self.assertEqual(row["documents"][0]["registered"],"2027-01-01")
        self.assertNotIn("nPage",row["documents"][0]["url"])
    def test_rss_multiple_items_share_month_but_not_identity(self):
        day="Fri, 01 Jan 2027 00:00:00 +0000"
        raw=rss([("a","First",day,"content A"),("b","Second",day,"content B")])
        a=self.observe("m1",raw)
        self.assertEqual(a["method"],"rss")
        self.assertEqual(len(a["documents"]),2)
        self.assertEqual(a["documents"][0]["published"],"2027-01-01")
        self.assertNotEqual(a["documents"][0]["identity"],a["documents"][1]["identity"])
        b=self.observe("m1",rss([("a","First",day,"content changed"),("b","Second",day,"content B")]),a)
        self.assertEqual(b["result"],"변경 감지")
        self.assertIsNotNone(u._proposal("m1",a,b))
    def test_rss_rejects_doctype_and_unsafe_link(self):
        with self.assertRaises(ValueError):
            u._rss_snapshot(b'<!DOCTYPE rss [<!ENTITY x "test">]><rss>&x;</rss>')
        data=rss([("a","First","Fri, 01 Jan 2027 00:00:00 +0000","content")])
        with self.assertRaises(ValueError):
            u._rss_snapshot(data.replace(b"https://developers.google.com",b"https://evil.invalid"))
    def test_rss_transition_from_legacy_is_baseline(self):
        old=self.observe("m1",html(content="HTML baseline"))
        new=self.observe("m1",rss([("a","First","Fri, 01 Jan 2027 00:00:00 +0000","content")]),old)
        self.assertEqual(new["result"],"수집 방식 변경 · 기준 확인")
        self.assertIsNone(u._proposal("m1",old,new))
    def test_windows_release_actual_tag_and_asset_conventions(self):
        def release(tag,pkg):
            return dict(tag_name=tag,draft=False,prerelease=False,assets=[dict(name=pkg,state="uploaded",size=100),dict(name="SHA256SUMS.txt",state="uploaded",size=5)])
        for tag,pkg,expected in [("neulbom-v40.5","Neulbom_40.5_Win64.zip","현재"),("neulbom-v40.4","Neulbom_40.4_Win64.zip","현재"),("v40.6","NEULBOM_Windows_v40.6.zip","새 Windows")]:
            with patch.object(u,"download",return_value=json.dumps(release(tag,pkg)).encode()):
                self.assertIn(expected,u.windows_release())
        with patch.object(u,"download",return_value=json.dumps(release("neulbom-v40.4","wrong.zip")).encode()):
            with self.assertRaises(ValueError):u.windows_release()
    def test_markdown_changelog_read_as_text(self):
        body=("# Release notes\nGemini API public change notes\n"+"Public text. "*80+
              "[Official detail](/docs/detail) [Untrusted](https://evil.invalid/a)").encode()
        row=self.observe("m4",body)
        self.assertTrue(row["observed"])
        self.assertEqual([d["url"] for d in row["documents"]],["https://aistudio.google.com/docs/detail"])
    def test_release_publication_and_prerelease_excluded(self):
        data=[dict(tag_name="v40.5",name="Test release",draft=False,prerelease=False,published_at="2027-01-01T14:00:00Z",
                   html_url="https://github.com/viagnobar-commits/newkoogle/releases/tag/v40.5"),
              dict(tag_name="v99.0",draft=False,prerelease=True,published_at="2027-01-02T00:00:00Z")]
        row=self.observe("release",json.dumps(data).encode())
        self.assertEqual(row["token"],"v40.5")
        self.assertEqual(row["documents"][0]["published"],"2027-01-01")
        self.assertEqual(len(row["documents"]),1)
        g=self.observe("m7",json.dumps(dict(data[0],tag_name="4.8-stable")).encode())
        self.assertEqual(g["token"],"4.8-stable")
    def test_future_date_and_oversize_rejected(self):
        self.assertIsNone(u._published("2028-01-01"))
        self.assertIsNone(u._published("2027-02-30"))
        self.assertFalse(self.observe("m1",b"x"*2_000_001)["observed"])
    def test_static_check_only_parse_no_execute(self):
        p=self.root/"neulbom_m1_portal.py"
        code=b"raise RuntimeError('must never execute')\n"
        p.write_bytes(code);p.with_suffix(".txt").write_bytes(code)
        self.assertEqual(u._source_check([p.name],self.root)[0]["syntax"],"통과")
        p.with_suffix(".txt").write_bytes(b"mismatch")
        self.assertEqual(u._source_check([p.name],self.root)[0]["mirror"],"누락/불일치")
        p.write_bytes(b"invalid =")
        self.assertEqual(u._source_check([p.name],self.root)[0]["syntax"],"실패/누락")
    def test_queue_bound_and_pending_preference(self):
        state={"review_queue":[dict(id=str(i),state="검토 필요") for i in range(80)]}
        state["review_queue"][5]["state"]="검토 확인"
        u._enqueue(state,dict(id="new",state="검토 필요"))
        self.assertEqual(len(state["review_queue"]),80)
        self.assertNotIn("5",[x["id"] for x in state["review_queue"]])
        self.assertEqual(state["review_overflow"],1)
    def test_persist_review_seen_no_apply(self):
        a=self.observe("m1",html(content="one"));b=self.observe("m1",html(content="two"),a)
        p=u._proposal("m1",a,b)
        core.atomic_write_json(self.state/"state.json",{"review_queue":[p]})
        out=u.review_seen(p["id"])
        self.assertFalse(out["applied"])
        self.assertEqual(u.status()["review"]["reviewed"],1)
        self.assertIsNone(u.active())
        with self.assertRaises(ValueError):u.review_seen("bad")
    def test_signed_update_tamper_and_replay(self):
        u.apply(self.envelope())
        self.assertEqual(u.setting("m1"),6)
        u.apply(self.envelope(2))
        self.assertTrue((self.state/"backup-1.json").is_file())
        bad=self.envelope(3);bad["data"]["settings"]["m1"]=9
        with self.assertRaises(Exception):u.apply(bad)
        with self.assertRaises(ValueError):u.apply(self.envelope(1))
        self.assertEqual(u.active()["revision"],2)
    def test_unsigned_no_key(self):
        (self.state/"publisher.pub").unlink()
        with self.assertRaises(FileNotFoundError):u.apply(self.envelope())
        self.assertIsNone(u.active())
    def test_signed_apply_disk_failure_reverts(self):
        u.apply(self.envelope())
        with patch.object(u,"active",side_effect=[{"revision":1},ValueError("verify fail")]):
            with self.assertRaises(ValueError):u.apply(self.envelope(2))
        self.assertEqual(u.active()["revision"],1)
    def test_signed_candidate_does_not_execute_and_rejects_old(self):
        candidate=b"raise RuntimeError('never execute downloaded source')\n"
        rel=lambda v:dict(version=v,commit="a"*40,sha256=hashlib.sha256(candidate).hexdigest())
        u.apply(self.envelope(1,rel("40.5")))
        with patch.object(u,"download") as fetch:
            self.assertIn("준비하지 않음",u.stage_release());fetch.assert_not_called()
        u.apply(self.envelope(2,rel("40.6")))
        with patch.object(u,"download",return_value=b"wrong"):
            with self.assertRaises(ValueError):u.stage_release()
        with patch.object(u,"download",return_value=candidate):
            self.assertIn("실행/적용 안 함",u.stage_release())
        self.assertEqual((self.state/"staged"/"NEULBOM_v40.6_All_Source.py.txt").read_bytes(),candidate)
    def test_scheduler_persists_candidate_and_rechecks_care_daily(self):
        changed=[False]
        real_inspect=u.inspect_source
        def source(key,old):
            if key!="m3":
                return dict(old,result="최초 확인",observed=False)
            return real_inspect(key,old)
        def fake_download(url):
            if url==rates.LAW or url.endswith("admRulSeq="+LAW_SEQ):
                return law_fetch(url,"updated" if changed[0] else "base")
            return b'{"status":"pending"}'
        with (patch.object(u,"download",side_effect=fake_download),patch.object(guide,"check",return_value="offline"),
              patch.object(u,"windows_release",return_value="offline"),patch.object(u,"inspect_source",side_effect=source) as lookup):
            u.refresh();u.refresh()
            self.assertEqual(lookup.call_count,len(u.SOURCES))
            self.assertEqual(u.status()["review"]["pending"],0)
            self.assertNotIn("success",u.status())
            self.day+=dt.timedelta(days=1);changed[0]=True
            u.refresh()
            self.assertEqual(lookup.call_count,len(u.SOURCES)+5)
            self.assertEqual(u.status()["review"]["pending"],1)
            u.refresh(True)
            self.assertEqual(u.status()["review"]["pending"],1)
    def test_upgrade_refreshes_changed_collectors_once(self):
        stamp=self.day.isoformat()
        old_sources={k:dict(ordinal=self.day.toordinal(),result="변동 없음") for k in u.SOURCES}
        core.atomic_write_json(self.state/"state.json",dict(day=stamp,sources=old_sources))
        def inspect(k,old):return dict(old,result="최초 확인",observed=False)
        with (patch.object(u,"download",return_value=b'{"status":"pending"}'),patch.object(guide,"check",return_value="offline"),
              patch.object(u,"windows_release",return_value="metadata checked") as release,
              patch.object(u,"inspect_source",side_effect=inspect) as lookup):
            u.refresh();u.refresh()
        self.assertEqual({c.args[0] for c in lookup.call_args_list},{"m1","m3","m3_news"})
        self.assertEqual(lookup.call_count,3)
        release.assert_called_once()
    def test_law_failed_weekly_check_retries_next_day(self):
        root=self.root/"rates";root.mkdir()
        clock=[self.day]
        count=[0]
        def law():
            count[0]+=1
            if count[0]==1:raise OSError("synthetic")
            return dict(notice="보건복지부고시 제2027-1호",url="https://www.law.go.kr/LSW/admRulInfoR.do?admRulSeq="+LAW_SEQ)
        with (patch.object(rates,"ROOT",root),patch.object(rates,"today",side_effect=lambda:clock[0]),
              patch.object(rates,"download",return_value=b'{"status":"pending"}'),patch.object(rates,"law_document",side_effect=law)):
            rates.refresh();rates.refresh()
            self.assertEqual(count[0],1)
            self.assertFalse(rates.status()["law_ok"])
            clock[0]+=dt.timedelta(days=1)
            rates.refresh()
            self.assertEqual(count[0],2)
            self.assertTrue(rates.status()["law_ok"])
            self.assertEqual(rates.status()["weekly"],clock[0].isoformat())
    def test_http_review_confirmation_and_unsigned_apply_blocked(self):
        a=self.observe("m1",html(content="one"));b=self.observe("m1",html(content="two"),a)
        p=u._proposal("m1",a,b)
        core.atomic_write_json(self.state/"state.json",{"review_queue":[p]})
        server=ThreadingHTTPServer(("127.0.0.1",0),m6.M6Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def req(method,path,body=None,headers=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                c.request(method,path,body=None if body is None else json.dumps(body),headers=headers or {})
                resp=c.getresponse()
                return resp.status,resp.read()
            finally:c.close()
        try:
            st,raw=req("GET","/api/m6/news");self.assertEqual(st,200)
            self.assertEqual(json.loads(raw)["state"]["review"]["pending"],1)
            data={"id":p["id"],"confirmed":True}
            h={"Content-Type":"application/json","X-Neulbom":"review"}
            self.assertEqual(req("POST","/api/m6/review_seen",data,{"Content-Type":"application/json"})[0],403)
            self.assertEqual(req("POST","/api/m6/review_seen",data,dict(h,Origin="https://untrusted.invalid"))[0],403)
            self.assertEqual(req("POST","/api/m6/review_seen",dict(data,confirmed=False),h)[0],400)
            st,raw=req("POST","/api/m6/review_seen",data,h);self.assertEqual(st,200)
            self.assertFalse(json.loads(raw)["applied"])
            self.assertEqual(req("POST","/api/m6/apply",{"code":"pass"},h)[0],403)
        finally:
            server.shutdown();t.join();server.server_close()
    def test_local_source_write_http_guards(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),m6.M6Handler)
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        def req(path,headers):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
            try:
                c.request("POST",path,body='{"file":"neulbom_m6_updater.py"}',headers=headers)
                r=c.getresponse();code=r.status;r.read();return code
            finally:c.close()
        good={"Content-Type":"application/json","X-Neulbom":"source-write"}
        try:
            with (patch.object(m6,"export_all_to_txt",return_value={"ok":True}) as ex,
                  patch.object(m6,"rollback_module",return_value={"ok":True}) as rb):
                for path in ("/api/m6/rollback","/api/m6/export_txt"):
                    self.assertEqual(req(path,{"Content-Type":"application/json"}),403)
                    self.assertEqual(req(path,dict(good,Origin="https://other.invalid")),403)
                    self.assertEqual(req(path,dict(good,**{"Sec-Fetch-Site":"same-site"})),403)
                    self.assertEqual(req(path,good),200)
                ex.assert_called_once();rb.assert_called_once()
        finally:
            server.shutdown();t.join();server.server_close()
    def test_export_prechecks_all_before_any_write(self):
        one=self.root/"neulbom_a.py";one.write_text("a=1")
        old=one.with_suffix(".txt");old.write_text("old")
        two=self.root/"neulbom_b.py";two.write_text("bad syntax =")
        with patch.object(core,"BASE_DIR",self.root):
            with self.assertRaises(SyntaxError):m6.export_all_to_txt()
            self.assertEqual(old.read_text(),"old")
            two.write_text("b=2")
            self.assertEqual(m6.export_all_to_txt()["count"],2)
            self.assertEqual(old.read_bytes(),one.read_bytes())
    def test_rollback_source_and_mirror_recovery(self):
        src=self.root/"neulbom_m6_updater.py";src.write_bytes(b"x=2")
        mirror=src.with_suffix(".txt");mirror.write_bytes(b"x=2")
        backup=self.root/"backup";backup.mkdir();(backup/(src.name+"_latest_good")).write_bytes(b"x=1")
        original=core.atomic_write_bytes
        calls=[0]
        def fail_once(path,data):
            calls[0]+=1
            if calls[0]==2:raise OSError("synthetic failure")
            original(path,data)
        with patch.object(core,"BASE_DIR",self.root),patch.object(core,"BACKUP_DIR",backup):
            self.assertFalse(m6.rollback_module("../"+src.name)["ok"])
            with patch.object(core,"atomic_write_bytes",side_effect=fail_once):
                self.assertFalse(m6.rollback_module(src.name)["ok"])
            self.assertEqual(src.read_bytes(),b"x=2");self.assertEqual(mirror.read_bytes(),b"x=2")
            self.assertTrue(m6.rollback_module(src.name)["ok"])
            self.assertEqual(src.read_bytes(),b"x=1");self.assertEqual(mirror.read_bytes(),b"x=1")

if __name__=="__main__":unittest.main(verbosity=2)
