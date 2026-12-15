import json, os, subprocess, sys, tempfile
from pathlib import Path

def main():
    root=Path(sys.argv[1]).resolve(); outputs=[]
    for variant in ('Setup','Company_Setup','Beta_Setup'):
        setup=root/f'ECT_Perevody_2.1.2_{variant}.exe'
        # Invoke the actual PE wrapper (not its extracted application). All install
        # operations share the code used by the graphical setup.
        with tempfile.TemporaryDirectory(prefix='ECT-Windows-CI-') as tmp:
            tmp=Path(tmp);target=tmp/'Каталог установки';report=tmp/'report.txt';cmd=[str(setup),'--ci-install',str(target),str(report)]
            r=subprocess.run(cmd,timeout=420);assert report.exists(), (variant,r.returncode)
            result=report.read_text(encoding='utf-8-sig');assert r.returncode==0 and result.startswith('OK'),(variant,result)
            beta=variant.startswith('Beta');app=target/('ECT_Perevody_Beta.exe' if beta else 'ECT_Perevody.exe');assert app.exists() and (target/'Uninstall.exe').exists()
            assert (target/'_internal'/'google_oauth_client.json').is_file()==(variant!='Setup')
            probe=tmp/'runtime.json';r=subprocess.run([str(app),'--compat-check',str(probe)],timeout=180);assert probe.exists();data=json.loads(probe.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data
            assert data['numpy']=='2.2.6' and data['opencv']=='4.12.0' and data['data_root']==('ECT_Perevody_Beta' if beta else 'ECT_Perevody')
            outputs.append({'variant':variant,'installer':'OK','runtime':data});print(variant,'actual installer extraction & runtime OK',flush=True)
    (root/'installer-test.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
