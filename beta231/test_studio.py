"""Pure-source tests of key parsing, theme migration and disabled audio."""
import ast,sys,types,re,unittest,threading,tempfile
from pathlib import Path
root=Path(sys.argv.pop(1))
tree=ast.parse((root/'aurora.py').read_text(encoding='utf-8'))
env={'re':re}
exec(compile(ast.Module(body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='parse_hotkey'],type_ignores=[]),'parse','exec'),env)
parse=env['parse_hotkey']
theme={}
exec((root/'themes.py').read_text(encoding='utf-8'),theme)
class Tests(unittest.TestCase):
    def test_default_bindings(self):
        self.assertEqual(parse('ctrl+shift+r'),(6,82));self.assertEqual(parse('ctrl+shift+s'),(6,83));self.assertEqual(parse('ctrl+shift+p'),(6,80))
    def test_normalized_alias_order(self):self.assertEqual(parse('SHIFT+Control+F10'),parse('ctrl+shift+f10'))
    def test_win_and_navigation(self):self.assertEqual(parse('win+alt+page down'),(9,34))
    def test_bad_hotkeys(self):
        for key in ('','r','ctrl','ctrl+z+r','ctrl+f25','ctrl+unknown','ctrl++a'):
            with self.subTest(key=key),self.assertRaises(ValueError):parse(key)
    def test_six_themes(self):
        self.assertEqual(set(theme['THEMES']),{'ЕЦТ Classic','Aurora Flow','Midnight Glass','Emerald Depth','Neon Ribbon','Christmas Glow'})
        for name in theme['THEMES']:self.assertIn('QPushButton',theme['stylesheet'](name))
    def test_migrations(self):
        for a,b in [('Aurora Cloud','Aurora Flow'),('Светлая · ЕЦТ','ЕЦТ Classic'),('Неон · Violet Pulse','Aurora Flow'),('garbage','Aurora Flow'),('Emerald Pulse','Emerald Depth')]:self.assertEqual(theme['normalize_theme'](a),b)
    def test_muted_audio_no_device_access(self):
        class Stop:
            def __init__(self):self.n=0
            def is_set(self):return self.n>3
            def wait(self,_):self.n+=1;return self.is_set()
        written=[]
        class Out:
            def __enter__(self):return self
            def __exit__(self,*_):pass
            def write(self,v):written.append(v)
        class Worker:
            def __init__(self,kind,path,stop,pause):self.kind=kind;self.path=path;self.stop_event=stop;self.pause_event=pause;self.error=None
        fake=types.SimpleNamespace(AudioWorker=Worker,np=types.SimpleNamespace(zeros=lambda *a,**k:'SILENCE'),sf=types.SimpleNamespace(SoundFile=lambda *a,**k:Out()),sc=None)
        namespace={'old':fake,'threading':threading}
        node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Audio')
        exec(compile(ast.Module(body=[node],type_ignores=[]),'audio','exec'),namespace)
        w=namespace['Audio']('mic','test.wav',Stop(),threading.Event());w.muted.set();w.run()
        self.assertEqual(written,['SILENCE']*3);self.assertIsNone(w.error);self.assertEqual(w.level,0)
if __name__=='__main__':unittest.main(verbosity=2)
