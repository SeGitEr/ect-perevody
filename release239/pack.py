"""Production 2.3.9 from verified stable 2.3.8, promoting confirmed TEST fixes."""
import argparse, sys, io, hashlib, struct, tempfile, zipfile, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'compact221'))
from pack import replace_app,get_setup,checksum,FOOTER
from production_patch import VERSION,app_source,setup_source,updater_source
PUBLIC_HASH='4662d8b1712e689a0421615907b506aa98e07344112a100404052fcf0312fc9a'
COMPANY_HASH='095f72277d9259a6b19d1351fef95e4aa2f7ccfc44b1d51069773eb72c5def43'
EXE='ECT_Perevody.exe';OAUTH='_internal/google_oauth_client.json'
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,pub=get_setup(a.inputs/'ECT_Perevody_2.3.8_Setup.exe',PUBLIC_HASH);_,company=get_setup(a.inputs/'ECT_Perevody_2.3.8_Company_Setup.exe',COMPANY_HASH)
    assert EXE in pub.namelist() and EXE in company.namelist() and OAUTH not in pub.namelist() and OAUTH in company.namelist()
    src={n:pub.read('modernization_source/'+n).decode('utf-8-sig').replace('\r\n','\n') for n in ('aurora.py','drive.py','upload_queue.py','themes.py','updater.py')}
    src['updater.py']=updater_source(src['updater.py'])
    assert 'MANIFEST=BASE+"update.json"' in src['updater.py'] and 'beta-update.json' not in src['updater.py'] and 'magic!=b"ECTSET01"' in src['updater.py']
    src['aurora.py']=app_source(src['aurora.py'])
    assert 'TAG="ect-perevody"' in src['drive.py']
    assert 'cwd=str(Path(path).resolve().parent)' in src['aurora.py']
    cs=setup_source(pub.read('modernization_source/native_setup.cs').decode('utf-8-sig'))
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():(td/n).write_text(s,encoding='utf-8')
        for test in ('quota214/test_fixes.py','network216/test_network.py','beta231/test_studio.py','compact221/test_compact.py','beta233/test_palette.py','release239/test_production.py','release239/test_update_transport.py','release234/test_library.py','beta235/test_monitors.py','beta236/test_displays.py','beta237/test_desktop.py','beta238/test_persistence.py'):
            subprocess.run([sys.executable,str(HERE.parent/test),str(td)],check=True)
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
                        elif name=='README.txt':w.writestr(name,('ЕЦТ Переводы '+VERSION+' — рабочая версия Windows 10/11 x64.\nУстановите поверх предыдущей версии. Записи и пользовательские данные сохраняются.\nСайт: https://segiter.github.io/ect-perevody/\n').encode('utf-8-sig'))
                        else:w.writestr(name,base.read(name))
                    for n in ('production_patch.py','pack.py','test_production.py','test_windows.py','test_update_transport.py'):w.write(HERE/n,'modernization_source/release239/'+n)
                    for n in ('patch239.py','transport.inc','download.inc','file_dialog.inc','runtime_check.inc','test_update_transport.py'):w.write(HERE.parent/'beta239'/n,'modernization_source/beta239/'+n)
                temp.seek(0);archive=temp.read()
            with zipfile.ZipFile(io.BytesIO(archive)) as verify:
                assert verify.testzip() is None and (OAUTH in verify.namelist())==corporate and 'ECT_Perevody_Beta.exe' not in verify.namelist()
                if corporate:assert verify.read(OAUTH)==company.read(OAUTH)
            b=stub.read_bytes();assert 1024<len(b)<4194304
            footer=struct.pack(FOOTER,b'ECTSET02' if corporate else b'ECTSET01',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()

