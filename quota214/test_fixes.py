import ast, tempfile, time, types, unittest, sys, json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

def mod(name,s):
    m=types.ModuleType(name);exec(compile(s,name+'.py','exec'),m.__dict__);return m

def load(root):return {n:(Path(root)/n).read_text(encoding='utf-8-sig') for n in ('aurora.py','drive.py','upload_queue.py')}
class StorageTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name)/'test_ЕЦТ_Переводы.mp4';self.p.write_bytes(b'x'*524288);self.d=mod('drive',SRC['drive.py']);self.d.protected=lambda data,decrypt=False:data
    def obj(self):
        obj=self.d.Drive(self.t.name);obj.folder=lambda create=False:'folder';obj.list=lambda q:[];return obj
    def test_quota_correct_total_not_drive_only(self):
        d=self.obj();calls=[];d.json_call=lambda url:(calls.append(url) or {'storageQuota':{'limit':'15000000000','usage':'14000000000','usageInDrive':'1000000000','usageInDriveTrash':'300000000'}});q=d.storage_quota();self.assertEqual(q['free'],1000000000);self.assertEqual(q['trash'],300000000);self.assertIn('/about?fields=storageQuota',calls[0]);self.assertEqual(self.d.SCOPE,'https://www.googleapis.com/auth/drive.file')
    def test_quota_missing_limit_or_usage_not_zero(self):
        self.assertIsNone(self.d.quota_summary({'usage':'400'})['free']);self.assertIsNone(self.d.quota_summary({'limit':'400'})['free']);self.assertIsNone(self.d.quota_summary({'limit':'no','usage':'400'})['free']);self.assertEqual(self.d.quota_summary({'limit':'400','usage':'800'})['free'],0)
    def test_full_prevents_upload_keeps_local(self):
        d=self.obj();d.storage_quota=lambda:{'limit':10,'usage':5,'free':5,'trash':0};d.call=lambda *args:self.fail('Must not initiate when known insufficient');signaled=[]
        with self.assertRaises(self.d.StorageFullError):d.upload(self.p,'2026-12-15',lambda _:None,False,signaled.append)
        self.assertEqual(signaled[0]['free'],5);self.assertTrue(self.p.exists())
    def test_real_quota_refusal_is_specific(self):
        d=self.obj();d.storage_quota=lambda:{'limit':None,'usage':10,'free':None};d.call=lambda *a:(_ for _ in ()).throw(self.d.DriveHTTPError(403,'storageQuotaExceeded'))
        with self.assertRaisesRegex(self.d.StorageFullError,'места'):d.upload(self.p,'2026-12-15',lambda _:None,False)
        self.assertTrue(self.p.exists())
    def test_unknown_quota_does_not_block_upload(self):
        d=self.obj();d.storage_quota=lambda:(_ for _ in ()).throw(RuntimeError('unavailable'));d.call=lambda url,method,body,headers:(200,{'Location':'https://www.googleapis.com/upload/test'},b'') if method=='POST' else (201,{},b'{"id":"done"}');self.assertEqual(d.upload(self.p,'2026-12-15',lambda _:None,False)['id'],'done')
    def test_existing_record_skips_quota_preflight(self):
        d=self.obj();d.list=lambda q:[{'id':'already','mimeType':'video/mp4','parents':['folder'],'appProperties':{'app':self.d.TAG,'recordedDate':'2026-12-15'}}];d.storage_quota=lambda:self.fail('Existing upload must not fail quota check');self.assertTrue(d.upload(self.p,'2026-12-15',lambda _:None,False)['existing'])
    def test_resume_skips_quota_preflight(self):
        d=self.obj();d.storage_quota=lambda:None
        def fail(url,method,body,headers):
            if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
            raise self.d.TransientNetworkError('network reset')
        d.call=fail
        with patch.object(self.d.time,'sleep'),self.assertRaises(RuntimeError):d.upload(self.p,'2026-12-15',lambda _:None,False)
        d=self.obj();d.storage_quota=lambda:self.fail('Resume must not check quota first');d.call=lambda url,method,body,headers:(308,{'Range':'bytes=0-262143'},b'') if headers['Content-Range'].startswith('bytes */') else (201,{},b'{"id":"done"}');self.assertEqual(d.upload(self.p,'2026-12-15',lambda _:None,False)['id'],'done')
    def test_queue_error_is_persistent_and_manual_retry(self):
        qm=mod('queue',SRC['upload_queue.py']);q=qm.UploadQueue(Path(self.t.name)/'queue.json');item=q.add(self.p,'2026-12-15',True);q.fail(item,now=100,error='Недостаточно места',kind='quota');q=qm.UploadQueue(q.path);self.assertEqual(q.items[0]['error_kind'],'quota');self.assertIsNone(q.available(True,now=200));q.retry_now(True);self.assertIsNotNone(q.available(True,now=200));self.assertTrue(self.p.exists())
class Widget:
    def __init__(self):self.visible=False;self.text='';self.value=None
    def setText(self,t):self.text=t
    def setValue(self,v):self.value=v
    def setStyleSheet(self,s):self.style=s
    def setVisible(self,b):self.visible=b
    def hide(self):self.visible=False
    def show(self):self.visible=True
class UiTests(unittest.TestCase):
    def setup_gui(self):
        src=ast.parse(SRC['aurora.py']);c=next(x for x in src.body if isinstance(x,ast.ClassDef) and x.name=='Main');names={'format_bytes','render_quota','set_quota','refresh_upload_banner','notify_upload','maybe_notify_upload'};c=ast.ClassDef(name='MockMain',bases=[],keywords=[],decorator_list=[],body=[x for x in c.body if isinstance(x,ast.FunctionDef) and x.name in names],type_params=[])
        messages=[];env={'Slot':lambda *a:lambda f:f,'time':time,'QSystemTrayIcon':SimpleNamespace(MessageIcon=SimpleNamespace(Warning=1)),'THEMES':{'Aurora Cloud':{'label':'#fff'}}};exec(compile(ast.fix_missing_locations(ast.Module(body=[c],type_ignores=[])),'gui-test','exec'),env);m=env['MockMain']();m.quota_label=Widget();m.quota_bar=Widget();m.upload_banner=Widget();m.drive=SimpleNamespace(connected=lambda:True);m.quota_data=None;m.quota_full=False;m.quota_stale=False;m.quota_busy=False;m.quota_next=0;m.queue_problem=False;m.config={};m.pending_upload=SimpleNamespace(items=[],save=lambda:None);m.pending_notice=None;m.recorder=None;m.saving=False;m.notice_after=0;m.tray=SimpleNamespace(showMessage=lambda *a:messages.append(a));return m,messages
    def test_unknown_quota_not_zero(self):
        m,_=self.setup_gui();m.set_quota({'limit':None,'usage':15,'free':None});self.assertIn('лимит не указан',m.quota_label.text);self.assertFalse(m.quota_bar.visible);self.assertNotIn('Место закончилось',m.quota_label.text)
    def test_full_quota_visible(self):
        m,_=self.setup_gui();m.set_quota({'limit':15,'usage':15,'free':0});self.assertIn('Место закончилось',m.quota_label.text);self.assertEqual(m.quota_bar.value,100)
    def test_notification_one_per_reason_deferred_while_recording(self):
        m,msg=self.setup_gui();item={'automatic':True,'last_error':'No space'};m.pending_upload.items.append(item);m.recorder=object();m.notify_upload(item,'No space','quota');self.assertEqual(msg,[]);m.recorder=None;m.maybe_notify_upload();self.assertEqual(len(msg),1);m.notice_after=0;m.notify_upload(item,'No space','quota');self.assertEqual(len(msg),1);m.refresh_upload_banner();self.assertIn('Не загружено',m.upload_banner.text);self.assertTrue(m.upload_banner.visible)
    def test_manual_not_notified(self):
        m,msg=self.setup_gui();m.notify_upload({'automatic':False},'error','network');self.assertEqual(msg,[])
if __name__=='__main__':
    SRC=load(sys.argv[1]);suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (StorageTests,UiTests)]);r=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(not r.wasSuccessful())
