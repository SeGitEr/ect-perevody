import json,subprocess,sys,tempfile
from pathlib import Path
setup=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='ECT-Windows-CI-') as tmp:
    tmp=Path(tmp);target=tmp/'Каталог установки';report=tmp/'report.txt';r=subprocess.run([str(setup),'--ci-install',str(target),str(report)],timeout=420);assert report.exists(),r.returncode;assert r.returncode==0 and report.read_text(encoding='utf-8-sig').startswith('OK'),report.read_text(encoding='utf-8-sig')
    exe=target/'ECT_Perevody_Beta.exe';assert exe.exists() and (target/'_internal'/'google_oauth_client.json').exists();probe=tmp/'runtime.json';r=subprocess.run([str(exe),'--compat-check',str(probe)],timeout=180);assert probe.exists();data=json.loads(probe.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert data['data_root']=='ECT_Perevody_Beta' and data['drive_tag']=='ect-perevody-beta' and 'testing/beta-update.json' in data['manifest'];print(json.dumps(data,ensure_ascii=False),flush=True)
    footer=tmp/'footer.json';r=subprocess.run([str(exe),'--footer-check',str(footer)],timeout=180);assert footer.exists(),r.returncode;data=json.loads(footer.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert len(data['scroll_footer_cases'])==9 and data['support_hidden'];print(json.dumps(data,ensure_ascii=False),flush=True)
