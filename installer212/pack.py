"""Repackage verified 2.1.1 candidates with native installer, keeping runtime and OAuth intact."""
import argparse, sys, io, hashlib, marshal, struct, tempfile, zipfile, zlib, subprocess, os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'buildtools'))
from compat_211 import get_setup, checksum, read_archive, MAGIC, COOKIE, ENTRY, FOOTER
BASE='ECT_Perevody_2.1.1'
NEW='ECT_Perevody_2.1.2'
HASHES={
'Setup':'c33bf3524873d5c4ecda23a2dcbc0f878c9f57cdad2814d27d1a2d978906a4d6',
'Company_Setup':'7cb3785817089b85a084d87d48cd466498ddc4058865a99d49beb8a0580984d6',
'Beta_Setup':'8b7684f4e8d2be662028270e8a534db19880f4c20d64d9582295c2295d49ae20'}
def replace_app(data,source):
    prefix,ver,lib,entries=read_archive(data); payload=bytearray();toc=bytearray();patched=0
    for name,t,c,usz,raw in entries:
        if name=='app':
            wrapper=marshal.loads(zlib.decompress(raw) if c else raw); consts=[]
            for k in wrapper.co_consts:
                if isinstance(k,bytes):
                    try: code=marshal.loads(k)
                    except Exception: code=None
                    if getattr(code,'co_filename',None)=='updater.py':
                        k=marshal.dumps(compile(source,'updater.py','exec'));patched+=1
                consts.append(k)
            b=marshal.dumps(wrapper.replace(co_consts=tuple(consts)));raw=zlib.compress(b,9);usz=len(b);c=1
        n=name.encode()+b'\0';n+=b'\0'*((-18-len(n))%16);toc+=struct.pack(ENTRY,18+len(n),len(payload),len(raw),usz,c,t)+n;payload+=raw
    assert patched==1,patched
    cookie=struct.pack(COOKIE,MAGIC,len(payload)+len(toc)+88,len(payload),len(toc),ver,lib)
    return bytes(checksum(bytearray(prefix+payload+toc+cookie)))
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for variant,expected in HASHES.items():
            _,z=get_setup(a.inputs/f'{BASE}_{variant}.exe',expected); beta=variant.startswith('Beta');company=variant!='Setup'; exe='ECT_Perevody_Beta.exe' if beta else 'ECT_Perevody.exe'
            assert ('_internal/google_oauth_client.json' in z.namelist())==company
            source=z.read('modernization_source/updater.py').decode('utf-8-sig');assert 'VERSION="2.1.1"' in source;source=source.replace('VERSION="2.1.1"','VERSION="2.1.2"')
            app=replace_app(z.read(exe),source);icon=td/'ECT.ico';icon.write_bytes(z.read('_internal/ECT.ico'));stub=td/'stub.exe'
            cmd=[a.csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(stub),'/win32icon:'+str(icon),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.IO.Compression.dll','/reference:System.Web.Extensions.dll','/reference:Microsoft.CSharp.dll']
            if beta:cmd+=['/define:BETA']
            subprocess.run(cmd+[str(Path(__file__).with_name('Setup.cs').resolve())],check=True)
            with tempfile.TemporaryFile() as temp:
                with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
                    for entry in z.infolist():
                        name=entry.filename
                        if name==exe:w.writestr(name,app)
                        elif name=='modernization_source/updater.py':w.writestr(name,source)
                        elif name=='README.txt':w.writestr(name,z.read(name).replace(b'2.1.1',b'2.1.2'))
                        elif name not in ('Install.cmd','Install.ps1','ECT_Perevody_Setup.iss','modernization_source/installer.ps1'):w.writestr(name,z.read(name))
                    w.write(Path(__file__).with_name('Setup.cs'),'modernization_source/native_setup.cs')
                    w.write(Path(__file__),'modernization_source/pack_212.py')
                temp.seek(0); archive=temp.read()
            with zipfile.ZipFile(io.BytesIO(archive)) as verify:assert verify.testzip() is None
            b=stub.read_bytes();assert 1024<len(b)<4194304
            footer=struct.pack(FOOTER,b'ECTSET02' if company else b'ECTSET01',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'{NEW}_{variant}.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()
