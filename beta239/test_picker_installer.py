import json,subprocess,sys,tempfile,shutil
from pathlib import Path
setup=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='ECT-picker-CI-') as td:
    tmp=Path(td);target=tmp/'Test install';report=tmp/'report.txt'
    r=subprocess.run([str(setup),'--ci-install',str(target),str(report)],timeout=420)
    assert r.returncode==0 and report.exists() and report.read_text(encoding='utf-8-sig').startswith('OK')
    exe=target/'ECT_Perevody_Beta.exe'
    probe=tmp/'picker-network.json';r=subprocess.run([str(exe),'--picker-network-check',str(probe)],timeout=240);assert probe.exists(),r.returncode
    data=json.loads(probe.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data
    assert len(data['theme_system_pairs'])==12 and all(data.get(k) for k in ('file_filter','cancel_no_queue','accepted_original_path','browser_fallback','winhttp_verified_manifest','winhttp_verified_asset')),data
    print(json.dumps(data,ensure_ascii=True),flush=True)
    for name in ("picker-dark.png","picker-light.png"):
        assert (tmp/name).exists();shutil.copyfile(tmp/name,setup.parent/name)
