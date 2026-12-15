"""Build isolated TEST 2.2.1 from the exact published TEST 2.2.0 binary."""
import argparse, sys,io,hashlib,marshal,struct,tempfile,zipfile,zlib,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'buildtools'))
from compat_211 import get_setup,checksum,read_archive,MAGIC,COOKIE,ENTRY,FOOTER
import patch
EXPECTED='bbd8e23de3042c8b5c0ff642c81df6262aea06f26589b28feb78dbf17ca779f9'
VERSION='2.2.1'
EXE='ECT_Perevody_Beta.exe'
def replace_app(data,sources):
    prefix,ver,lib,entries=read_archive(data);payload=bytearray();toc=bytearray();patched=set()
    for name,t,c,usz,raw in entries:
        if name=='app':
            wrapper=marshal.loads(zlib.decompress(raw) if c else raw);consts=[]
            for k in wrapper.co_consts:
                if isinstance(k,bytes):
                    try: code=marshal.loads(k)
                    except Exception:code=None
                    fn=getattr(code,'co_filename',None)
                    if fn in sources:
                        k=marshal.dumps(compile(sources[fn],fn,'exec'));patched.add(fn)
                consts.append(k)
            b=marshal.dumps(wrapper.replace(co_consts=tuple(consts)));raw=zlib.compress(b,9);usz=len(b);c=1
        n=name.encode()+b'\0';n+=b'\0'*((-18-len(n))%16);toc+=struct.pack(ENTRY,18+len(n),len(payload),len(raw),usz,c,t)+n;payload+=raw
    assert patched==set(sources),patched
    cookie=struct.pack(COOKIE,MAGIC,len(payload)+len(toc)+88,len(payload),len(toc),ver,lib)
    return bytes(checksum(bytearray(prefix+payload+toc+cookie)))
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,z=get_setup(a.base,EXPECTED);assert EXE in z.namelist() and '_internal/google_oauth_client.json' in z.namelist()
    src={n:z.read('modernization_source/'+n).decode('utf-8-sig') for n in ('aurora.py','drive.py','upload_queue.py','updater.py')};assert 'VERSION="2.2.0"' in src['updater.py'];src['updater.py']=src['updater.py'].replace('VERSION="2.2.0"','VERSION="2.2.1"');assert 'testing/beta-update.json' in src['updater.py'] and 'TAG="ect-perevody-beta"' in src['drive.py'];src['aurora.py']=patch.source(src['aurora.py']);src['themes.py']=Path(__file__).with_name('themes.py').read_text(encoding='utf-8');
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():(td/n).write_text(s,encoding='utf-8')
        subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'quota214'/'test_fixes.py'),str(td)],check=True)
        subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'network216'/'test_network.py'),str(td)],check=True)
        subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'studio220'/'test_studio.py'),str(td)],check=True)
        subprocess.run([sys.executable,str(Path(__file__).with_name("test_compact.py")),str(td)],check=True)
        app=replace_app(z.read(EXE),src);icon=td/'ECT.ico';icon.write_bytes(z.read('_internal/ECT.ico'));stub=td/'stub.exe'
        cs=z.read('modernization_source/native_setup.cs').decode('utf-8-sig').replace('2.2.0','2.2.1');
        old_exit='if(Process.GetProcessesByName(Path.GetFileNameWithoutExtension(Exe)).Length>0)Fail("Закройте ЕЦТ Переводы, включая значок в трее, и повторите установку.");'
        assert old_exit in cs
        cs=cs.replace(old_exit,'var until=DateTime.UtcNow.AddSeconds(12); while(Process.GetProcessesByName(Path.GetFileNameWithoutExtension(Exe)).Length>0) { if(DateTime.UtcNow>=until)Fail("Закройте ЕЦТ Переводы, включая значок в трее, и повторите установку."); System.Threading.Thread.Sleep(200); }')
        (td/'Setup.cs').write_text(cs,encoding='utf-8')
        subprocess.run([a.csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(stub),'/win32icon:'+str(icon),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.IO.Compression.dll','/reference:System.Web.Extensions.dll','/reference:Microsoft.CSharp.dll','/define:BETA',str(td/'Setup.cs')],check=True)
        with tempfile.TemporaryFile() as temp:
            with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
                for entry in z.infolist():
                    name=entry.filename
                    if name==EXE:w.writestr(name,app)
                    elif name.startswith('modernization_source/') and name.split('/')[-1] in src:w.writestr(name,src[name.split('/')[-1]])
                    elif name=='modernization_source/native_setup.cs':w.writestr(name,cs)
                    elif name=='README.txt':w.writestr(name,z.read(name).replace(b'2.2.0',b'2.2.1'))
                    else:w.writestr(name,z.read(name))
                for n in ('patch.py','themes.py','test_compact.py','test_installer.py','pack.py'):w.write(Path(__file__).with_name(n),'modernization_source/compact221/'+n)
            temp.seek(0);archive=temp.read()
        with zipfile.ZipFile(io.BytesIO(archive)) as verify:assert verify.testzip() is None
        b=stub.read_bytes();assert 1024<len(b)<4194304
        footer=struct.pack(FOOTER,b'ECTSET02',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'ECT_Perevody_{VERSION}_Beta_Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    assert src['aurora.py'].count('TEST')>=1
if __name__=='__main__':main()
