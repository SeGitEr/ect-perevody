"""Verify actual production upgrade, preserved OAuth/data, voluntary support and notice."""
import ctypes, hashlib, subprocess, sys, tempfile, time, json, os, shutil, winreg, zipfile, struct, io, types
from ctypes import wintypes
from pathlib import Path
inputs,out=map(lambda x:Path(x).resolve(),sys.argv[1:3]);old=inputs/'ECT_Perevody_2.3.8_Company_Setup.exe';public=out/'ECT_Perevody_2.3.9_Setup.exe';company=out/'ECT_Perevody_2.3.9_Company_Setup.exe'
KEY=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\ECT-Perevody-Aurora';log=Path(tempfile.gettempdir())/'ECT-Perevody-Aurora-setup.log';root=Path(os.environ['LOCALAPPDATA'])/'ECT_Perevody'
kernel=ctypes.WinDLL('kernel32',use_last_error=True);open_dir=kernel.CreateFileW;open_dir.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE];open_dir.restype=wintypes.HANDLE;close=kernel.CloseHandle;close.argtypes=[wintypes.HANDLE];close.restype=wintypes.BOOL
INVALID=ctypes.c_void_p(-1).value

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock_dir(target):
    h=open_dir(str(target),0x80000000,3,None,3,0x02000000,None)
    if h==INVALID:raise ctypes.WinError(ctypes.get_last_error())
    helper=subprocess.Popen([sys.executable,'-c','import time; print("ready",flush=True); time.sleep(600)'],cwd=str(target),stdout=subprocess.PIPE,text=True);assert helper.stdout.readline().strip()=='ready';return h,helper

def unlock(lock):
    h,helper=lock;helper.terminate();helper.wait(timeout=10);helper.stdout.close();close(h)
def content():return log.read_text(encoding='utf-8-sig',errors='replace') if log.exists() else ''
def call_setup(setup,target,report,upgrade=False,cwd=None):
    r=subprocess.run([str(setup),'--ci-upgrade' if upgrade else '--ci-install',str(target),str(report)],cwd=str(cwd or target.parent),timeout=420);assert report.exists(),r.returncode;assert r.returncode==0 and report.read_text(encoding='utf-8-sig').startswith('OK'),report.read_text(encoding='utf-8-sig');return r

def probe(exe,mode,path):
    r=subprocess.run([str(exe),mode,str(path)],timeout=240);assert path.exists(),r.returncode;d=json.loads(path.read_text(encoding='utf-8-sig'));assert r.returncode==0,d;return d

def set_registry(target,version):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,KEY) as key:
        winreg.SetValueEx(key,'InstallLocation',0,winreg.REG_SZ,str(target));winreg.SetValueEx(key,'DisplayVersion',0,winreg.REG_SZ,version)

def check_runtime(exe,tmp):
    d=probe(exe,'--compat-check',tmp/'runtime.json');assert d['ok'] and d['data_root']=='ECT_Perevody' and d['drive_tag']=='ect-perevody' and d['manifest']=='https://segiter.github.io/ect-perevody/update.json',d
    print('PRODUCTION_CHANNEL_OK',flush=True)

def check_update_package():
    data=old.read_bytes();_,off,n,_=struct.unpack('<8sQQ32s',data[-56:]);z=zipfile.ZipFile(io.BytesIO(data[off:off+n]));module=types.ModuleType('legacy_updater');exec(z.read('modernization_source/updater.py'),module.__dict__)
    data={'version':'2.3.9','url':'https://github.com/SeGitEr/ect-perevody/releases/download/v2.3.9/ECT_Perevody_2.3.9_Setup.exe','sha256':digest(public),'size':public.stat().st_size};info=module.parse_manifest(data);assert info and info['version']=='2.3.9';module.verify_package(public,info);print('OLD_238_UPDATER_ACCEPTS_NEW_PACKAGE_OK',flush=True)

check_update_package()
with tempfile.TemporaryDirectory(prefix='ECT-release-CI-') as td:
    td=Path(td).resolve();target=td/'Рабочая установка';call_setup(old,target,td/'old.txt');exe=target/'ECT_Perevody.exe';h1=digest(exe);oauth=target/'_internal'/'google_oauth_client.json';oauth_hash=digest(oauth);set_registry(target,'2.3.8')
    root.mkdir(exist_ok=True,parents=True);record=root/'CI-recording.mp4';record.write_bytes(b'CI recording must survive');token=root/'CI-token.dat';token.write_bytes(b'CI token must survive');old_data=(digest(record),digest(token))
    before=len(content());report=td/'upgrade.txt';h=lock_dir(target)
    try:
        proc=subprocess.Popen([str(public),'--ci-upgrade',str(target),str(report)],cwd=str(target));deadline=time.monotonic()+300
        try:
            while time.monotonic()<deadline and proc.poll() is None:
                if 'Backup existing installation retry ' in content()[before:]:break
                time.sleep(.15)
            log_excerpt=content()[before:];assert 'Backup existing installation retry ' in log_excerpt,log_excerpt
        finally:unlock(h);h=None
        rc=proc.wait(timeout=180);assert rc==0 and report.read_text(encoding='utf-8-sig').startswith('OK'),report.read_text(encoding='utf-8-sig')
    finally:
        if h is not None:unlock(h)
    assert digest(exe)!=h1 and digest(oauth)==oauth_hash and (digest(record),digest(token))==old_data
    assert not list(td.glob('.ECT-backup-*')) and not list(td.glob('.ECT-stage-*'))
    marker=target/'_internal'/'whats-new-upgrade.json';assert marker.exists(),content()[before:];assert json.loads(marker.read_text(encoding='utf-8-sig'))=={'from':'2.3.8','to':'2.3.9'}
    check_runtime(exe,td);d=probe(exe,'--notice-check',td/'notice.json');assert d['ok'] and d['first'] and not d['second'] and d['acknowledged']=='2.3.9' and len(d['seen'])==1,d;print('UPGRADE_238_OAUTH_DATA_AND_NOTICE_OK',flush=True)
    # Verify the persisted target file is preserved across reinstall and rollback.
    saved_target=root/'recording-target.json';assert not saved_target.exists()
    saved_target.write_text(json.dumps({'version':1,'mode':'area','region':[-900,100,1200,400],'layout':[[-1366,0,1366,768],[0,0,2560,1440]]}),encoding='utf-8');saved_target_hash=digest(saved_target)
    # Persistent lock does not overwrite existing application or user data.
    set_registry(target,'2.3.9');before=len(content());report=td/'blocked.txt';h=lock_dir(target);saved=digest(exe)
    try:
        rc=subprocess.run([str(public),'--ci-upgrade',str(target),str(report)],cwd=str(target),timeout=420).returncode
        assert rc!=0 and 'Backup existing installation retry ' in content()[before:],content()[before:]
        assert digest(exe)==saved and digest(oauth)==oauth_hash and (digest(record),digest(token))==old_data and marker.exists()
        assert not list(td.glob('.ECT-backup-*')) and not list(td.glob('.ECT-stage-*'))
    finally:unlock(h)
    print('PERMANENT_LOCK_PRESERVES_PRODUCTION_OK',flush=True)
    call_setup(public,target,td/'retry.txt',True,target);assert digest(exe)==saved and digest(oauth)==oauth_hash and not marker.exists();d=probe(exe,'--notice-check',td/'same-version.json');assert d['ok'] and not d['first'] and not d['second'],d;print('REINSTALL_NO_NOTICE_OK',flush=True)
    assert digest(saved_target)==saved_target_hash; saved_target.unlink();print('PERSISTED_REGION_SURVIVES_REINSTALL_OK',flush=True)
    fresh=td/'Новая корпоративная';call_setup(company,fresh,td/'company.txt');assert (fresh/'_internal'/'google_oauth_client.json').exists();assert digest(fresh/'_internal'/'google_oauth_client.json')==oauth_hash;assert not (fresh/'_internal'/'whats-new-upgrade.json').exists();fexe=fresh/'ECT_Perevody.exe';check_runtime(fexe,td);d=probe(fexe,'--notice-check',td/'fresh-notice.json');assert d['ok'] and not d['first'],d
    clean=td/'Новая обычная';call_setup(public,clean,td/'public.txt');assert not (clean/'_internal'/'google_oauth_client.json').exists();check_runtime(clean/'ECT_Perevody.exe',td)
    d=probe(fexe,'--picker-network-check',td/'picker-network.json');assert d['ok'] and len(d['theme_system_pairs'])==12 and all(d[k] for k in ('file_filter','cancel_no_queue','accepted_original_path','browser_fallback','winhttp_verified_manifest','winhttp_verified_asset')),d;print('PRODUCTION_PICKER_AND_HTTPS',json.dumps(d,ensure_ascii=True),flush=True)
    d=probe(fexe,'--footer-check',td/'footer.json');assert d['ok'] and len(d['scroll_footer_cases'])==18 and d['support_visible'],d
    d=probe(fexe,'--network-check',td/'network.json');assert d['Drive WinHTTP'].get('http') in (401,403) and d['OAuth WinHTTP'].get('http') in (400,401,403,404,405),d
    d=probe(fexe,'--studio-check',td/'studio.json');assert d['ok'] and len(d['themes'])==6 and all(d[k] for k in ('audio_toggle','duplicate_toggle','compact_no_scroll','audio_rings','folder_picker','reserve_mode','panel_orientation','support_visible','support_copy','drive_cta','snapshot_png','snapshot_area','snapshot_cancel','render_modes','festive','library_filter')),d;print('COMPACT_UI_AND_SUPPORT_COPY_OK',flush=True)
    d=probe(fexe,'--update-ui-check',td/'update-ui.json');assert d['ok'] and all(d.get(k) for k in ('startup_check_ignores_old_snooze','later','same_session_no_duplicate','download_action')),d;print('STARTUP_UPDATE_DIALOG_OK',flush=True)
    d=probe(fexe,'--monitor-check',td/'monitor.json');assert d['ok'] and all(d.get(k) for k in ('desktop_area_no_chooser','cross_monitor_selection','native_preview','unmatched_monitor_fallback','second_monitor_selection','negative_origin','mixed_scaling')),d;print('PRODUCTION_MONITOR_CHECK',json.dumps(d,ensure_ascii=True),flush=True)
    # Separate Windows executable processes verify region/full-screen restoration in the stable channel.
    for mode in ('--region-check-write','--region-check-read','--region-check-full','--region-check-read-full'):
        d=probe(fexe,mode,td/(mode[2:]+'.json'));assert d['ok'],d;print('REGION_PERSISTENCE_STABLE',json.dumps(d,ensure_ascii=True),flush=True)
    for name in ('compact-preview.png','support-preview.png','neon-preview.png','christmas-preview.png','emerald-preview.png','capture-preview.png','picker-dark.png','picker-light.png'):assert (td/name).exists();shutil.copyfile(td/name,out/name)
    record.unlink();token.unlink();winreg.DeleteKey(winreg.HKEY_CURRENT_USER,KEY)

