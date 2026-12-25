import ast, json, os, sys, tempfile, types, unittest
from pathlib import Path

source=(Path(sys.argv.pop(1))/"aurora.py").read_text(encoding="utf-8")
tree=ast.parse(source)
main=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="Main")
methods={n.name:n for n in main.body if isinstance(n,ast.FunctionDef)}
names={"record_target_path","record_target_rect","record_target_normalize","write_record_target","read_record_target","record_target_matches","desktop_bounds"}
left=(-1366,0,1366,768);right=(0,0,2560,1440);region=(-900,100,1200,400);layout=tuple(sorted((left,right)))
class Status:
    def setText(self,text):self.value=text
    def text(self):return getattr(self,"value","")
class MessageBox:
    @staticmethod
    def warning(*args):pass
def new_window():
    return types.SimpleNamespace(region=right,status=Status(),_record_area_pending=True,_record_area_visible=False,record_display_busy=True)
ns={"Path":Path,"json":json,"os":os,"old":types.SimpleNamespace(),"recording_displays":lambda:[(None,left,2,False),(None,right,1,True)],"QMessageBox":MessageBox}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]+[methods[n] for n in ("remember_record_target","restore_record_target","finish_record_area","validate_record_display")],type_ignores=[]),"target","exec"),ns)
def window():
    w=new_window()
    for n in ("remember_record_target","restore_record_target","finish_record_area","validate_record_display"):setattr(w,n,types.MethodType(ns[n],w))
    return w
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        ns["old"].ROOT=Path(self.tmp.name)/"profile"
        ns["recording_displays"]=lambda:[(None,left,2,False),(None,right,1,True)]
        self.path=ns["record_target_path"]()
    def test_region_on_second_monitor_and_cross_monitor(self):
        for r in ((-1200,20,500,600),region):
            a=window();a.record_area_overlay=types.SimpleNamespace(layout=layout,deleteLater=lambda:None)
            a.finish_record_area(r);self.assertTrue(self.path.exists())
            saved=self.path.read_bytes()
            a._record_area_pending=True;a.record_area_overlay=None
            a.finish_record_area(None);self.assertEqual(self.path.read_bytes(),saved)
            b=window();b.restore_record_target()
            self.assertEqual(b.region,r);self.assertEqual(b.record_area_layout,layout);self.assertIsNone(b.record_display);self.assertTrue(b.validate_record_display())
    def test_full_screen_and_changed_layout(self):
        a=window();a.region=left;a.record_display=left;a.record_area_layout=None;a.remember_record_target()
        b=window();b.restore_record_target();self.assertEqual(b.region,left);self.assertEqual(b.record_display,left);self.assertTrue(b.validate_record_display())
        ns["recording_displays"]=lambda:[(None,right,1,True)]
        c=window();c.restore_record_target();self.assertFalse(c.validate_record_display());self.assertEqual(c.region,left)
    def test_area_layout_changed_no_primary_fallback(self):
        a=window();a.region=region;a.record_area_layout=layout;a.remember_record_target()
        ns["recording_displays"]=lambda:[(None,right,1,True)]
        b=window();b.restore_record_target();self.assertFalse(b.validate_record_display());self.assertEqual(b.region,region)
    def test_bad_file_then_reselect(self):
        self.path.parent.mkdir();self.path.write_text("{broken",encoding="utf-8")
        a=window();a.restore_record_target();self.assertFalse(a.validate_record_display())
        a.region=region;a.record_area_layout=layout;a.remember_record_target();self.assertTrue(a.validate_record_display())
        self.assertEqual(ns["read_record_target"](self.path)["region"],region)
    def test_new_profile_and_invalid_data(self):
        a=window();a.restore_record_target();self.assertTrue(a.validate_record_display());self.assertFalse(self.path.exists())
        for r in ((0,0,0,4),(False,0,4,4),(10000,0,10,20)):
            with self.assertRaises(ValueError):ns["write_record_target"](self.path,{"version":1,"mode":"area","region":r,"layout":layout})
    def test_atomic_replacement(self):
        a=window();a.region=region;a.record_area_layout=layout;a.remember_record_target();self.assertEqual(list(self.path.parent.iterdir()),[self.path])
        a.region=left;a.record_area_layout=None;a.remember_record_target();self.assertEqual(ns["read_record_target"](self.path)["mode"],"full");self.assertEqual(list(self.path.parent.iterdir()),[self.path])
    def test_startup_hook(self):
        self.assertEqual(ast.unparse(methods["__init__"].body[-1]),"self.restore_record_target()")
        self.assertIn("self.remember_record_target()",ast.unparse(methods["full_screen"]))
if __name__=="__main__":unittest.main(verbosity=2)
