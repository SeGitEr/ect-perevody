import json, tempfile, types, unittest, sys
from pathlib import Path
from unittest.mock import patch
import compat_211 as c

class ResumableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(sys.argv[1]) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else Path('recovered/package')
        text=c.patch_drive((root/'modernization_source/drive.py').read_text(encoding='utf-8-sig'))
        cls.mod=types.ModuleType('drive_test');exec(compile(text,'drive.py','exec'),cls.mod.__dict__)
    def test_interrupted_chunk_queries_server_and_resumes(self):
        d=self.mod.Drive('.'); d.folder=lambda create=False:'folder';d.list=lambda query:[]; calls=[]
        def call(url,method,body,headers):
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
            cr=headers['Content-Range'];calls.append(cr)
            if len(calls)==1:raise self.mod.TransientNetworkError('network reset')
            if cr.startswith('bytes */'):return 308,{'Range':'bytes=0-262143'},b''
            assert cr.startswith('bytes 262144-'),cr
            return 200,{},json.dumps({'id':'done'}).encode()
        d.call=call
        with tempfile.TemporaryDirectory() as t,patch.object(self.mod.time,'sleep'):
            p=Path(t)/'test.mp4';p.write_bytes(b'a'*524288);r=d.upload(p,'2026-12-15',lambda _:None,False)
            self.assertEqual(p.stat().st_size,524288)
        self.assertEqual(r['id'],'done');self.assertEqual(calls,['bytes 0-524287/524288','bytes */524288','bytes 262144-524287/524288'])
    def test_lost_final_confirmation_does_not_send_duplicate(self):
        d=self.mod.Drive('.');d.folder=lambda create=False:'folder';d.list=lambda q:[];calls=[]
        def call(url,method,body,headers):
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
            calls.append(headers['Content-Range'])
            if len(calls)==1:raise self.mod.TransientNetworkError('reset')
            self.assertEqual(calls[-1],'bytes */5');return 201,{},b'{"id":"already-uploaded"}'
        d.call=call
        with tempfile.TemporaryDirectory() as t,patch.object(self.mod.time,'sleep'):
            p=Path(t)/'test.mp4';p.write_bytes(b'12345');r=d.upload(p,'2026-12-15',lambda _:None,False)
        self.assertEqual(r['id'],'already-uploaded');self.assertEqual(len(calls),2)
    def test_existing_record_skips_upload(self):
        d=self.mod.Drive('.');d.folder=lambda create=False:'folder';date='2026-12-15';d.list=lambda q:[{'id':'already','mimeType':'video/mp4','parents':['folder'],'appProperties':{'app':'ect-perevody','recordedDate':date}}]
        d.call=lambda *args: self.fail('Duplicate upload initiated')
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'test.mp4';p.write_bytes(b'12345');r=d.upload(p,date,lambda _:None,False)
        self.assertTrue(r['existing']);self.assertEqual(r['id'],'already')

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ResumableTests);r=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not r.wasSuccessful())
