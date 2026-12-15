"""Exercise the reported failure: actual 2.2.1 install, then 2.2.2 launched with CWD in it."""
import ctypes, hashlib, subprocess, sys, tempfile, time
from ctypes import wintypes
from pathlib import Path
old,new=map(lambda x:Path(x).resolve(),sys.argv[1:3])
log=Path(tempfile.gettempdir())/'ECT-Perevody-Aurora-Beta-setup.log'
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
open_dir=kernel.CreateFileW;open_dir.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE];open_dir.restype=wintypes.HANDLE
close=kernel.CloseHandle;close.argtypes=[wintypes.HANDLE];close.restype=wintypes.BOOL
INVALID=ctypes.c_void_p(-1).value

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock_dir(target):
    # Request actual directory-list access, not metadata-only access (which can ignore share restrictions).
    h=open_dir(str(target),0x80000000,3,None,3,0x02000000,None) # no FILE_SHARE_DELETE
    if h==INVALID:raise ctypes.WinError(ctypes.get_last_error())
    # Hold a real child-process current directory too, matching the reported lock.
    helper=subprocess.Popen([sys.executable,'-c','import time; print("ready",flush=True); time.sleep(600)'],cwd=str(target),stdout=subprocess.PIPE,text=True)
    assert helper.stdout.readline().strip()=='ready'
    return h,helper
def unlock(lock):
    h,helper=lock;helper.terminate();helper.wait(timeout=10);helper.stdout.close();close(h)

def content():return log.read_text(encoding='utf-8-sig',errors='replace') if log.exists() else ''
with tempfile.TemporaryDirectory(prefix='ECT-upgrade-CI-') as td:
    td=Path(td);target=td/'Существующая установка';report=td/'old.txt';result=subprocess.run([str(old),'--ci-install',str(target),str(report)],cwd=str(td),timeout=420);assert result.returncode==0 and report.read_text(encoding='utf-8-sig').startswith('OK'),report.read_text(encoding='utf-8-sig')
    exe=target/'ECT_Perevody_Beta.exe';h1=digest(exe);oauth=target/'_internal'/'google_oauth_client.json';oauth_hash=digest(oauth)
    before=len(content());report=td/'upgrade.txt';h=lock_dir(target)
    try:
        proc=subprocess.Popen([str(new),'--ci-upgrade',str(target),str(report)],cwd=str(target))
        deadline=time.monotonic()+300
        try:
            while time.monotonic()<deadline and proc.poll() is None:
                if 'Backup existing installation retry ' in content()[before:]:break
                time.sleep(.15)
            log_excerpt=content()[before:];assert 'Backup existing installation retry ' in log_excerpt,log_excerpt
        finally:unlock(h);h=None
        rc=proc.wait(timeout=180);assert rc==0 and report.read_text(encoding='utf-8-sig').startswith('OK'),report.read_text(encoding='utf-8-sig')
    finally:
        if h is not None:unlock(h)
    assert digest(exe)!=h1 and digest(oauth)==oauth_hash
    assert not list(td.glob('.ECT-backup-*')) and not list(td.glob('.ECT-stage-*'))
    print('UPGRADE_FROM_221_INHERITED_CWD_AND_RELEASED_LOCK_OK',flush=True)
    # Hold a directory lock throughout retry; no partial replacement or lost app.
    before=len(content());report=td/'blocked.txt';h=lock_dir(target);saved=digest(exe)
    try:
        rc=subprocess.run([str(new),'--ci-upgrade',str(target),str(report)],cwd=str(target),timeout=420).returncode
        assert rc!=0 and 'Backup existing installation retry ' in content()[before:],content()[before:]
        assert exe.exists() and digest(exe)==saved and digest(oauth)==oauth_hash
        assert not list(td.glob('.ECT-backup-*')) and not list(td.glob('.ECT-stage-*'))
    finally:unlock(h)
    print('PERSISTENT_LOCK_PRESERVES_EXISTING_APP_OK',flush=True)
    # Run same upgrade without any lock after the controlled failure.
    report=td/'retry.txt';rc=subprocess.run([str(new),'--ci-upgrade',str(target),str(report)],cwd=str(target),timeout=420).returncode
    assert rc==0 and report.read_text(encoding='utf-8-sig').startswith('OK') and digest(exe)==saved
    print('RETRY_AFTER_LOCK_RELEASE_OK',flush=True)
