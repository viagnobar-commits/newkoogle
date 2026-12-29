import json, unittest
from unittest.mock import patch
import new_koogle_updates as u

class WindowsRelease(unittest.TestCase):
    def check(self,tag,missing=False,**kwargs):
        obj=dict(tag_name=tag,draft=False,prerelease=False,assets=[
          dict(name=n,state="uploaded",size=123) for n in ("NEW_KOOGLE_Windows_"+tag+".zip","SHA256SUMS.txt")])
        if missing: obj["assets"].pop()
        obj.update(kwargs)
        with patch.object(u,"download",return_value=json.dumps(obj).encode()) as get:
            result=u.windows_release()
            get.assert_called_once_with(u.RELEASE_API)
            return result
    @patch.object(u,"CLIENT_VERSION","40.1")
    def test_versions(self):
        self.assertIn("새 Windows",self.check("v40.10"))
        self.assertIn("현재",self.check("v40.1.0"))
        self.assertIn("현재",self.check("v39.99"))
    def test_invalid(self):
        for arg in [dict(draft=True),dict(prerelease=True),dict(missing=True),dict(assets=[])]:
            with self.assertRaises(ValueError): self.check("v41.0",**arg)
        with self.assertRaises(ValueError): self.check("v41.0/other")
