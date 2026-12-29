import contextlib
import ctypes
import io
import subprocess
import os
import tempfile
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import nk_dependencies as n


class DependencyTests(unittest.TestCase):
    def test_all_work_no_install(self):
        results={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":("c","VLC 3.0")}
        self.assertEqual(n.missing(results),[])
    def test_missing_only(self):
        self.assertEqual(n.missing({"ffmpeg":("a","ffmpeg version 1"),"streamlink":None,"vlc":("c","VLC 3.0")}),["streamlink"])
    @patch.object(n,"candidates",return_value=[Path("/test/ffmpeg")])
    @patch.object(n.subprocess,"run")
    def test_verify_valid(self,run,_):
        run.return_value=Mock(stdout="ffmpeg version 1",stderr="",returncode=0)
        self.assertEqual(n.verify("ffmpeg")[1],"ffmpeg version 1")
    @patch.object(n,"candidates",return_value=[Path("/test/ffmpeg")])
    @patch.object(n.subprocess,"run")
    def test_verify_wrong_output(self,run,_):
        run.return_value=Mock(stdout="something else",stderr="",returncode=0)
        self.assertIsNone(n.verify("ffmpeg"))
    @patch.object(n,"candidates",return_value=[Path("/test/ffmpeg")])
    @patch.object(n.subprocess,"run",side_effect=subprocess.TimeoutExpired("ffmpeg",4))
    def test_timeout(self,_,__):
        self.assertIsNone(n.verify("ffmpeg"))
    @patch.object(n,"refresh_path")
    @patch.object(n.subprocess,"run")
    def test_install_exact_no_upgrade(self,run,_):
        run.return_value=Mock(returncode=0)
        n.install("ffmpeg","winget.exe")
        run.assert_called_once()
        command=run.call_args.args[0]
        self.assertIn("Gyan.FFmpeg",command)
        self.assertIn("--no-upgrade",command)
        self.assertIn("--exact",command)
    def test_source_compile(self):
        self.assertTrue(n.preflight_sources())
    @patch.object(n,"busy_ports",return_value=[8890])
    @patch.object(n,"prioritize")
    @patch.object(n,"refresh_path")
    @patch.object(n,"check_tools",return_value={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":("c","VLC 3.0")})
    @patch.object(n,"install")
    @patch.object(n.subprocess,"call")
    @patch("builtins.input",return_value="y")
    @patch("sys.argv",["nk_dependencies.py"])
    def test_skip_install_and_fail_safe_busy_port(self,_,call,install,*rest):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),1)
        install.assert_not_called()
        call.assert_not_called()


    def test_registry_detection_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "vlc.exe"
            exe.touch()
            with patch.object(n, "registry_vlc_locations", return_value=[Path(tmp),exe]),                  patch.object(n, "candidates", return_value=[]):
                self.assertEqual(list(n.vlc_candidates()),[exe])

    def test_standard_program_files_detection_without_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "VideoLAN" / "VLC"
            folder.mkdir(parents=True)
            exe = folder / "vlc.exe"
            exe.touch()
            with patch.dict(os.environ, {"ProgramFiles":tmp},clear=True),                  patch.object(n, "registry_vlc_locations", return_value=[]),                  patch.object(n, "candidates", return_value=[]):
                self.assertEqual(list(n.vlc_candidates()),[exe])

    def test_portable_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "tools" / "vlc"
            folder.mkdir(parents=True)
            exe = folder / "vlc.exe"
            exe.touch()
            with patch.object(n,"BASE",Path(tmp)),                  patch.dict(os.environ,{},clear=True),                  patch.object(n,"registry_vlc_locations",return_value=[]),                  patch.object(n,"candidates",return_value=[]):
                self.assertEqual(list(n.vlc_candidates()),[exe])

    def test_vlc_metadata_and_payload_verified_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            exe=folder/"vlc.exe"
            for name in ("vlc.exe","libvlc.dll","libvlccore.dll"):
                (folder/name).touch()
            (folder/"plugins").mkdir()
            with patch.object(n,"vlc_candidates",return_value=[exe]),                  patch.object(n,"windows_vlc_version",return_value="3.0.23.0"),                  patch.object(n.subprocess,"run") as run:
                result=n.verify("vlc")
                self.assertEqual(result[0],str(exe))
                self.assertIn("3.0.23.0",result[1])
                run.assert_not_called()

    def test_vlc_incomplete_install_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"vlc.exe"
            exe.touch()
            with patch.object(n,"vlc_candidates",return_value=[exe]),                  patch.object(n,"windows_vlc_version") as ver:
                self.assertIsNone(n.verify("vlc"))
                ver.assert_not_called()

    def test_vlc_nonmatching_version_not_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); exe=folder/"vlc.exe"
            for name in ("vlc.exe","libvlc.dll","libvlccore.dll"):
                (folder/name).touch()
            (folder/"plugins").mkdir()
            with patch.object(n,"vlc_candidates",return_value=[exe]),                  patch.object(n,"windows_vlc_version",return_value=None):
                self.assertIsNone(n.verify("vlc"))

    def test_windows_version_resource_parsing(self):
        fixed=(ctypes.c_uint32 * 13)()
        fixed[0],fixed[2],fixed[3]=0xFEEF04BD,3 << 16,23 << 16
        identity=ctypes.create_unicode_buffer("VLC media player")
        translation=(ctypes.c_uint16*2)(0x0409,0x04b0)
        def query(_data,key,ptr,length):
            if key == "\\":
                item,count=fixed,ctypes.sizeof(fixed)
            elif key == r"\VarFileInfo\Translation":
                item,count=translation,ctypes.sizeof(translation)
            elif key == r"\StringFileInfo\040904b0\ProductName":
                item,count=identity,len(identity)
            else:
                return False
            ptr._obj.value=ctypes.addressof(item)
            length._obj.value=count
            return True
        dll=Mock()
        dll.GetFileVersionInfoSizeW.return_value=512
        dll.GetFileVersionInfoW.return_value=True
        dll.VerQueryValueW.side_effect=query
        with patch.object(n.os,"name","nt"), patch.object(ctypes,"WinDLL",return_value=dll,create=True):
            self.assertEqual(n.windows_vlc_version("C:/VLC/vlc.exe"),"3.0.23.0")

    def test_vlc_winget_id_and_no_upgrade(self):
        with patch.object(n,"refresh_path"),              patch.object(n.subprocess,"run",return_value=Mock(returncode=0)) as run:
            n.install("vlc","winget.exe")
            args=run.call_args.args[0]
            self.assertEqual(args[:5],["winget.exe","install","--id","VideoLAN.VLC","--exact"])
            self.assertIn("--no-upgrade",args)
            self.assertIn("--accept-package-agreements",args)
            self.assertNotIn("--ignore-security-hash",args)

    def test_only_vlc_installs_then_rechecks(self):
        good={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":("c","VLC 3.0")}
        before=dict(good,vlc=None)
        with patch("sys.argv",["nk_dependencies.py","--approved"]),              patch.object(n,"preflight_sources",return_value=True),              patch.object(n,"refresh_path"),              patch.object(n,"check_tools",side_effect=[before,good]),              patch.object(n,"candidates",side_effect=lambda _: iter([Path("winget.exe")])),              patch.object(n,"verify",return_value=None),              patch.object(n,"install") as install,              patch.object(n,"prioritize"),              patch.object(n,"busy_ports",return_value=[]),              patch("builtins.input",return_value="y"),              patch.object(n.subprocess,"call",return_value=0),              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),0)
            install.assert_called_once_with("vlc","winget.exe")

    def test_vlc_install_failure_no_loop(self):
        result={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":None}
        with patch("sys.argv",["nk_dependencies.py","--approved"]),              patch.object(n,"preflight_sources",return_value=True),              patch.object(n,"refresh_path"),              patch.object(n,"check_tools",return_value=result),              patch.object(n,"candidates",side_effect=lambda _: iter([Path("winget.exe")])),              patch.object(n,"verify",return_value=None),              patch.object(n,"install") as install,              patch.object(n.subprocess,"call") as start, patch("builtins.input",return_value="n"),              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),1)
            install.assert_called_once_with("vlc","winget.exe")
            start.assert_not_called()

    def test_check_only_no_install(self):
        result={"ffmpeg":("a","ffmpeg version 1"),"streamlink":("b","streamlink 1"),"vlc":None}
        with patch("sys.argv",["nk_dependencies.py","--check"]),              patch.object(n,"refresh_path"),              patch.object(n,"check_tools",return_value=result),              patch.object(n,"install") as install,              patch.object(n.subprocess,"call") as start,              contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(n.main(),2)
            install.assert_not_called()
            start.assert_not_called()

    def test_core_only_skips_install(self):
        with patch("sys.argv",["nk_dependencies.py","--core-only"]), \
             patch.object(n,"preflight_sources",return_value=True), \
             patch.object(n,"check_tools") as check, \
             patch.object(n,"install") as install, \
             patch.object(n,"launch_hub",return_value=0) as launch:
            self.assertEqual(n.main(),0)
            check.assert_not_called()
            install.assert_not_called()
            launch.assert_called_once_with(False)

    def test_environment_handoff(self):
        with patch.dict(os.environ,{},clear=True):
            n.prioritize({"vlc":("/some/folder/vlc.exe","VLC 3.0")})
            self.assertEqual(os.environ["NK_VLC_EXE"],"/some/folder/vlc.exe")
            self.assertEqual(os.environ["PATH"].split(os.pathsep)[0],str(Path("/some/folder")))


if __name__=="__main__":
    unittest.main()
