import json,subprocess,sys,tempfile,re,shutil
from pathlib import Path
setup=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='ECT-Windows-CI-') as tmp:
    tmp=Path(tmp);target=tmp/'Каталог установки';report=tmp/'report.txt';r=subprocess.run([str(setup),'--ci-install',str(target),str(report)],timeout=420);assert report.exists(),r.returncode;message=report.read_text(encoding='utf-8-sig')
    if r.returncode:
        match=re.search(r"[A-Za-z]:[^\r\n]*ECT-compat-[a-f0-9]+\.json",message)
        if match and Path(match[0]).exists():print(Path(match[0]).read_text(encoding='utf-8-sig'),flush=True)
    assert r.returncode==0 and message.startswith('OK'),message
    exe=target/'ECT_Perevody_Beta.exe';assert exe.exists() and (target/'_internal'/'google_oauth_client.json').exists();probe=tmp/'runtime.json';r=subprocess.run([str(exe),'--compat-check',str(probe)],timeout=180);assert probe.exists();data=json.loads(probe.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert data['data_root']=='ECT_Perevody_Beta' and data['drive_tag']=='ect-perevody-beta' and 'testing/beta-update.json' in data['manifest'];print(json.dumps(data,ensure_ascii=True),flush=True)
    footer=tmp/'footer.json';r=subprocess.run([str(exe),'--footer-check',str(footer)],timeout=180);assert footer.exists(),r.returncode;data=json.loads(footer.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert len(data['scroll_footer_cases'])==18 and data["support_visible"];print(json.dumps(data,ensure_ascii=True),flush=True)
    net=tmp/'network.json';r=subprocess.run([str(exe),'--network-check',str(net)],timeout=240);assert r.returncode==0 and net.exists(),r.returncode;data=json.loads(net.read_text(encoding='utf-8'));print(json.dumps(data,ensure_ascii=True),flush=True);assert data['Drive WinHTTP'].get('http') in (401,403) and data['OAuth WinHTTP'].get('http') in (400,401,403,404,405),data
    studio=tmp/'studio.json';r=subprocess.run([str(exe),'--studio-check',str(studio)],timeout=180);assert studio.exists(),r.returncode;data=json.loads(studio.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert all(data.get(k) for k in ("drive_cta","snapshot_png","snapshot_area","snapshot_cancel","render_modes","festive","library_filter"));assert len(data["themes"])==6 and data['audio_toggle'] and data['duplicate_toggle'] and all(data[k] for k in ("compact_no_scroll","audio_rings","folder_picker","reserve_mode","panel_orientation"));print(json.dumps(data,ensure_ascii=True),flush=True)
    for name in ('compact-preview.png','neon-preview.png','christmas-preview.png','emerald-preview.png'):
        preview=tmp/name;assert preview.exists();shutil.copyfile(preview,setup.parent/name)
    update=tmp/'update-ui.json';r=subprocess.run([str(exe),'--update-ui-check',str(update)],timeout=180);assert update.exists(),r.returncode;data=json.loads(update.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert all(data.get(k) for k in ('startup_check_ignores_old_snooze','later','same_session_no_duplicate','download_action'));print(json.dumps(data,ensure_ascii=True),flush=True)

    monitor=tmp/'monitor.json';r=subprocess.run([str(exe),'--monitor-check',str(monitor)],timeout=180);assert monitor.exists(),r.returncode;data=json.loads(monitor.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data;assert all(data.get(k) for k in ('native_preview','unmatched_monitor_fallback','second_monitor_selection','desktop_area_no_chooser','cross_monitor_selection','negative_origin','mixed_scaling'));print(json.dumps(data,ensure_ascii=True),flush=True)

    # Separate executable processes prove persistence after actual restart.
    for mode in ("--region-check-write","--region-check-read","--region-check-full","--region-check-read-full"):
        report=tmp/(mode[2:]+".json")
        r=subprocess.run([str(exe),mode,str(report)],timeout=180)
        assert report.exists(),(mode,r.returncode);data=json.loads(report.read_text(encoding="utf-8"))
        assert r.returncode==0 and data["ok"],data
        print(json.dumps(data,ensure_ascii=True),flush=True)


    probe=tmp/'picker-network.json';r=subprocess.run([str(exe),'--picker-network-check',str(probe)],timeout=240);assert probe.exists(),r.returncode
    data=json.loads(probe.read_text(encoding='utf-8'));assert r.returncode==0 and data['ok'],data
    assert len(data['theme_system_pairs'])==12 and all(data.get(k) for k in ('file_filter','cancel_no_queue','accepted_original_path','browser_fallback','winhttp_verified_manifest','winhttp_verified_asset')),data
    print(json.dumps(data,ensure_ascii=True),flush=True)
    for name in ("picker-dark.png","picker-light.png"):
        assert (tmp/name).exists();shutil.copyfile(tmp/name,setup.parent/name)
