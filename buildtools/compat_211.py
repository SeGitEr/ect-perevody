"""Reproducible 2.1.1 migration from the verified 2.1.0 installer.
Run with Python 3.12. Dependencies are extracted from pinned Windows wheels.
No user recordings, auth tokens or private configuration are read by this tool.
"""
import argparse, base64, gzip, hashlib, io, json, marshal, os, re, shutil, struct, subprocess, sys, tempfile, zipfile, zlib
from pathlib import Path
VERSION='2.1.1'
OLD_SHA='95993c146a8de0b80a0a1231be6287d32e47d895143e35e14280540e5817b02d'
COMPANY_SHA='47b0955c82c9e402ae519bcf347ae2336ecdee2b6f8a307afc8e5ceea3ddd069'
MAGIC=b'MEI\014\013\012\013\016'; COOKIE='!8sIIII64s'; ENTRY='!IIIIBc'; FOOTER='<8sQQ32s'
WHEELS={'numpy':'2.2.6','opencv_python':'4.12.0.88'}
def get_setup(path,expected):
    data=path.read_bytes(); assert hashlib.sha256(data).hexdigest()==expected, 'Wrong input setup hash'
    magic,off,n,sha=struct.unpack(FOOTER,data[-56:]); payload=data[off:off+n]
    assert magic in (b'ECTSET01',b'ECTSET02') and off+n+56==len(data) and hashlib.sha256(payload).digest()==sha
    return data[:off],zipfile.ZipFile(io.BytesIO(payload))
def checksum(out):
    pe=struct.unpack_from('<I',out,0x3c)[0]; assert out[pe:pe+4]==b'PE\0\0'; i=pe+24+64
    struct.pack_into('<I',out,i,0); value=sum(memoryview(out if len(out)%2==0 else out+b'\0').cast('H'))
    for _ in range(3):value=(value&0xffff)+(value>>16)
    struct.pack_into('<I',out,i,(value&0xffff)+len(out)); return out
def read_archive(data):
    p=data.rfind(MAGIC);magic,pkg,toff,tlen,ver,lib=struct.unpack(COOKIE,data[p:p+88]);start=p+88-pkg
    assert p+88==len(data) and ver==312; entries=[];i=start+toff
    while i<start+toff+tlen:
        n,off,sz,usz,c,t=struct.unpack(ENTRY,data[i:i+18]);name=data[i+18:i+n].rstrip(b'\0').decode();i+=n
        entries.append((name,t,c,usz,data[start+off:start+off+sz]))
    return data[:start],ver,lib,entries
def strip_pyz(raw):
    assert raw[:4]==b'PYZ\0'; oldoff=int.from_bytes(raw[8:12],'big'); toc=marshal.loads(raw[oldoff:]); assert isinstance(toc,list)
    data=bytearray(raw[:oldoff]); new=[(n,t) for n,t in toc if n.split('.')[0] not in ('numpy','cv2')]
    assert len(new)<len(toc) and not any(n.split('.')[0] in ('numpy','cv2') for n,t in new)
    return bytes(data)+marshal.dumps(new)
def patch_drive(s):
    s=s.replace('def request(url,method=', 'class TransientNetworkError(RuntimeError): pass\n\ndef request(url,method=',1)
    s=s.replace('        # Avoid exposing access tokens or signed upload URLs in errors.', '''        if e.code in (408,429,500,502,503,504):
            raise TransientNetworkError(f"Временная ошибка Google Drive (HTTP {e.code}).") from None
        # Avoid exposing access tokens or signed upload URLs in errors.''')
    s=s.replace('def payload(obj):', '''    except (ue.URLError, TimeoutError, ConnectionError, OSError):
        raise TransientNetworkError("Соединение с Google Drive прервано. Проверьте интернет.") from None

def payload(obj):''')
    s=s.replace('        return request(url,method,body,h)', '''        for attempt in range(4 if method=="GET" else 1):
            try:return request(url,method,body,h)
            except TransientNetworkError:
                if method!="GET" or attempt==3:raise
                time.sleep(2**attempt)''')
    start=s.index('        offset=0\n',s.index('    def upload('));end=s.index('    def recordings(',start)
    s=s[:start]+'''        offset=0; failures=0
        def query_status():
            for attempt in range(4):
                try:
                    return self.call(url,"PUT",b"",{"Content-Length":"0","Content-Range":f"bytes */{size}"})
                except TransientNetworkError:
                    if attempt==3:raise
                    time.sleep(2**attempt)
        with p.open("rb") as f:
            while offset<size:
                f.seek(offset);chunk=f.read(4*1024*1024);end=offset+len(chunk)-1
                if not chunk:raise RuntimeError("Локальная запись изменилась во время загрузки.")
                try:
                    status,h,body=self.call(url,"PUT",chunk,{"Content-Type":"video/mp4","Content-Length":str(len(chunk)),"Content-Range":f"bytes {offset}-{end}/{size}"})
                except TransientNetworkError:
                    failures+=1
                    if failures>5:raise
                    progress("Связь прервана. Восстанавливаем загрузку…")
                    time.sleep(min(2**failures,16));status,h,body=query_status()
                if status in (200,201):
                    progress("Drive: 100%")
                    file_id=parse(body).get("id")
                    if not file_id:raise RuntimeError("Файл загружен, но Google не вернул ID. Обновите список записей.")
                    return self.upload_result(file_id,p.name,date,auto_share,progress)
                if status!=308:raise RuntimeError("Google не подтвердил загрузку.")
                ack=header(h,"Range")
                nxt=int(ack.rsplit("-",1)[1])+1 if ack else 0
                if nxt<0 or nxt>=size:raise RuntimeError("Google вернул неподтверждённое состояние загрузки. Повторим после проверки списка записей.")
                if nxt<=offset:
                    failures+=1
                    if failures>5:raise TransientNetworkError("Загрузка временно остановилась; запись сохранена в очереди.")
                    time.sleep(min(2**failures,16))
                else:failures=0
                offset=nxt;progress(f"Drive: {offset*100//size}%")
        raise RuntimeError("Google не подтвердил завершение загрузки.")
'''+s[end:]
    return s

def channel_sources(root,beta):
    src=root/'modernization_source'; files={n:(src/n).read_text(encoding='utf-8-sig') for n in ('drive.py','win_clipboard.py','upload_queue.py','themes.py','updater.py','aurora.py','installer.ps1')}
    files['drive.py']=patch_drive(files['drive.py'])
    files['updater.py']=files['updater.py'].replace('VERSION="2.1.0"','VERSION="2.1.1"')
    # Conservative default on machines with two cores, with all quality choices retained.
    a=files['aurora.py']; a=a.replace('old.DEFAULTS.update(profile=next(iter(PROFILES)),','old.DEFAULTS.update(profile=("Экономное · 720p / 10 FPS" if (os.cpu_count() or 2)<=2 else next(iter(PROFILES))),')
    files['aurora.py']=a
    inst=files['installer.ps1'].replace('2.1.0',VERSION)
    # The installer stops a failed self-test before replacing any installed version.
    point='        # Updating the unpersonalized public package'
    check='''        Update-Status 'Проверяем совместимость процессора и библиотек…' 86
        $smoke=Join-Path $parent ('ect-smoke-'+$guid+'.json')
        try {
            $process=Start-Process -FilePath (Join-Path $stage $exeName) -WorkingDirectory $stage -ArgumentList @('--compat-check',('"'+$smoke+'"')) -PassThru -WindowStyle Hidden
            if(-not $process.WaitForExit(90000)){try{$process.Kill()}catch{};throw 'Проверка совместимости не завершилась. Прежняя версия не изменена.'}
            if($process.ExitCode -ne 0 -or -not(Test-Path -LiteralPath $smoke)){throw 'Проверка совместимости не пройдена. Прежняя версия не изменена.'}
            $result=Get-Content -LiteralPath $smoke -Raw -Encoding UTF8|ConvertFrom-Json
            if(-not $result.ok){throw ('Проверка совместимости: '+$result.error)}
        }finally{Remove-Item -LiteralPath $smoke -Force -ErrorAction SilentlyContinue}
'''
    assert point in inst;inst=inst.replace(point,check+point,1)
    if beta:
        files['drive.py']=files['drive.py'].replace('TAG="ect-perevody"','TAG="ect-perevody-beta"').replace('ЕЦТ Переводы — Записи','ЕЦТ Переводы — ТЕСТОВЫЕ записи')
        u=files['updater.py'].replace('MANIFEST=BASE+"update.json"','MANIFEST="https://raw.githubusercontent.com/SeGitEr/ect-perevody/testing/beta-update.json"').replace('p.hostname=="segiter.github.io" and p.path=="/ect-perevody/update.json"','p.hostname=="raw.githubusercontent.com" and p.path=="/SeGitEr/ect-perevody/testing/beta-update.json"').replace('f"v{v}/ECT_Perevody_{v}_Setup.exe"','f"v{v}-beta/ECT_Perevody_{v}_Beta_Setup.exe"').replace('magic!=b"ECTSET01"','magic!=b"ECTSET02"').replace("f\"ECT_Perevody_{upd['version']}_Setup.exe\"","f\"ECT_Perevody_{upd['version']}_Beta_Setup.exe\"")
        files['updater.py']=u
        files['aurora.py']=files['aurora.py'].replace('VERSION=updater.VERSION+" Aurora Cloud"','VERSION=updater.VERSION+" TEST · Aurora Cloud"').replace('drive_auto_share=True','drive_auto_share=False').replace('setWindowTitle("ЕЦТ Переводы | "+VERSION)','setWindowTitle("ЕЦТ Переводы [ТЕСТ] | "+VERSION)').replace('app.setApplicationName("ЕЦТ Переводы")','app.setApplicationName("ЕЦТ Переводы [ТЕСТ]")')
        inst=inst.replace('ECT_Perevody','ECT_Perevody_Beta').replace('ECT Perevody','ECT Perevody Beta').replace('ECT-Perevody-Aurora','ECT-Perevody-Aurora-Beta').replace('ЕЦТ Переводы','ЕЦТ Переводы [ТЕСТ]').replace('AURORA CLOUD  /  УСТАНОВКА','AURORA CLOUD  /  ТЕСТОВАЯ ВЕРСИЯ')
    # Block cross-channel nesting and overwriting even for custom install directories.
    other='ECT-Perevody-Aurora' if beta else 'ECT-Perevody-Aurora-Beta'
    other_folder='ECT Perevody' if beta else 'ECT Perevody Beta'
    other_data='ECT_Perevody' if beta else 'ECT_Perevody_Beta'
    guard=f'''    $otherKey='HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{other}'
    $protected=@((Join-Path $env:LOCALAPPDATA 'Programs\\{other_folder}'),(Join-Path $env:LOCALAPPDATA '{other_data}'))
    try{{$protected+=((Get-ItemProperty -LiteralPath $otherKey -ErrorAction Stop).InstallLocation)}}catch{{}}
    foreach($p in $protected){{if($p){{$p=[IO.Path]::GetFullPath($p).TrimEnd('\\');if($full.Equals($p,[StringComparison]::OrdinalIgnoreCase) -or $full.StartsWith($p+'\\',[StringComparison]::OrdinalIgnoreCase) -or $p.StartsWith($full+'\\',[StringComparison]::OrdinalIgnoreCase)){{throw 'Выберите папку вне другого канала ЕЦТ Переводы.'}}}}}}
'''
    assert '    return $full\n' in inst;files['installer.ps1']=inst.replace('    return $full\n',guard+'    return $full\n',1)
    return files

SMOKE='''
def compat_check(path):
    import json, tempfile, traceback, subprocess, os
    from pathlib import Path
    result={"ok":False}
    try:
        import numpy as np, cv2
        from PySide6.QtWidgets import QApplication, QWidget
        from numpy._core._multiarray_umath import __cpu_baseline__
        result["numpy"]=np.__version__;result["numpy_baseline"]=list(__cpu_baseline__);result["opencv"]=cv2.__version__
        assert np.__version__=="2.2.6" and cv2.__version__=="4.12.0"
        assert set(__cpu_baseline__) <= {"SSE","SSE2","SSE3","SSSE3","SSE41","SSE4_1","CX16","LAHF"}, str(__cpu_baseline__)
        import re
        baseline=re.search(r"Baseline:\\s*([^\\r\\n]+)",cv2.getBuildInformation()).group(1).split()
        result["opencv_baseline"]=baseline
        assert set(baseline) <= {"SSE","SSE2","SSE3","SSSE3","SSE4_1","SSE4.1"}, str(baseline)
        app=QApplication(["compat-check","-platform","offscreen"]);w=QWidget();w.resize(64,64);w.show();app.processEvents();w.close()
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);avi=d/"check.avi";mp4=d/"check.mp4";video=cv2.VideoWriter(str(avi),cv2.VideoWriter_fourcc(*"XVID"),10,(64,64));assert video.isOpened();video.write(np.zeros((64,64,3),dtype=np.uint8));video.release()
            import soundfile as sf
            wav=d/"check.wav";sf.write(str(wav),np.zeros((4800,2),dtype=np.float32),48000)
            f=Path(sys._MEIPASS)/"ffmpeg.exe";r=subprocess.run([str(f),"-hide_banner","-loglevel","error","-y","-cpuflags","sse+sse2+sse3+ssse3+sse4.1","-i",str(avi),"-i",str(wav),"-c:v","libx264","-c:a","aac","-pix_fmt","yuv420p",str(mp4)],capture_output=True,timeout=35,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0));assert r.returncode==0 and mp4.stat().st_size>100, r.stderr.decode(errors="replace")[-400:]
        result["data_root"]=str(sys.modules["ect_legacy"].ROOT.name);result["drive_tag"]=sys.modules["ect_drive"].TAG;result["manifest"]=sys.modules["ect_updater"].MANIFEST;result["ok"]=True
    except BaseException as e:result["error"]=str(e);result["traceback"]=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
    return 0 if result["ok"] else 1
'''
def repack_app(data,files,beta):
    prefix,version,lib,entries=read_archive(data); payload=bytearray();toc=bytearray()
    for name,t,c,usz,raw in entries:
        if name=='app':
            wrapper=marshal.loads(zlib.decompress(raw) if c else raw); original=marshal.loads(next(x for x in wrapper.co_consts if isinstance(x,bytes)))
            if beta:
                original=original.replace(co_consts=tuple('ECT_Perevody_Beta' if x=='ECT_Perevody' else x.replace('ctrl+shift+','ctrl+alt+') if isinstance(x,str) and x.startswith('ctrl+shift+') else x for x in original.co_consts))
            mods=[('ect_legacy',marshal.dumps(original))]+[(mod,marshal.dumps(compile(files[fn],fn,'exec'))) for mod,fn in (('ect_drive','drive.py'),('ect_clipboard','win_clipboard.py'),('ect_queue','upload_queue.py'),('ect_themes','themes.py'),('ect_updater','updater.py'),('ect_aurora','aurora.py'))]
            code='import sys, types, marshal\n'
            # External pure Python wheels take precedence; removed PYZ entries prevent mixed versions.
            code+='sys.path.insert(0,sys._MEIPASS)\ntry:\n'
            for mod,b in mods:code+=f' m=types.ModuleType({mod!r}); m.__file__=__file__; sys.modules[{mod!r}]=m; exec(marshal.loads({b!r}), m.__dict__)\n'
            code+='except BaseException as e:\n if len(sys.argv)>2 and sys.argv[1]=="--compat-check":\n  import json,traceback\n  open(sys.argv[2],"w",encoding="utf-8").write(json.dumps({"ok":False,"error":str(e),"traceback":traceback.format_exc()},ensure_ascii=False));sys.exit(1)\n raise\n'+SMOKE+'\nif len(sys.argv)>2 and sys.argv[1]=="--compat-check":sys.exit(compat_check(sys.argv[2]))\nsys.exit(sys.modules["ect_aurora"].run())\n'
            data2=marshal.dumps(compile(code,'app.py','exec'));raw=zlib.compress(data2,9);usz=len(data2);c=1
        elif name=='PYZ.pyz':
            assert c==0;raw=strip_pyz(raw);usz=len(raw)
        n=name.encode()+b'\0';n+=b'\0'*((-18-len(n))%16);toc+=struct.pack(ENTRY,18+len(n),len(payload),len(raw),usz,c,t)+n;payload+=raw
    cookie=struct.pack(COOKIE,MAGIC,len(payload)+len(toc)+88,len(payload),len(toc),version,lib)
    return bytes(checksum(bytearray(prefix+payload+toc+cookie)))
def patch_stub(stub,script):
    stub=bytearray(stub); marker='powershell.exe -NoLogo -NoProfile -NonInteractive -STA -EncodedCommand '.encode('utf-16le');i=stub.index(marker)+len(marker);j=i
    while stub[j:j+2]!=b'\0\0':j+=2
    while j+2<len(stub) and stub[j:j+2]==b'\0\0':j+=2
    j-=2  # retain a terminating UTF-16 zero in the reserved .data area
    gz=base64.b64encode(gzip.compress(script.encode('utf-8'),compresslevel=9,mtime=0)).decode()
    loader=f"$ErrorActionPreference='Stop';$m=[IO.MemoryStream]::new([Convert]::FromBase64String('{gz}'));$g=[IO.Compression.GZipStream]::new($m,[IO.Compression.CompressionMode]::Decompress);$r=[IO.StreamReader]::new($g,[Text.Encoding]::UTF8);try{{$s=$r.ReadToEnd();&([ScriptBlock]::Create($s))}}finally{{$r.Dispose();$g.Dispose();$m.Dispose()}};exit $LASTEXITCODE"
    cmd=base64.b64encode(loader.encode('utf-16le')).decode().encode('utf-16le');assert len(cmd)<=j-i and len(cmd)//2+len(marker)//2+1<32767,(len(cmd),j-i);stub[i:j]=cmd+b'\0'*(j-i-len(cmd));return stub

def wheels_into(root,wheels):
    internal=root/'_internal'
    for p in list(internal.glob('numpy*'))+list(internal.glob('cv2'))+list(internal.glob('opencv*')):
        if p.is_dir():shutil.rmtree(p)
        else:p.unlink()
    for name,version in WHEELS.items():
        matches=list(wheels.glob(f'{name}-{version}-*win_amd64.whl'));assert len(matches)==1,(name,matches)
        with zipfile.ZipFile(matches[0]) as z:z.extractall(internal)
    assert (internal/'numpy/__init__.py').exists() and (internal/'cv2/__init__.py').exists()

def make_package(root,stub,files,oauth,beta,dest):
    # Include original sources and updated build files for reproducibility. Never log OAuth contents.
    exe='ECT_Perevody_Beta.exe' if beta else 'ECT_Perevody.exe';src=root/'modernization_source'
    with tempfile.TemporaryFile() as temp:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for p in sorted(root.rglob('*')):
                if not p.is_file():continue
                rel=p.relative_to(root).as_posix()
                if rel in ('_internal/google_oauth_client.json','ECT_Perevody.exe','ECT_Perevody_Beta.exe') or (rel.startswith('modernization_source/') and rel.endswith(tuple('/'+n for n in files))):continue
                if beta and rel in ('Install.cmd','Install.ps1','ECT_Perevody_Setup.iss'):continue
                if rel.startswith('modernization_source/rebuild'):continue
                z.write(p,rel)
            z.write(root/exe,exe)
            for n,s in files.items():z.writestr('modernization_source/'+n,s)
            z.write(Path(__file__),'modernization_source/compat_211.py')
            if oauth is not None:z.writestr('_internal/google_oauth_client.json',oauth)
        temp.seek(0);archive=temp.read()
    newstub=patch_stub(stub,files['installer.ps1']);magic=b'ECTSET02' if oauth is not None else b'ECTSET01'
    footer=struct.pack(FOOTER,magic,len(newstub),len(archive),hashlib.sha256(archive).digest());dest.write_bytes(checksum(bytearray(newstub+archive+footer)))
    with zipfile.ZipFile(io.BytesIO(archive)) as z:assert z.testzip() is None and exe in z.namelist() and ('_internal/google_oauth_client.json' in z.namelist())==(oauth is not None)
    print(dest.name,dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest(),flush=True)

def main():
    assert sys.version_info[:2]==(3,12)
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--company',type=Path,required=True);p.add_argument('--wheels',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--smoke',action='store_true');args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True);args.work.mkdir(parents=True,exist_ok=True)
    stub,z=get_setup(args.base,OLD_SHA);_,company=get_setup(args.company,COMPANY_SHA);oauth=company.read('_internal/google_oauth_client.json');assert json.loads(oauth.decode('utf-8-sig'))['installed']['project_id']=='ect-perevody'
    root=args.work/'package';z.extractall(root);original=(root/'ECT_Perevody.exe').read_bytes();wheels_into(root,args.wheels)
    # Freeze reproducible, isolated runtime tests; generate the same corrected code for both channels.
    for beta in (False,True):
        files=channel_sources(root,beta);exe=root/('ECT_Perevody_Beta.exe' if beta else 'ECT_Perevody.exe');exe.write_bytes(repack_app(original,files,beta));
        if args.smoke:
            result=args.work/('beta-smoke.json' if beta else 'stable-smoke.json');result=result.resolve();r=subprocess.run([str(exe.resolve()),'--compat-check',str(result)],cwd=root,timeout=120)
            assert result.exists(),'Frozen program could not produce smoke result'; data=json.loads(result.read_text(encoding='utf-8'));print(json.dumps(data,ensure_ascii=False),flush=True);assert r.returncode==0 and data['ok'],data
            assert data['data_root']==('ECT_Perevody_Beta' if beta else 'ECT_Perevody') and data['drive_tag']==('ect-perevody-beta' if beta else 'ect-perevody')
        if beta:make_package(root,stub,files,oauth,True,args.output/f'ECT_Perevody_{VERSION}_Beta_Setup.exe')
        else:
            make_package(root,stub,files,None,False,args.output/f'ECT_Perevody_{VERSION}_Setup.exe')
            make_package(root,stub,files,oauth,False,args.output/f'ECT_Perevody_{VERSION}_Company_Setup.exe')
    print('All packages built.',flush=True)
if __name__=='__main__':main()
