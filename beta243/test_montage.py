import ast,sys,unittest,threading,os,math,re,subprocess,tempfile,datetime as dt,shutil,time,json,zipfile,hashlib
from pathlib import Path
src=(Path(sys.argv.pop(1))/"aurora.py").read_text(encoding="utf-8")
tree=ast.parse(src)
names={"video_duration","secure_publish","validate_mp4","edit_ranges","edit_mask","edit_filters","edit_preview","edit_export","media_process","edit_project_read","edit_project_write","edit_project_path","speech_password","speech_password_ok","speech_docx","speech_publish","speech_extract_engine"}
exec(compile(ast.Module(body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names],type_ignores=[]),"helpers","exec"),globals())
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.p=Path(self.temp.name)
    def test_password(self):
        record=speech_password("пароль123");self.assertTrue(speech_password_ok("пароль123",record));self.assertFalse(speech_password_ok("неверный123",record));self.assertNotEqual(record,speech_password("пароль123"));self.assertNotIn("пароль123",json.dumps(record,ensure_ascii=False))
        self.assertFalse(speech_password_ok("пароль123",{}))
    def test_ranges(self):
        self.assertEqual(edit_ranges([(3,4),(0,1)],5),[(3,4),(0,1)])
        for xs in ([],[(1,1)],[(0,6)],[(0,float("nan"))],[(-1,1)]):
            with self.assertRaises(ValueError):edit_ranges(xs,5)
        for mask in ([0,0,2,1],[-1,0,1,1],[0,0,.001,.1]):
            with self.assertRaises(ValueError):edit_mask(mask)
    def test_project(self):
        p=self.p/"video.mp4";p.write_bytes(b"fixture");edit_project_write(p,[(0,1)],1.,None);self.assertEqual(edit_project_read(p,3),([(0,1)],1.,None))
        p.write_bytes(b"changed")
        with self.assertRaises(ValueError):edit_project_read(p,3)
    def test_output_formats(self):
        srt="1\n00:00:00,000 --> 00:00:01,000\nПривет <мир> & всем\n\n"
        dest=speech_publish(self.p/"video.mp4",srt,"Привет <мир> & всем",self.p/"texts",threading.Event())
        self.assertIn("Привет", (dest/"Текст.txt").read_text(encoding="utf-8-sig"))
        with zipfile.ZipFile(dest/"Расшифровка.docx") as z:
            self.assertIsNone(z.testzip());self.assertIn("Привет &lt;мир&gt; &amp; всем",z.read("word/document.xml").decode())
        cancel=threading.Event();cancel.set()
        with self.assertRaises(InterruptedError):speech_publish(self.p/"video.mp4",srt,"текст",self.p/"texts",cancel)
        self.assertEqual(len(list((self.p/"texts").iterdir())),1)
    def test_zip_extraction(self):
        archive=self.p/"engine.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr("build/bin/whisper-cli.exe",b"fixture");z.writestr("build/bin/ggml.dll",b"fixture");z.writestr("build/bin/../../bad.exe",b"bad")
        speech_extract_engine(archive,self.p/"engine");self.assertEqual(sorted(x.name for x in (self.p/"engine").iterdir()),["ggml.dll","whisper-cli.exe"])
        self.assertFalse((self.p/"bad.exe").exists())
    def test_media(self):
        ffmpeg=shutil.which("ffmpeg")
        if not ffmpeg:self.skipTest("Bundled Windows encoder checked in runtime probe.")
        for audio in (False,True):
            source=self.p/("audio.mp4" if audio else "silent.mp4")
            cmd=[ffmpeg,"-v","error","-f","lavfi","-i","testsrc2=s=160x90:r=15:d=4"]
            if audio:cmd+=["-f","lavfi","-i","sine=frequency=250:duration=4","-c:a","aac","-shortest"]
            subprocess.run(cmd+["-c:v","libx264",str(source)],check=True)
            data=source.read_bytes();self.assertTrue(edit_preview(source,1,ffmpeg).startswith(b"\x89PNG"))
            out=edit_export(source,[(.3,1.3),(2,3.2)],.5,[.1,.1,.3,.3],ffmpeg,threading.Event())
            self.assertEqual(data,source.read_bytes());self.assertAlmostEqual(video_duration(out,ffmpeg),2.2,delta=.35)
            cancel=threading.Event();cancel.set()
            with self.assertRaises(InterruptedError):edit_export(source,[(0,1)],1.,None,ffmpeg,cancel)
            self.assertFalse(list(self.p.glob(".ect-montage-*")))
if __name__=="__main__":unittest.main(verbosity=2)
