"""Regression tests without contacting real accounts or using any TLS bypass."""
import importlib.util,io,json,hashlib,struct,threading,tempfile,unittest,sys,types
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("updater",Path(sys.argv.pop(1))/"updater.py")
u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
# Valid synthetic package, never executed.
body=b"x"*1024*1024
stub=b"MZ"+b"\0"*1022
payload=stub+body+struct.pack("<8sQQ32s",b"ECTSET01",len(stub),len(body),hashlib.sha256(body).digest())
manifest={"version":"2.3.10","size":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),"url":"https://github.com/SeGitEr/ect-perevody/releases/download/v2.3.10/ECT_Perevody_2.3.10_Setup.exe"}
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"temp";self.root.mkdir()
        self.cancel=threading.Event()
        p=patch.object(u.tempfile,"mkdtemp",return_value=str(self.root));p.start();self.addCleanup(p.stop)
    def test_manifest_partial_retry(self):
        def openssl(url,download,sink,cancel):
            sink(b"{junk");raise u._TransferFailure("cert")
        def windows(url,download,sink,cancel):
            self.assertFalse(download);sink(json.dumps(manifest).encode())
        with patch.object(u,"_urllib_transfer",openssl),patch.object(u,"_winhttp_transfer",windows),patch.object(u,"os",types.SimpleNamespace(name="nt")):
            self.assertEqual(u.check()["sha256"],manifest["sha256"])
    def test_download_partial_retry_hash(self):
        progress=[]
        def openssl(url,download,sink,cancel):
            sink(b"partial");raise u._TransferFailure("cert")
        def windows(url,download,sink,cancel):
            self.assertTrue(download);sink(payload[:500000]);sink(payload[500000:])
        # Don't change os.name globally (pathlib depends on it).
        with patch.object(u,"_urllib_transfer",openssl),patch.object(u,"_winhttp_transfer",windows),patch.object(u,"os",types.SimpleNamespace(name="nt",replace=__import__("os").replace)):
            p=u.download(manifest,progress.append,self.cancel)
        self.assertEqual(p.read_bytes(),payload);self.assertIn(0,progress);self.assertEqual(progress[-1],100)
        self.assertFalse((self.root/"setup.part").exists())
    def test_both_tls_fail_cleanly(self):
        with patch.object(u,"_urllib_transfer",side_effect=u._TransferFailure("cert")),patch.object(u,"_winhttp_transfer",side_effect=u._TransferFailure("cert")),patch.object(u,"os",types.SimpleNamespace(name="nt")):
            with self.assertRaises(u.UpdateNetworkError):u.download(manifest,lambda p:None,self.cancel)
        self.assertFalse(self.root.exists())
    def test_integrity_failure_no_fallback(self):
        bad=dict(manifest,sha256="1"*64)
        def fake(url,download,sink,cancel):sink(payload)
        with patch.object(u,"_urllib_transfer",fake),patch.object(u,"_winhttp_transfer") as win:
            with self.assertRaisesRegex(ValueError,"Контрольная сумма"):u.download(bad,lambda p:None,self.cancel)
            win.assert_not_called()
        self.assertFalse(self.root.exists())
    def test_cancellation_no_fallback(self):
        def fake(url,download,sink,cancel):
            sink(payload[:100]);cancel.set();raise u._TransferFailure("network")
        with patch.object(u,"_urllib_transfer",fake),patch.object(u,"_winhttp_transfer") as win:
            with self.assertRaises(InterruptedError):u.download(manifest,lambda p:None,self.cancel)
            win.assert_not_called()
        self.assertFalse(self.root.exists())
    def test_untrusted_redirect_and_http_error_no_fallback(self):
        for e in (ValueError("Неофициальный адрес"),u.UpdateNetworkError("HTTP 403")):
            with patch.object(u,"_urllib_transfer",side_effect=e),patch.object(u,"_winhttp_transfer") as win:
                with self.assertRaises(type(e)):u.check()
                win.assert_not_called()
        for url in ("http://github.com/SeGitEr/ect-perevody/releases/download/v.exe","https://github.com.evil.invalid/v.exe","https://evil.invalid/test.exe","https://someone@github.com/SeGitEr/ect-perevody/releases/download/v.exe"):
            self.assertFalse(u.source_allowed(url,True))
        with self.assertRaises(ValueError):u.parse_manifest(dict(manifest,url=manifest["url"].replace("/v2.3.10/","/v2.3.10-beta/").replace("_Setup.exe","_Beta_Setup.exe")))
    def test_openssl_default_validation(self):
        import ssl
        handlers=u.opener().handlers
        handler=next(h for h in handlers if isinstance(h,u.request.HTTPSHandler))
        self.assertTrue(handler._context.check_hostname);self.assertEqual(handler._context.verify_mode,ssl.CERT_REQUIRED)
        self.assertGreaterEqual(handler._context.minimum_version,ssl.TLSVersion.TLSv1_2)
if __name__=="__main__":unittest.main()

