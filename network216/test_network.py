import sys,types,unittest,ssl,urllib.error,os,tempfile
from pathlib import Path
from unittest.mock import patch,Mock

source=(Path(sys.argv[1])/'drive.py').read_text(encoding='utf-8-sig')

class Net(unittest.TestCase):
    def setUp(self):
        self.d=types.ModuleType('drive_test');exec(compile(source,'drive.py','exec'),self.d.__dict__)
    def test_read_only_fallback_sticks(self):
        d=self.d
        with patch.object(d.os,'name','nt'),patch.object(d,'_urllib_raw',side_effect=d.TransportFailure('SSL EOF')) as primary,patch.object(d,'_winhttp_raw',return_value=(200,{},b'{}')) as native:
            self.assertEqual(d.request(d.API+'/about')[0],200);self.assertTrue(d._native_selected)
            self.assertEqual(d.request(d.API+'/about')[0],200);primary.assert_called_once();self.assertEqual(native.call_count,2)
    def test_no_blind_replay_mutations(self):
        for method in ('POST','PUT','PATCH','DELETE'):
            d=self.d;d._native_selected=False
            with patch.object(d.os,'name','nt'),patch.object(d,'_urllib_raw',side_effect=d.TransportFailure('SSL EOF')),patch.object(d,'_winhttp_raw') as n:
                with self.assertRaises(d.TransportFailure):d.request(d.API+'/files',method,b'abc')
                n.assert_not_called();self.assertTrue(d._native_selected)
                n.return_value=(308,{'Range':'bytes=0-262143'},b'')
                self.assertEqual(d.request(d.UPLOAD,'PUT',b'',{'Content-Range':'bytes */786432'})[0],308)
    def test_certificate_error_does_not_fallback(self):
        d=self.d
        with patch.object(d.os,'name','nt'),patch.object(d,'_urllib_raw',side_effect=d.NetworkSecurityError('certificate')),patch.object(d,'_winhttp_raw') as n:
            with self.assertRaises(d.NetworkSecurityError):d.request(d.API+'/about')
            n.assert_not_called();self.assertFalse(d._native_selected)
    def test_api_errors_not_treated_as_network(self):
        d=self.d
        with patch.object(d.os,'name','nt'),patch.object(d,'_urllib_raw',return_value=(403,{},b'{"error":{"errors":[{"reason":"storageQuotaExceeded"}]}}')),patch.object(d,'_winhttp_raw') as n:
            with self.assertRaises(d.DriveHTTPError) as e:d.request(d.API+'/files')
            self.assertEqual(e.exception.reason,'storageQuotaExceeded');n.assert_not_called();self.assertFalse(d._native_selected)
    def test_redirects_never_followed_and_reject_unsafe_host(self):
        d=self.d
        with patch.object(d,'_urllib_raw',return_value=(302,{'Location':'https://elsewhere.test'},b'')) as p,patch.object(d,'_winhttp_raw') as n:
            with self.assertRaises(d.DriveHTTPError):d.request(d.API+'/about')
            p.assert_called_once();n.assert_not_called()
            for url in ['http://www.googleapis.com/drive/v3','https://evil.test','https://www.googleapis.com.evil.test','https://x@www.googleapis.com','https://www.googleapis.com:444/drive','https://www.googleapis.com/#fragment']:
                with self.assertRaises(d.NetworkSecurityError):d.request(url)
            p.assert_called_once()
        self.assertIsNone(d._NoRedirect().redirect_request(None,None,302,'',{},'https://evil.test'))
    def test_ssl_eof_classified_not_cert(self):
        d=self.d;op=Mock();op.open.side_effect=urllib.error.URLError(ssl.SSLEOFError(8,'EOF'))
        with patch.object(d.ur,'build_opener',return_value=op):
            with self.assertRaisesRegex(d.TransportFailure,'SSL/TLS.*8'):d._urllib_raw(d.API+'/about','GET',None,{})
    def test_native_completed_308_range_handled(self):
        d=self.d;d._native_selected=True
        with patch.object(d,'_winhttp_raw',return_value=(308,{'Range':'bytes=0-262143'},b'')),patch.object(d,'_urllib_raw') as p:
            self.assertEqual(d.request(d.UPLOAD,'PUT',b'',{'Content-Range':'bytes */1048576'}),(308,{'Range':'bytes=0-262143'},b''));p.assert_not_called()
    def test_upload_resume_switches_after_ambiguous_put(self):
        d=self.d;d.protected=lambda data,decrypt=False:data
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'test.mp4';p.write_bytes(b'x'*524288)
            obj=d.Drive(td);obj.access=lambda:'fake-test-token';obj.folder=lambda create=False:'folder';obj.list=lambda query:[];obj.storage_quota=lambda:None
            primary=[];native=[]
            def old(url,method,data,headers):
                primary.append(method)
                if method=='POST':return 200,{'Location':'https://www.googleapis.com/upload/test'},b''
                raise d.TransportFailure('SSL EOF')
            def new(url,method,data,headers):
                native.append(headers['Content-Range'])
                if len(native)==1:return 308,{'Range':'bytes=0-262143'},b''
                self.assertEqual(len(data),262144)
                return 201,{},b'{"id":"done"}'
            with patch.object(d,'os',types.SimpleNamespace(name='nt',replace=os.replace)),patch.object(d,'_urllib_raw',side_effect=old),patch.object(d,'_winhttp_raw',side_effect=new),patch.object(d.time,'sleep'):
                self.assertEqual(obj.upload(p,'2026-12-15',lambda s:None,False)['id'],'done')
            self.assertEqual(primary,['POST','PUT'])
            self.assertEqual(native,['bytes */524288','bytes 262144-524287/524288'])
            self.assertEqual(p.stat().st_size,524288)
    def test_native_connection_is_tls_only(self):
        d=self.d
        for u in ['http://www.googleapis.com','https://unknown.test']:
            with self.assertRaises(d.NetworkSecurityError):d._winhttp_raw(u,'GET',None,{})
    def test_transient_http_no_transport_switch(self):
        d=self.d
        with patch.object(d.os,'name','nt'),patch.object(d,'_urllib_raw',return_value=(503,{},b'')),patch.object(d,'_winhttp_raw') as n:
            with self.assertRaises(d.TransientNetworkError):d.request(d.API+'/about')
            n.assert_not_called();self.assertFalse(d._native_selected)
if __name__=='__main__':
    unittest.main(argv=[sys.argv[0]],verbosity=2)
