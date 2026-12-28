import ast,sys,unittest,tempfile,os,json,types
from pathlib import Path
src=(Path(sys.argv.pop(1))/"aurora.py").read_text(encoding="utf-8")
tree=ast.parse(src)
names={"journal_path","read_journal","write_journal","append_marker","marker_time"}
exec(compile(ast.Module(body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names],type_ignores=[]),"journal","exec"),globals())
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.p=Path(self.temp.name)
    def test_roundtrip(self):
        p=self.p/"video.notes.json";write_journal(p,{"version":1,"text":"Набросок","markers":[]})
        append_marker(p,3723,"Позвонить")
        d=read_journal(p);self.assertEqual(d["text"],"Набросок");self.assertEqual(d["markers"],[{"sec":3723,"label":"Позвонить"}]);self.assertEqual(marker_time(3723),"01:02:03");self.assertFalse(list(self.p.glob("*.part")))
    def test_corruption_not_overwritten(self):
        p=self.p/"bad.notes.json";p.write_bytes(b"broken")
        with self.assertRaises(ValueError):append_marker(p,0,"")
        self.assertEqual(p.read_bytes(),b"broken")
    def test_independent_recording_notes(self):
        a=journal_path(self.p/"a.mp4");b=journal_path(self.p/"b.mp4")
        self.assertNotEqual(a,b);append_marker(a,10);self.assertEqual(read_journal(b)["markers"],[])
    def test_default_marker(self):
        p=self.p/"n.json";d=append_marker(p,-2,"");self.assertEqual(d["markers"][0],{"sec":0,"label":"Важный момент"})
if __name__=="__main__":unittest.main(verbosity=2)
