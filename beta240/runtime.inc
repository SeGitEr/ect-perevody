def phase1_check(path):
    import tempfile,traceback
    result={'ok':False}
    try:
        ffmpeg=Path(sys._MEIPASS)/'ffmpeg.exe'
        with tempfile.TemporaryDirectory(prefix='ECT-phase1-') as td:
            root=Path(td);raw=root/'raw';raw.mkdir();output=root/'output';output.mkdir()
            for i in range(2):
                file=raw/f'screen-{i:06d}.avi'
                r=subprocess.run([str(ffmpeg),'-v','error','-f','lavfi','-i','color=c=blue:s=160x90:r=10:d=1','-c:v','mpeg4','-vtag','XVID',str(file)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                assert r.returncode==0,r.stderr.decode('utf-8','replace')
            (raw/'screen.partial.avi').write_bytes(b'broken'*100)
            assert len(video_sources(raw))==2
            out=recover_recording(raw,output);assert out.exists() and (raw/'screen-000000.avi').exists() and (raw/'screen.partial.avi').exists()
            validate_mp4(out,ffmpeg)
            r=subprocess.run([str(ffmpeg),'-v','error','-i',str(out),'-map','0:v:0','-f','framemd5','-'],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));assert r.returncode==0 and len([l for l in r.stdout.splitlines() if not l.startswith(b'#')])==20
            result['segment_recovery']=True
            q=UploadQueue(root/'queue.json');item=q.add(out,'2020-01-01',True);assert q.available(True,'2026-01-01') is item
            q.pause(item);q=UploadQueue(q.path);assert q.available(True) is None;q.pause(q.items[0],False);assert q.available(True)
            result['queue_persistence']=True
            assert preflight({'folder':output},root,ffmpeg) is None
            assert preflight({'folder':out},root,ffmpeg)
            result['preflight']=True
            try:secure_publish(out,raw/'screen-000000.avi')
            except OSError:pass
            else:raise AssertionError('Overwrite was allowed')
            assert out.exists();result['no_overwrite']=True
            result['ok']=True
    except Exception:result['error']=traceback.format_exc()
    Path(path).write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
    return 0 if result['ok'] else 1
