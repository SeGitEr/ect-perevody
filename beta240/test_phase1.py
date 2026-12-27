import ast,ctypes,datetime as dt,importlib.util,io,json,os,re,shutil,subprocess,sys,tempfile,threading,types,unittest
from pathlib import Path
from unittest.mock import patch
root=Path(sys.argv.pop(1));src=(root/'aurora.py').read_text(encoding='utf-8')
def module(n):
    spec=importlib.util.spec_from_file_location(n,root/(n+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
qmod=module('upload_queue');dmod=module('drive')
tree=ast.parse(src);names={'secure_publish','video_sources','capture_input','validate_mp4','writable_location','preflight','free_space'}
body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names];env=dict(globals());exec(compile(ast.Module(body=body,type_ignores=[]),'helpers','exec'),env)
class Phase1(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
    def test_queue_kept_pause_resume_and_missing(self):
        file=self.p/'2026-01-01_ЕЦТ_Переводы.mp4';file.write_bytes(b'video');q=qmod.UploadQueue(self.p/'queue.json');i=q.add(file,'2026-01-01',True);self.assertIs(q.available(True,'2026-12-01'),i);q.pause(i);q=qmod.UploadQueue(q.path);self.assertIsNone(q.available(True));q.pause(q.items[0],False);self.assertTrue(q.available(True));file.unlink();self.assertIsNone(q.available(True));self.assertEqual(q.items[0]['error_kind'],'missing');file.write_bytes(b'video');self.assertTrue(q.available(True));q.remove(q.items[0]);self.assertTrue(file.exists())
    def test_segment_order_and_partial_not_included(self):
        for name in ('screen-000001.avi','screen-000000.avi','screen.partial.avi','screen-evil.avi'):(self.p/name).write_bytes(b'x'*201)
        self.assertEqual([x.name for x in env['video_sources'](self.p)],['screen-000000.avi','screen-000001.avi']);args=env['capture_input'](self.p);self.assertEqual(args[:4],['-f','concat','-safe','1']);self.assertEqual((self.p/'segments.txt').read_text(),"file 'screen-000000.avi'\nfile 'screen-000001.avi'\n")
    def test_no_overwrite(self):
        a=self.p/'a';b=self.p/'b';a.write_bytes(b'a');b.write_bytes(b'b');self.assertRaises(OSError,env['secure_publish'],a,b);self.assertEqual(a.read_bytes(),b'a');self.assertEqual(b.read_bytes(),b'b');b.unlink();env['secure_publish'](a,b);self.assertEqual(b.read_bytes(),b'a')
    def test_preflight_invalid_folder_and_missing_encoder(self):
        exe=self.p/'ffmpeg.exe';exe.write_bytes(b'x');self.assertIsNone(env['preflight']({'folder':self.p/'output'},self.p,exe));self.assertTrue(env['preflight']({'folder':exe},self.p,exe));self.assertTrue(env['preflight']({'folder':self.p},self.p,self.p/'missing'))
    def test_cancel_before_network(self):
        d=dmod.Drive(self.p);cancel=threading.Event();cancel.set();d.folder=lambda *a:self.fail('Unexpected call');self.assertRaises(dmod.UploadPaused,d.upload,self.p/'absent','2026-01-01',lambda _:None,cancel=cancel)
    def test_pause_between_chunks_keeps_session(self):
        file=self.p/'2026-01-01_ЕЦТ_Переводы.mp4';file.write_bytes(b'x'*(2*1024*1024));d=dmod.Drive(self.p);d.folder=lambda *a:'folder';d.list=lambda *a:[];d.storage_quota=lambda:None;dmod.protected=lambda data,decrypt=False:data;cancel=threading.Event();calls=[]
        def call(url,method,body,headers):
            calls.append(method)
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
            cancel.set();return 308,{'Range':'bytes=0-1048575'},b''
        d.call=call
        with self.assertRaises(dmod.UploadPaused):d.upload(file,'2026-01-01',lambda _:None,False,cancel=cancel)
        self.assertEqual(calls,['POST','PUT']);self.assertTrue(list(self.p.glob('drive-upload-*.dat')));self.assertTrue(file.exists())
if __name__=='__main__':unittest.main()
