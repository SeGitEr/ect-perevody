import ast,sys,math,unittest
from pathlib import Path
root=Path(sys.argv.pop(1));tree=ast.parse((root/"aurora.py").read_text(encoding="utf-8"))
names={"chord_down","rising_edges","ring_lengths"}
scope={"math":math}
exec(compile(ast.Module(body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names],type_ignores=[]),"compact","exec"),scope)
chord=scope["chord_down"];edges=scope["rising_edges"];ring=scope["ring_lengths"]
class Tests(unittest.TestCase):
    def test_operator_alt_v(self):
        self.assertTrue(chord(1,ord("V"),{0x12,ord("V")}.__contains__))
        self.assertFalse(chord(1,ord("V"),{0x12,0x11,ord("V")}.__contains__))
    def test_press_and_release(self):
        keys={1:(1,88),2:(1,86)};pressed={0x12,88}.__contains__
        now,new=edges(keys,set(),pressed);self.assertEqual(new,{1})
        now,new=edges(keys,now,pressed);self.assertFalse(new)
        now,new=edges(keys,now,set().__contains__);self.assertFalse(now)
        now,new=edges(keys,now,{0x12,86}.__contains__);self.assertEqual(new,{2})
    def test_ring_silence(self):self.assertEqual(ring(0,7),ring(0,0));self.assertEqual(set(ring(0,0)),{1.5})
    def test_ring_audio(self):
        self.assertGreater(max(ring(.9,0)),max(ring(.2,0)));self.assertNotEqual(ring(.7,0),ring(.7,1))
    def test_ring_limits(self):self.assertLessEqual(max(ring(5,2)),9.5);self.assertEqual(ring(-2,3),ring(0,0))
if __name__=="__main__":unittest.main(verbosity=2)
