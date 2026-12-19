"""Regression: real/test records coexist in the UI library but never in automatic cleanup."""
import sys,unittest,types,tempfile
from pathlib import Path
src=(Path(sys.argv.pop(1))/"drive.py").read_text(encoding="utf-8")
m=types.ModuleType("drive");exec(compile(src,"drive.py","exec"),m.__dict__)
P="ect-perevody";T="ect-perevody-beta"
def folder(fid,tag):return {"id":fid,"name":"recordings","mimeType":"application/vnd.google-apps.folder","appProperties":{"app":tag},"trashed":False}
def video(fid,parent,tag,date="2025-01-01",**kw):
    return dict(id=fid,name=fid+".mp4",mimeType="video/mp4",parents=[parent],appProperties=dict(app=tag,recordedDate=date),**kw)

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.d=m.Drive(self.temp.name);self.calls=[]
        self.main=video("main","main-folder",P);self.beta=video("beta","beta-folder",T)
        self.false=video("wrong","main-folder",T);self.foreign=video("foreign","another",P)
        self.deleted=video("deleted","main-folder",P,trashed=True)
        self.bad_date=video("date","main-folder",P,"nonsense")
        self.folders=[folder("main-folder",P),folder("beta-folder",T)]
        self.files=[self.main,self.beta,self.false,self.foreign,self.deleted,self.bad_date]
        def listing(q):
            self.calls.append(q)
            if "mimeType = 'application/vnd.google-apps.folder'" in q:
                return self.folders # emulate badly filtered API response too
            return self.files
        self.d.list=listing
        self.permissions=[]
        def api(url,*args):
            if args:raise AssertionError("Unexpected write "+str(args))
            if "/about?" in url:return {"user":{"emailAddress":"account@example.test"}}
            fid=url.split("/files/",1)[1].split("?",1)[0].split("/",1)[0]
            if "/permissions" in url:return {"permissions":self.permissions}
            return next(f for f in self.files if f["id"]==fid)
        self.d.json_call=api
    def test_both_channels_and_dedup(self):
        self.files.append(self.main)
        result={f["id"]:f["channel"] for f in self.d.recordings()}
        self.assertEqual(result,{"main":"Основная","beta":"TEST"})
        self.assertEqual(self.d.library_data()["account"],"account@example.test")
    def test_manual_copy_main_requires_confirmed_public_permission(self):
        with self.assertRaises(RuntimeError):self.d.get_share_link("main",include_library=True)
        self.permissions=[{"type":"anyone","role":"reader","allowFileDiscovery":False}]
        self.assertIn("/main/view",self.d.get_share_link("main",include_library=True))
        self.assertIn("/beta/view",self.d.get_share_link("beta"))
        with self.assertRaises(RuntimeError):self.d.get_share_link("main")
        with self.assertRaises(RuntimeError):self.d.get_share_link("wrong",include_library=True)
        with self.assertRaises(RuntimeError):self.d.get_share_link("foreign",include_library=True)
    def test_empty_beta_still_returns_main(self):
        self.folders=[folder("main-folder",P)]
        self.assertEqual([f["id"] for f in self.d.recordings()],["main"])
    def test_duplicate_main_folders_are_browsable(self):
        self.folders.append(folder("second",P));self.files.append(video("another","second",P))
        self.assertEqual({f["id"] for f in self.d.recordings()},{"main","beta","another"})
    def test_cleanup_beta_only(self):
        self.d.folder=lambda create=False:"beta-folder"
        f,items=self.d.candidates(m.retention_cutoff())
        self.assertEqual(f,"beta-folder");self.assertEqual({x["id"] for x in items},{"beta"})
        self.assertFalse(m.expired(self.main,"main-folder",m.retention_cutoff()))
        self.assertEqual(m.TAG,T)
    def test_scope_unchanged(self):
        self.assertEqual(m.SCOPE,"https://www.googleapis.com/auth/drive.file")
if __name__=="__main__":unittest.main(verbosity=2)
