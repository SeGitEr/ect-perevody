"""Promote 2.4.2 features onto the existing production identities."""
import argparse,sys,io,hashlib,struct,tempfile,zipfile,subprocess,re,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'compact221'))
from pack import replace_app,get_setup,checksum,FOOTER
def load(ver):
    spec=importlib.util.spec_from_file_location('patch'+ver,ROOT/('beta'+ver)/('patch'+ver+'.py'))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
p240,p241,p242=map(load,('240','241','242'))
VERSION='2.4.2'
EXE='ECT_Perevody.exe'
OAUTH='_internal/google_oauth_client.json'
NOTES=('Новая студия записи и боковая навигация.','Единая библиотека, обрезка видео и редактор скриншотов.','Умный блокнот и временные метки.','Настройки видимости мини-панели, восстановление записи и управление очередью загрузок.')
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,pub=get_setup(a.inputs/'ECT_Perevody_2.3.9_Setup.exe','bec651e9f93b9a669eb3f624c99767f369ba6285535cd532e363102a42adcd2c')
    _,company=get_setup(a.inputs/'ECT_Perevody_2.3.9_Company_Setup.exe','950ef86c6b3654c3204adbaa8e15b35456835630a88bb46a942ee2dcbfc7c3a9')
    _,beta=get_setup(a.inputs/'ECT_Perevody_2.4.2_Beta_Setup.exe','e0f4021cb079871ca1fc8514f5ca472290b4e469476be58fc97dc75a869cd215')
    assert OAUTH not in pub.namelist() and OAUTH in company.namelist()
    src={n:pub.read('modernization_source/'+n).decode('utf-8-sig').replace('\r\n','\n') for n in ('aurora.py','drive.py','upload_queue.py','themes.py','updater.py')}
    # Reuse the exact approved feature sources, retaining stable-only application identity and OAuth semantics.
    s=p242.patch_app(p241.patch_app(p240.patch_app(src['aurora.py'])))
    s=s.replace('ЕЦТ Переводы [ТЕСТ] | "+updater.VERSION+" TEST · ','ЕЦТ Переводы | "+updater.VERSION+" · ')
    s=s.replace('Официальная страница GitHub. Для тестовой сборки выбирайте TEST.','Официальная страница стабильного релиза GitHub.')
    s=s.replace('assert updater.parse_manifest(package,current="0.0.0") and package["version"]=="2.3.8"','assert updater.parse_manifest(package,current="0.0.0") and updater.version(package["version"])>=(2,3,9)')
    s=s.replace('[TEST] cloud-fixture.mp4','cloud-fixture.mp4').replace('[TEST] 2026-12-28','2026-12-28')
    s,n=re.subn(r'^_WHATS_NEW_LINES = .*$',lambda _: '_WHATS_NEW_LINES = '+repr(NOTES),s,flags=re.M);assert n==1
    assert 'ЕЦТ Переводы [ТЕСТ]' not in s and 'name="ECT_Perevody"' in s
    src['aurora.py']=s
    src['drive.py']=p240.patch_drive(src['drive.py']);src['upload_queue.py']=p240.patch_queue(src['upload_queue.py'])
    src['themes.py']=p242.patch_theme(p241.patch_theme(src['themes.py']))
    assert src['themes.py']==beta.read('modernization_source/themes.py').decode('utf-8-sig').replace('\r\n','\n')
    assert 'VERSION="2.3.9"' in src['updater.py'];src['updater.py']=src['updater.py'].replace('VERSION="2.3.9"','VERSION="2.4.2"')
    assert 'MANIFEST=BASE+"update.json"' in src['updater.py'] and 'beta-update.json' not in src['updater.py'] and 'TAG="ect-perevody"' in src['drive.py']
    cs=pub.read('modernization_source/native_setup.cs').decode('utf-8-sig');assert 'const string Version="2.3.9"' in cs and 'WriteUpgradeNotice' in cs
    cs=cs.replace('const string Version="2.3.9"','const string Version="2.4.2"')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():compile(s,n,'exec');(td/n).write_text(s,encoding='utf-8')
        for test in ('quota214/test_fixes.py','network216/test_network.py','beta235/test_monitors.py','beta236/test_displays.py','beta237/test_desktop.py','beta238/test_persistence.py','beta240/test_phase1.py','beta241/test_phase2.py','beta242/test_journal.py'):
            subprocess.run([sys.executable,str(ROOT/test),str(td)],check=True)
        transport=(ROOT/'release239/test_update_transport.py').read_text(encoding='utf-8').replace('2.3.10','2.4.3')
        (td/'transport.py').write_text(transport,encoding='utf-8');subprocess.run([sys.executable,str(td/'transport.py'),str(td)],check=True)
        app=replace_app(pub.read(EXE),src);icon=td/'ECT.ico';icon.write_bytes(pub.read('_internal/ECT.ico'));stub=td/'stub.exe';(td/'Setup.cs').write_text(cs,encoding='utf-8')
        subprocess.run([a.csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(stub),'/win32icon:'+str(icon),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.IO.Compression.dll','/reference:System.Web.Extensions.dll','/reference:Microsoft.CSharp.dll',str(td/'Setup.cs')],check=True)
        for corporate,base in ((False,pub),(True,company)):
            with tempfile.TemporaryFile() as temp:
                with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
                    for entry in base.infolist():
                        name=entry.filename
                        if name==EXE:w.writestr(name,app)
                        elif name.startswith('modernization_source/') and name.split('/')[-1] in src and name.count('/')==1:w.writestr(name,src[name.split('/')[-1]])
                        elif name=='modernization_source/native_setup.cs':w.writestr(name,cs)
                        elif name=='README.txt':w.writestr(name,('ЕЦТ Переводы 2.4.2 — рабочая версия Windows 10/11 x64.\nУстановите поверх предыдущей версии. Записи и пользовательские данные сохраняются.\n').encode('utf-8-sig'))
                        else:w.writestr(name,base.read(name))
                temp.seek(0);archive=temp.read()
            with zipfile.ZipFile(io.BytesIO(archive)) as verify:
                assert verify.testzip() is None and (OAUTH in verify.namelist())==corporate and 'ECT_Perevody_Beta.exe' not in verify.namelist()
                if corporate:assert verify.read(OAUTH)==company.read(OAUTH)
            b=stub.read_bytes();assert 1024<len(b)<4194304
            footer=struct.pack(FOOTER,b'ECTSET02' if corporate else b'ECTSET01',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    # Test the actual 2.3.9 production updater against the new package.
    import types
    m=types.ModuleType('legacy_updater');exec(pub.read('modernization_source/updater.py'),m.__dict__)
    def info(corporate):
        f=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe'
        return dict(version=VERSION,url=f'https://github.com/SeGitEr/ect-perevody/releases/download/v{VERSION}/{f.name}',sha256=hashlib.sha256(f.read_bytes()).hexdigest(),size=f.stat().st_size)
    data=info(False);m.verify_package(a.out/'ECT_Perevody_2.4.2_Setup.exe',m.parse_manifest(data));data.update(notes=' '.join(NOTES),employee_download=info(True))
    (a.out/'update.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
