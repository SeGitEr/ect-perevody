"""Build 2.2.2 from the hash-verified published 2.2.1 TEST installer."""
import argparse,sys,io,hashlib,struct,tempfile,zipfile,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'compact221'))
from pack import replace_app, get_setup,checksum,FOOTER
from patch_setup import patch,once
EXPECTED='d3aa8c757b2d0771b7c429b103d86c1f325868d6a79a4ef970928fe2465acb78'
EXE='ECT_Perevody_Beta.exe'
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,z=get_setup(a.base,EXPECTED);assert EXE in z.namelist() and '_internal/google_oauth_client.json' in z.namelist()
    src={n:z.read('modernization_source/'+n).decode('utf-8-sig') for n in ('aurora.py','drive.py','upload_queue.py','updater.py','themes.py')}
    src['updater.py']=once(src['updater.py'],'VERSION="2.2.1"','VERSION="2.2.2"');assert 'testing/beta-update.json' in src['updater.py'] and 'TAG="ect-perevody-beta"' in src['drive.py']
    src['aurora.py']=once(src['aurora.py'],'subprocess.Popen([str(path)],close_fds=True)','subprocess.Popen([str(Path(path).resolve())],cwd=str(Path(path).resolve().parent),close_fds=True)')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():(td/n).write_text(s,encoding='utf-8')
        for test in ('quota214/test_fixes.py','network216/test_network.py','studio220/test_studio.py','compact221/test_compact.py'):
            subprocess.run([sys.executable,str(HERE.parent/test),str(td)],check=True)
        app=replace_app(z.read(EXE),src);icon=td/'ECT.ico';icon.write_bytes(z.read('_internal/ECT.ico'));stub=td/'stub.exe'
        cs=patch(z.read('modernization_source/native_setup.cs').decode('utf-8-sig'));(td/'Setup.cs').write_text(cs,encoding='utf-8')
        subprocess.run([a.csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(stub),'/win32icon:'+str(icon),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.IO.Compression.dll','/reference:System.Web.Extensions.dll','/reference:Microsoft.CSharp.dll','/define:BETA',str(td/'Setup.cs')],check=True)
        with tempfile.TemporaryFile() as temp:
            with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
                for entry in z.infolist():
                    name=entry.filename
                    if name==EXE:w.writestr(name,app)
                    elif name.startswith('modernization_source/') and name.split('/')[-1] in src and name.count('/')==1:w.writestr(name,src[name.split('/')[-1]])
                    elif name=='modernization_source/native_setup.cs':w.writestr(name,cs)
                    elif name=='README.txt':w.writestr(name,z.read(name).replace(b'2.2.1',b'2.2.2'))
                    else:w.writestr(name,z.read(name))
                for n in ('patch_setup.py','pack.py','test_upgrade.py'):w.write(HERE/n,'modernization_source/installer222/'+n)
            temp.seek(0);archive=temp.read()
        with zipfile.ZipFile(io.BytesIO(archive)) as verify:assert verify.testzip() is None
        b=stub.read_bytes();assert 1024<len(b)<4194304
        footer=struct.pack(FOOTER,b'ECTSET02',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/'ECT_Perevody_2.2.2_Beta_Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()
