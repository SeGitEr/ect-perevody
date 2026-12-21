"""Production 2.3.4 from verified stable 2.2.3 runtime and TEST 2.3.4 sources."""
import argparse, sys, io, hashlib, struct, tempfile, zipfile, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'compact221'))
from pack import replace_app,get_setup,checksum,FOOTER
from production_patch import VERSION,app_source,drive_source,setup_source,once
PUBLIC_HASH='26e3e52c3bb45ccd60ef80cd0358b70ada104a53f04f69ae5d4486839bc42004'
COMPANY_HASH='1d23335c941734750ab2f6c13e37817371aa8e776b32505b790ea8f0d19e6eb3'
BETA_HASH='ec13b7d1707c871afec9b92e56f9bf03ee81337a32d29172135ad6d9edaa1cc6'
EXE='ECT_Perevody.exe';OAUTH='_internal/google_oauth_client.json'
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,pub=get_setup(a.inputs/'ECT_Perevody_2.2.3_Setup.exe',PUBLIC_HASH);_,company=get_setup(a.inputs/'ECT_Perevody_2.2.3_Company_Setup.exe',COMPANY_HASH);_,beta=get_setup(a.inputs/'ECT_Perevody_2.3.4_Beta_Setup.exe',BETA_HASH)
    assert EXE in pub.namelist() and EXE in company.namelist() and OAUTH not in pub.namelist() and OAUTH in company.namelist() and 'ECT_Perevody_Beta.exe' in beta.namelist()
    # The original legacy bytecode is taken from PRODUCTION: do not inherit beta data root or default hotkeys.
    src={n:beta.read('modernization_source/'+n).decode('utf-8-sig') for n in ('aurora.py','drive.py','upload_queue.py','themes.py')}
    stable_updater=pub.read('modernization_source/updater.py').decode('utf-8-sig')
    src['updater.py']=once(stable_updater,'VERSION="2.2.3"','VERSION="'+VERSION+'"')
    assert 'MANIFEST=BASE+"update.json"' in src['updater.py'] and 'beta-update.json' not in src['updater.py'] and 'magic!=b"ECTSET01"' in src['updater.py']
    src['aurora.py']=app_source(src['aurora.py']);assert 'cwd=str(Path(path).resolve().parent)' in src['aurora.py'];src['drive.py']=drive_source(src['drive.py'])
    cs=setup_source(beta.read('modernization_source/native_setup.cs').decode('utf-8-sig'))
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():(td/n).write_text(s,encoding='utf-8')
        for test in ('quota214/test_fixes.py','network216/test_network.py','beta231/test_studio.py','compact221/test_compact.py','beta233/test_palette.py','release234/test_production.py','release234/test_library.py'):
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
                    for n in ('production_patch.py','pack.py','test_production.py','test_windows.py','test_library.py','test_launch.py'):w.write(HERE/n,'modernization_source/release234/'+n)
                temp.seek(0);archive=temp.read()
            with zipfile.ZipFile(io.BytesIO(archive)) as verify:
                assert verify.testzip() is None and (OAUTH in verify.namelist())==corporate and 'ECT_Perevody_Beta.exe' not in verify.namelist()
                if corporate:assert verify.read(OAUTH)==company.read(OAUTH)
            b=stub.read_bytes();assert 1024<len(b)<4194304
            footer=struct.pack(FOOTER,b'ECTSET02' if corporate else b'ECTSET01',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()
