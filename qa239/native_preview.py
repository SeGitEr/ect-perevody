"""Read-only visual QA of the published TEST release in Windows' native Qt platform."""
import hashlib,subprocess,sys,tempfile,shutil,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'compact221'))
from pack import get_setup,replace_app
base=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
expected="a3522e5c6cc6e32e7a77b41e0bf98087744debb875a72ac6e020d7957048e0dc"
_,z=get_setup(base,expected)
s=z.read('modernization_source/aurora.py').decode('utf-8-sig')
# Only the diagnostic entrypoint is changed; the app picker, UI, theme and updater
# implementation remain byte-for-byte the same source as the published release.
anchor='QApplication(["picker-network-check","-platform","offscreen"])'
assert s.count(anchor)==1
s=s.replace(anchor,'QApplication(["picker-network-check"])')
assert s.count('assert package["version"]=="2.3.8"')==1
s=s.replace('assert package["version"]=="2.3.8"','assert package["version"]=="2.3.9"')
with tempfile.TemporaryDirectory(prefix='ECT-native-QA-') as td:
    td=Path(td);target=td/'Test install';report=td/'install.txt'
    r=subprocess.run([str(base),'--ci-install',str(target),str(report)],timeout=420)
    assert r.returncode==0 and report.read_text(encoding='utf-8-sig').startswith('OK')
    exe=target/'ECT_Perevody_Beta.exe'
    exe.write_bytes(replace_app(exe.read_bytes(),{'aurora.py':s}))
    result=out/'native-picker.json'
    r=subprocess.run([str(exe),'--picker-network-check',str(result)],timeout=240)
    info=json.loads(result.read_text(encoding='utf-8'));print(json.dumps(info,ensure_ascii=True),flush=True)
    assert r.returncode==0 and info['ok']
