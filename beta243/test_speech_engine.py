"""Optional network smoke test using only synthetic audio; no user recording."""
import subprocess,sys,tempfile,json
from pathlib import Path
setup=Path(sys.argv[1]).resolve();report=setup.parent/"optional-engine-test.json"
try:
    with tempfile.TemporaryDirectory(prefix="ECT-speech-ci-") as td:
        tmp=Path(td);target=tmp/"TEST";install=tmp/"setup.txt"
        subprocess.run([str(setup),"--ci-install",str(target),str(install)],timeout=420,check=True)
        wav=tmp/"fixture.wav"
        command="Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile($args[0]); $s.Speak('Hello this is a test of the recording application.'); $s.Dispose()"
        script=tmp/"speak.ps1";script.write_text(command,encoding="utf-8")
        subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-ExecutionPolicy","Bypass","-File",str(script),str(wav)],timeout=60,check=True)
        assert wav.is_file()
        r=subprocess.run([str(target/"ECT_Perevody_Beta.exe"),"--speech-engine-check",str(report),str(wav)],timeout=480)
        assert report.exists(),r.returncode
        data=json.loads(report.read_text(encoding="utf-8"));print(data,flush=True)
        assert r.returncode==0 and data["ok"],data
except Exception as exc:
    if not report.exists():report.write_text(json.dumps({"ok":False,"error":str(exc)}),encoding="utf-8")
    raise
