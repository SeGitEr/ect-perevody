import subprocess,sys,tempfile,json
from pathlib import Path
setup=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='ECT-phase1-installer-') as td:
    tmp=Path(td);target=tmp/'TEST';report=tmp/'setup.txt'
    r=subprocess.run([str(setup),'--ci-install',str(target),str(report)],timeout=420)
    assert r.returncode==0 and report.exists() and report.read_text(encoding='utf-8-sig').startswith('OK'),report.read_text(encoding='utf-8-sig') if report.exists() else r.returncode
    exe=target/'ECT_Perevody_Beta.exe';assert exe.is_file()
    r=subprocess.run([str(exe),'--phase1-check',str(tmp/'phase1.json')],timeout=240)
    data=json.loads((tmp/'phase1.json').read_text(encoding='utf-8'));print(data,flush=True)
    assert r.returncode==0 and data['ok'] and all(data[k] for k in ('segment_recovery','queue_persistence','preflight','no_overwrite'))
    print('PHASE1_WINDOWS_OK',flush=True)
