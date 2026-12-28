"""Media helpers: verify a real clip with no source mutation and correct library filtering."""
import ast,sys,unittest,threading,os,math,re,subprocess,tempfile,datetime as dt,shutil
from pathlib import Path
src=(Path(sys.argv.pop(1))/"aurora.py").read_text(encoding="utf-8")
tree=ast.parse(src)
names={"local_recordings","video_duration","trim_copy","secure_publish","validate_mp4"}
exec(compile(ast.Module(body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names],type_ignores=[]),"helpers","exec"),globals())
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.p=Path(self.temp.name)
    def test_library_filter(self):
        for name in ("2026-01-01_ЕЦТ_Переводы.mp4","2026-01-02_ЕЦТ_Переводы.mp4","2026-01-03.partial.mp4","unrelated.mp4"):(self.p/name).touch()
        self.assertEqual([x.name for x in local_recordings(self.p)],["2026-01-02_ЕЦТ_Переводы.mp4","2026-01-01_ЕЦТ_Переводы.mp4"])
    def test_invalid_trim_range(self):
        for a,b in [(0,0),(-1,5),(5,4),(1,float("nan"))]:
            with self.assertRaises(ValueError):trim_copy(self.p/"file.mp4",a,b,"ffmpeg",threading.Event())
    def test_real_encoding(self):
        ffmpeg=shutil.which("ffmpeg")
        if not ffmpeg:self.skipTest("Bundled Windows encoder checked in runtime probe.")
        p=self.p/"2026-01-01_ЕЦТ_Переводы.mp4"
        subprocess.run([ffmpeg,"-v","error","-f","lavfi","-i","color=c=red:s=160x90:r=10:d=3","-f","lavfi","-i","sine=frequency=250:duration=3","-c:v","libx264","-c:a","aac","-shortest",str(p)],check=True)
        original=p.read_bytes()
        out=trim_copy(p,.5,1.8,ffmpeg,threading.Event())
        self.assertTrue(out.exists());self.assertEqual(original,p.read_bytes())
        self.assertAlmostEqual(video_duration(out,ffmpeg),1.3,delta=.2)
        r=subprocess.run([ffmpeg,"-hide_banner","-i",str(out)],capture_output=True);self.assertIn(b"Audio:",r.stderr)
        self.assertEqual(len(local_recordings(self.p)),2)
        c=threading.Event();c.set()
        with self.assertRaises(InterruptedError):trim_copy(p,0,1,ffmpeg,c)
        self.assertEqual(len(local_recordings(self.p)),2);self.assertFalse(list(self.p.glob("*.partial.mp4")))
if __name__=="__main__":unittest.main(verbosity=2)
