"""Production 2.3.8 from verified stable 2.3.7 with the confirmed persistence patch."""
import argparse, sys, io, hashlib, struct, tempfile, zipfile, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'compact221'))
from pack import replace_app,get_setup,checksum,FOOTER
from production_patch import VERSION,app_source,setup_source,once
PUBLIC_HASH='d8a5bb25d9777c5e220f4e6588fe8321bd50221cd95d5cfb5009814cff2b62c4'
COMPANY_HASH='d1b53b1462f70afba1fa15036b9bc9cfea764eb52ebe7774f6f61d5217233920'
EXE='ECT_Perevody.exe';OAUTH='_internal/google_oauth_client.json'
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,pub=get_setup(a.inputs/'ECT_Perevody_2.3.7_Setup.exe',PUBLIC_HASH);_,company=get_setup(a.inputs/'ECT_Perevody_2.3.7_Company_Setup.exe',COMPANY_HASH)
    assert EXE in pub.namelist() and EXE in company.namelist() and OAUTH not in pub.namelist() and OAUTH in company.namelist()
    src={n:pub.read('modernization_source/'+n).decode('utf-8-sig').replace('\r\n','\n') for n in ('aurora.py','drive.py','upload_queue.py','themes.py','updater.py')}
    src['updater.py']=once(src['updater.py'],'VERSION="2.3.7"','VERSION="'+VERSION+'"')
    assert 'MANIFEST=BASE+"update.json"' in src['updater.py'] and 'beta-update.json' not in src['updater.py'] and 'magic!=b"ECTSET01"' in src['updater.py']
    src['aurora.py']=app_source(src['aurora.py'])
    assert 'TAG="ect-perevody"' in src['drive.py']
    assert 'cwd=str(Path(path).resolve().parent)' in src['aurora.py']
    cs=setup_source(pub.read('modernization_source/native_setup.cs').decode('utf-8-sig'))
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():(td/n).write_text(s,encoding='utf-8')
        for test in ('quota214/test_fixes.py','network216/test_network.py','beta231/test_studio.py','compact221/test_compact.py','beta233/test_palette.py','release238/test_production.py','release234/test_library.py','beta235/test_monitors.py','beta236/test_displays.py','beta237/test_desktop.py','beta238/test_persistence.py'):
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
                    for n in ('production_patch.py','pack.py','test_production.py','test_windows.py'):w.write(HERE/n,'modernization_source/release238/'+n)
                    for n in ('patch238.py','persistence.inc','main.inc','runtime_check.inc','test_persistence.py'):w.write(HERE.parent/'beta238'/n,'modernization_source/beta238/'+n)
                temp.seek(0);archive=temp.read()
            with zipfile.ZipFile(io.BytesIO(archive)) as verify:
                assert verify.testzip() is None and (OAUTH in verify.namelist())==corporate and 'ECT_Perevody_Beta.exe' not in verify.namelist()
                if corporate:assert verify.read(OAUTH)==company.read(OAUTH)
            b=stub.read_bytes();assert 1024<len(b)<4194304
            footer=struct.pack(FOOTER,b'ECTSET02' if corporate else b'ECTSET01',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()
