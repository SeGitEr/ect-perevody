import ast, json, tempfile, time, threading, types, unittest, sys
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

def mod(name,s):
    m=types.ModuleType(name);exec(compile(s,name+'.py','exec'),m.__dict__);return m

def load(root):
    p=Path(root);return {x:(p/x).read_text(encoding='utf-8-sig') for x in ('aurora.py','drive.py','upload_queue.py')}

class CloudTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name)/'test_ЕЦТ_Переводы.mp4';self.p.write_bytes(b'x'*524288)
        self.d=mod('drive',SRC['drive.py']);self.d.protected=lambda data,decrypt=False:data # test double, not used in release
        self.date='2026-12-15';self.progress=[]
    def obj(self):
        obj=self.d.Drive(self.t.name);obj.folder=lambda create=False:'folder';obj.list=lambda q:[];return obj
    def upload(self,obj):return obj.upload(self.p,self.date,self.progress.append,False)
    def test_partial_chunk_resume(self):
        obj=self.obj();calls=[]
        def call(url,method,body,headers):
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
            cr=headers['Content-Range'];calls.append(cr)
            if len(calls)==1:raise self.d.TransientNetworkError('network reset')
            if cr.startswith('bytes */'):return 308,{'Range':'bytes=0-262143'},b''
            self.assertEqual(cr,'bytes 262144-524287/524288');return 200,{},b'{"id":"done"}'
        obj.call=call
        with patch.object(self.d.time,'sleep'):self.assertEqual(self.upload(obj)['id'],'done')
        self.assertEqual(calls,['bytes 0-524287/524288','bytes */524288','bytes 262144-524287/524288']);self.assertEqual(self.p.stat().st_size,524288)
    def test_offline_restart_resumes_persisted_session(self):
        obj=self.obj();calls=[]
        def first(url,method,body,headers):
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
            raise self.d.TransientNetworkError('network reset')
        obj.call=first
        with patch.object(self.d.time,'sleep'),self.assertRaisesRegex(RuntimeError,'Передача видео'):self.upload(obj)
        self.assertEqual(len(list(Path(self.t.name).glob('drive-upload-*.dat'))),1)
        obj=self.obj()
        def second(url,method,body,headers):
            self.assertEqual(method,'PUT');calls.append(headers['Content-Range'])
            if len(calls)==1:return 308,{'Range':'bytes=0-262143'},b''
            return 201,{},b'{"id":"done"}'
        obj.call=second;self.assertEqual(self.upload(obj)['id'],'done');self.assertEqual(calls[0],'bytes */524288');self.assertEqual(calls[1],'bytes 262144-524287/524288');self.assertFalse(list(Path(self.t.name).glob('drive-upload-*.dat')))
    def test_expired_session_checks_for_existing_then_restarts(self):
        obj=self.obj();obj.call=lambda url,method,body,headers:(200,{'Location':'https://www.googleapis.com/upload/test'},b'') if method=='POST' else (_ for _ in ()).throw(self.d.TransientNetworkError('reset'))
        with patch.object(self.d.time,'sleep'),self.assertRaises(RuntimeError):self.upload(obj)
        obj=self.obj();calls=[]
        def second(url,method,body,headers):
            calls.append(method)
            if len(calls)==1:raise self.d.DriveHTTPError(404)
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/new'},b''
            return 201,{},b'{"id":"done"}'
        obj.call=second;self.assertEqual(self.upload(obj)['id'],'done');self.assertEqual(calls,['PUT','POST','PUT'])
    def test_duplicate_check(self):
        obj=self.obj();obj.list=lambda q:[{'id':'already','mimeType':'video/mp4','parents':['folder'],'appProperties':{'app':self.d.TAG,'recordedDate':self.date}}];obj.call=lambda *args:self.fail('duplicate upload')
        self.assertTrue(self.upload(obj)['existing'])
    def test_cleanup_cancel_and_eligibility(self):
        obj=self.obj();cutoff=self.d.retention_cutoff();recorded=(self.d.today()-self.d.dt.timedelta(days=5)).isoformat();data={'id':'f','name':'x','mimeType':'video/mp4','parents':['folder'],'appProperties':{'app':self.d.TAG,'recordedDate':recorded}}
        self.assertTrue(self.d.expired(data,'folder',cutoff));self.assertFalse(self.d.expired(dict(data,appProperties={'app':'other','recordedDate':recorded}),'folder',cutoff))
        ev=threading.Event();ev.set();obj.json_call=lambda *args:self.fail('Cancelled cleanup must not modify files');self.assertEqual(obj.trash('folder',cutoff,[data],cancel=ev),(0,[]))
        ev.clear();obj.json_call=lambda *args:(ev.set() or data) if len(args)==1 else self.fail('Cancellation after revalidation must not trash');self.assertEqual(obj.trash('folder',cutoff,[data],cancel=ev),(0,[]))
    def test_retry_queue_retains_local_record(self):
        q=mod('queue',SRC['upload_queue.py']).UploadQueue(Path(self.t.name)/'queue.json');q.add(self.p,self.date,True);item=q.items[0];q.fail(item,now=100);self.assertIsNone(q.available(True,now=101));q.retry_now(True);self.assertEqual(q.available(True,now=101)['path'],str(self.p.resolve()));self.assertTrue(self.p.exists())

class Widget:
    def __init__(self,checked=False):self.enabled=False;self.checked=checked
    def setEnabled(self,b):self.enabled=b
    def isChecked(self):return self.checked
    def setChecked(self,b):self.checked=b
    def blockSignals(self,b):pass
    def setText(self,t):self.text=t
    def currentData(self):return None
class UITests(unittest.TestCase):
    def setup_gui(self):
        src=ast.parse(SRC['aurora.py']);c=next(x for x in src.body if isinstance(x,ast.ClassDef) and x.name=='Main');names={'refresh_cloud','toggle_clean','cloud_tick','clean_result'}
        c=ast.ClassDef(name='MockMain',bases=[],keywords=[],decorator_list=[],body=[x for x in c.body if isinstance(x,ast.FunctionDef) and x.name in names],type_params=[])
        env={'QMessageBox':SimpleNamespace(question=lambda *a:1,Yes=1),'threading':threading,'time':time,'retention_cutoff':lambda:'2026-12-13','Path':Path};exec(compile(ast.fix_missing_locations(ast.Module(body=[c],type_ignores=[])),'gui-test','exec'),env);m=env['MockMain']();
        for n in ('connect_btn','disconnect_btn','upload_btn','clean_btn','auto_clean','auto_upload','auto_share','refresh_btn','cloud_records','share_btn','copy_btn','retry_btn','clean_hint'):setattr(m,n,Widget())
        m.drive=SimpleNamespace(connected=lambda:True,candidates=lambda _:('folder',[]));m.busy=True;m.config={};m.pending_upload=SimpleNamespace(items=[],available=lambda *a:None);m.cleanup_cancel=None;m.cleanup_next=0;m.last_auto=None;m.oauth_dialog=None;m.recorder=None;m.saving=False;m.setting=lambda k,v:m.config.update({k:v});m.cloud_status_update=lambda x:None;m.work=lambda fn,cb: (setattr(m,'task',(fn,cb)) or True)
        return m
    def test_toggle_checkbox_while_busy(self):
        m=self.setup_gui();m.refresh_cloud();self.assertTrue(m.auto_clean.enabled);self.assertFalse(m.clean_btn.enabled);m.auto_clean.checked=True;m.toggle_clean(True);self.assertTrue(m.config['drive_auto_clean']);self.assertIn('после завершения',m.clean_hint.text);self.assertFalse(hasattr(m,'task'));m.busy=False;m.cloud_tick();self.assertTrue(hasattr(m,'task'));self.assertIsNone(m.last_auto);m.task[1]((0,[]));self.assertEqual(m.last_auto,'2026-12-13')
    def test_partial_cleanup_retries_and_can_disable(self):
        m=self.setup_gui();m.busy=False;m.auto_clean.checked=True;m.config['drive_auto_clean']=True;m.cloud_tick();m.task[1]((0,['connection']));self.assertIsNone(m.last_auto);self.assertGreater(m.cleanup_next,time.monotonic());cancel=m.cleanup_cancel;m.auto_clean.checked=False;m.toggle_clean(False);self.assertTrue(cancel.is_set());self.assertFalse(m.config['drive_auto_clean'])

if __name__=='__main__':
    SRC=load(sys.argv[1]);suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (CloudTests,UITests)]);r=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not r.wasSuccessful())
