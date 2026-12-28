"""Generate TEST-only manifest using the actual previously installed updater."""
import sys,hashlib,json,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"compact221"))
from pack import get_setup
from build_beta import EXPECTED
old,new,dest=map(Path,sys.argv[1:4])
_,z=get_setup(old,EXPECTED)
module=types.ModuleType("prior_updater")
exec(compile(z.read("modernization_source/updater.py").decode("utf-8-sig"),"updater.py","exec"),module.__dict__)
assert module.VERSION=="2.4.0"
manifest={
 "version":"2.4.1","channel":"beta",
 "notes":"TEST: переработанное главное окно, единая библиотека локальных и облачных видео, обрезка локального MP4, редактор скриншотов и кнопка проверки готовности. Остальные функции большого ТЗ — в разработке.",
 "url":"https://github.com/SeGitEr/ect-perevody/releases/download/v2.4.1-beta/ECT_Perevody_2.4.1_Beta_Setup.exe",
 "sha256":hashlib.sha256(new.read_bytes()).hexdigest(),"size":new.stat().st_size
}
candidate=module.parse_manifest(manifest)
assert candidate["version"]=="2.4.1";module.verify_package(new,candidate)
dest.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("2.4.0 TEST updater accepts 2.4.1 installer")
