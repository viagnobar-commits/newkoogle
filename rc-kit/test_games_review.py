import io, os, stat, subprocess, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import neulbom_m7_games as game
import neulbom_hub as hub

class Games(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name); self.folder=self.root/"games7"; self.folder.mkdir()
        game._child=None
    def zip(self, name, pairs):
        p=self.folder/name
        with zipfile.ZipFile(p,"w") as z:
            for n,b in pairs: z.writestr(n,b)
        return p
    def test_bad_members(self):
        for n in ("../other","/absolute","C:/file","a/../b"):
            with self.subTest(n=n):
                p=self.zip("x.zip",[(n,"x")])
                with zipfile.ZipFile(p) as z, self.assertRaises(ValueError): game.check_members(z)
    def test_raw_windows_backslash(self):
        # zipfile itself rewrites slashes when creating a ZIP on Windows.
        # Forge the raw filename bytes in both local and central headers
        # without changing their lengths; verify the reader's raw-name guard.
        p=self.zip("x.zip",[("a/b","x")])
        raw=p.read_bytes()
        self.assertEqual(raw.count(b"a/b"),2)
        p.write_bytes(raw.replace(b"a/b",b"a\\b"))
        with zipfile.ZipFile(p) as z, self.assertRaises(ValueError):
            game.check_members(z)
    def test_raw_nul(self):
        p=self.zip("x.zip",[("a/b","x")])
        raw=p.read_bytes()
        self.assertEqual(raw.count(b"a/b"),2)
        p.write_bytes(raw.replace(b"a/b",b"a\x00b"))
        with zipfile.ZipFile(p) as z, self.assertRaises(ValueError):
            game.check_members(z)
    def test_case_collision(self):
        p=self.zip("x.zip",[("A","x"),("a","y")])
        with zipfile.ZipFile(p) as z, self.assertRaises(ValueError): game.check_members(z)
    def test_symlink(self):
        item=zipfile.ZipInfo("link"); item.create_system=3; item.external_attr=(stat.S_IFLNK|0o777)<<16
        p=self.zip("x.zip",[(item,"elsewhere")])
        with zipfile.ZipFile(p) as z, self.assertRaises(ValueError): game.check_members(z)
    def test_hash_mismatch_no_extraction(self):
        self.zip("HapPack_10in1_v4.4_SAM.zip",[("happack_10in1_v44/project.godot","test")])
        self.assertIn("손상",game.start(self.root))
        self.assertFalse((self.folder/"happack_10in1_v44").exists())
    def test_valid_project_extract(self):
        p=self.zip("HapPack_10in1_v4.4_SAM.zip",[("happack_10in1_v44/project.godot","test")])
        with patch.object(game,"PACK_SHA256",game.sha_file(p)):
            self.assertEqual((game.ensure_project(self.folder)/"project.godot").read_text(),"test")
    def test_invalid_structure(self):
        p=self.zip("HapPack_10in1_v4.4_SAM.zip",[("unexpected/project.godot","test")])
        with patch.object(game,"PACK_SHA256",game.sha_file(p)), self.assertRaises(ValueError): game.ensure_project(self.folder)
    def test_unsupported_engine(self):
        p=self.folder/"engine";p.touch()
        for version,expected in ((b"4.8.stable.official",True),(b"4.8.1.stable.official",True),(b"4.7.stable.official",False),(b"4.8.beta.official",False)):
            with patch.object(game.subprocess,"run",return_value=subprocess.CompletedProcess([],0,version)):
                self.assertEqual(game.is_supported_engine(str(p)),expected)
    def test_version_probe_timeout(self):
        p=self.folder/"engine";p.touch()
        with patch.object(game.subprocess,"run",side_effect=subprocess.TimeoutExpired([],10)):
            self.assertFalse(game.is_supported_engine(str(p)))
    def test_no_raw_exe(self):
        (self.folder/"HapPack.exe").touch()
        with patch.object(game.subprocess,"Popen") as pop:
            self.assertIn("점검 필요",game.start(self.root));pop.assert_not_called()
    def test_broken_project_import(self):
        p=self.folder/"happack_10in1_v44";p.mkdir();(p/"project.godot").touch()
        engine=self.folder/"engine";engine.touch()
        with patch.dict(os.environ,{"NEULBOM_GODOT":str(engine)}), patch.object(game,"is_supported_engine",return_value=True),patch.object(game.subprocess,"run",side_effect=subprocess.CalledProcessError(1,[])):
            self.assertIn("점검 필요",game.start(self.root))
    def test_hub_stop_failure(self):
        with patch.object(hub,"_load_state",return_value={}),patch.object(hub,"_save_state"),patch.object(game,"stop",return_value=False),patch.object(game,"running",return_value=True),patch.object(hub.launcher,"pop_proc",return_value=None):
            self.assertFalse(hub.stop_all_modules()["ok"])

if __name__=="__main__": unittest.main()
