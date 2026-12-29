import subprocess,sys,tempfile,json,shutil
from pathlib import Path
setup=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix="ECT-phase2-installer-") as td:
    tmp=Path(td);target=tmp/"TEST";report=tmp/"setup.txt"
    r=subprocess.run([str(setup),"--ci-install",str(target),str(report)],timeout=420)
    assert r.returncode==0 and report.exists() and report.read_text(encoding="utf-8-sig").startswith("OK"),report.read_text(encoding="utf-8-sig") if report.exists() else r.returncode
    exe=target/"ECT_Perevody_Beta.exe"
    for phase,keys in (("phase1",("segment_recovery","queue_persistence","preflight","no_overwrite")),("phase2",("workspace","unified_library","trim","annotation")),("studio-layout",("layout_cases","journal","panel_guard")),("montage",("hidden_default","password","montage","editor_preview","transcript_formats"))):
        output=tmp/(phase+".json");r=subprocess.run([str(exe),"--"+phase+"-check",str(output)],timeout=240)
        assert output.exists(),r.returncode
        data=json.loads(output.read_text(encoding="utf-8"));print(data,flush=True)
        assert r.returncode==0 and data["ok"] and all(data[k] for k in keys),data
    for name in ("workspace-preview.png","editor-preview.png","studio-light.png","studio-neon.png","montage-light.png","montage-neon.png"):shutil.copyfile(tmp/name,setup.parent/name)
    print("PHASE2_WINDOWS_OK",flush=True)
