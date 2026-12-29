"""Promote 2.4.2 features onto the existing production identities."""
import argparse,sys,io,hashlib,struct,tempfile,zipfile,subprocess,re,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'compact221'))
from pack import replace_app,get_setup,checksum,FOOTER
VERSION='2.4.2'
EXE='ECT_Perevody.exe'
OAUTH='_internal/google_oauth_client.json'
NOTES=('Новая студия записи и боковая навигация.','Единая библиотека, обрезка видео и редактор скриншотов.','Умный блокнот и временные метки.','Настройки видимости мини-панели, восстановление записи и управление очередью загрузок.')
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--csc',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    _,pub=get_setup(a.inputs/'ECT_Perevody_2.3.9_Setup.exe','bec651e9f93b9a669eb3f624c99767f369ba6285535cd532e363102a42adcd2c')
    _,company=get_setup(a.inputs/'ECT_Perevody_2.3.9_Company_Setup.exe','950ef86c6b3654c3204adbaa8e15b35456835630a88bb46a942ee2dcbfc7c3a9')
    _,beta=get_setup(a.inputs/'ECT_Perevody_2.4.2_Beta_Setup.exe','e0f4021cb079871ca1fc8514f5ca472290b4e469476be58fc97dc75a869cd215')
    assert OAUTH not in pub.namelist() and OAUTH in company.namelist()
    # Use the approved TEST source directly, with the established production wrapper.
    import ast
    def read(z,n):return z.read('modernization_source/'+n).decode('utf-8-sig').replace('\r\n','\n')
    stable=read(pub,'aurora.py')
    src={n:read(beta,n) for n in ('aurora.py','drive.py','upload_queue.py','themes.py')}
    s=src['aurora.py']
    pairs=[
        ('VERSION=updater.VERSION+" TEST · Aurora Flow"','VERSION=updater.VERSION+" · Aurora Flow"'),
        ('ЕЦТ Переводы [ТЕСТ]','ЕЦТ Переводы'),
        ('+" TEST · "+name','+" · "+name'),
        ('name="ECT_Perevody_Beta"','name="ECT_Perevody"'),
        ('ECT-Perevody-Aurora-Beta','ECT-Perevody-Aurora'),
        ('"ЕЦТ "+updater.VERSION+" TEST"','"ЕЦТ "+updater.VERSION'),
        ('drive_auto_share=False,overlay_opacity','drive_auto_share=True,overlay_opacity'),
        ('update_skip="",update_snooze=0,','update_skip="",update_snooze=0,last_whats_new_version="",'),
        ('"update_skip","update_snooze","profile"','"update_skip","update_snooze","last_whats_new_version","profile"'),
        ('Автоочистка TEST:', 'Автоочистка Drive:'),
        ('Загружаем записи основной и тестовой версий…','Загружаем облачные записи…'),
        ('Google Drive подключён · основные и тестовые видео','Google Drive подключён · облачные записи'),
        ('channel.addItems(["Все записи","Основная версия","TEST"])','channel.addItems(["Все записи","Основная версия"])'),
        ('match={"Основная версия":"Основная","TEST":"TEST"}.get(channel.currentText())','match={"Основная версия":"Основная"}.get(channel.currentText())'),
        ('f.get("channel","TEST")','f.get("channel","Основная")'),
        ('("["+f.get("channel","Основная")+"] ")+f.get("name",f["id"])','f.get("name",f["id"])'),
        ('"[TEST] "+result["name"]','result["name"]'),
        ('channel.setCurrentIndex(1);assert listing.count()==1 and listing.currentItem().data(Qt.ItemDataRole.UserRole)=="stable-fixture"','channel.setCurrentIndex(1);assert listing.count()==2;listing.setCurrentRow(1);assert listing.currentItem().data(Qt.ItemDataRole.UserRole)=="stable-fixture"'),
        ('{"id":"beta-fixture","name":"Beta.mp4","channel":"TEST"}','{"id":"other-fixture","name":"Other.mp4","channel":"Основная"}'),
        ('Официальная страница GitHub. Для тестовой сборки выбирайте TEST.','Официальная страница стабильного релиза GitHub.'),
        ('target="https://github.com/SeGitEr/ect-perevody/releases"','target="https://github.com/SeGitEr/ect-perevody/releases/latest"'),
        ('QApplication(["picker-network-check","-platform","offscreen"])','QApplication(["picker-network-check"])'),
        ('assert len(raw)<32768 and json.loads(raw)["channel"]=="beta"','assert len(raw)<32768'),
        ('assert updater.version(package["version"])>=(2,3,8)','assert updater.parse_manifest(package,current="0.0.0") and updater.version(package["version"])>=(2,3,9)'),
        ('[TEST] cloud-fixture.mp4','cloud-fixture.mp4'),
        ('[TEST] 2026-12-28','2026-12-28')]
    for a0,b0 in pairs:s=s.replace(a0,b0)
    assert 'last_whats_new_version=""' in s and '"last_whats_new_version","profile"' in s
    # Carry the stable notice and its startup hook from the existing stable source.
    old_tree=ast.parse(stable)
    notice_names={'_whats_new_version','_whats_new_needed','show_whats_new','notice_check'}
    notice=[ast.get_source_segment(stable,n) for n in old_tree.body if isinstance(n,ast.FunctionDef) and n.name in notice_names]
    assert len(notice)==4
    s=s.replace('\ndef run():\n','\n_WHATS_NEW_LINES = '+repr(NOTES)+'\n'+'\n\n'.join(notice)+'\n\ndef run():\n    if len(sys.argv)>2 and sys.argv[1]=="--notice-check":return notice_check(sys.argv[2])\n',1)
    old_run=next(n for n in old_tree.body if isinstance(n,ast.FunctionDef) and n.name=='run')
    new_run=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='run')
    lines=s.splitlines(keepends=True)
    startup=next(i for i in range(new_run.lineno-1,new_run.end_lineno) if 'window=Main();shutdown=SetupShutdown(window);window.show()' in lines[i])
    stable_lines=stable.splitlines()
    stable_start=next(i for i in range(old_run.lineno-1,old_run.end_lineno) if 'window=Main();shutdown=SetupShutdown(window);window.show()' in stable_lines[i])
    lines[startup:new_run.end_lineno]=['\n'.join(stable_lines[stable_start:old_run.end_lineno])+'\n']
    s=''.join(lines)
    if '"support_copy":True' not in s:
        probe_start=stable.index('dlg=make_support_dialog(window);dlg.show();app.processEvents()')
        probe_end=stable.index('dlg.close();dlg.deleteLater()',probe_start)+len('dlg.close();dlg.deleteLater()')
        snippet=stable[probe_start:probe_end]
        s,n=re.subn(r'dlg=make_support_dialog\(window\);assert dlg.findChild\(QLineEdit,"supportAccount"\).text\(\)==SUPPORT_ACCOUNT;dlg.deleteLater\(\)',lambda _:snippet,s);assert n==1
        s=s.replace('"support_visible":True,"compact_no_scroll":True','"support_visible":True,"support_copy":True,"compact_no_scroll":True')
    assert 'ЕЦТ Переводы [ТЕСТ]' not in s and 'name="ECT_Perevody"' in s and 'ECT_Perevody_Beta' not in s
    src['aurora.py']=s
    d=src['drive.py'].replace('TAG="ect-perevody-beta"','TAG="ect-perevody"').replace('LIBRARY_TAGS=("ect-perevody","ect-perevody-beta")','LIBRARY_TAGS=(TAG,)').replace('ЕЦТ Переводы — ТЕСТОВЫЕ записи','ЕЦТ Переводы — Записи').replace('channel="TEST" if tag==TAG else "Основная"','channel="Основная"').replace('Операция разрешена только для тестовой записи.','Операция разрешена только для записи основной версии.')
    assert 'ect-perevody-beta' not in d and 'TAG="ect-perevody"' in d
    src['drive.py']=d
    src['updater.py']=read(pub,'updater.py').replace('VERSION="2.3.9"','VERSION="2.4.2"')
    assert 'MANIFEST=BASE+"update.json"' in src['updater.py'] and 'beta-update.json' not in src['updater.py']
    cs=pub.read('modernization_source/native_setup.cs').decode('utf-8-sig');assert 'const string Version="2.3.9"' in cs and 'WriteUpgradeNotice' in cs
    cs=cs.replace('const string Version="2.3.9"','const string Version="2.4.2"')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        for n,s in src.items():compile(s,n,'exec');(td/n).write_text(s,encoding='utf-8')
        for test in ('quota214/test_fixes.py','network216/test_network.py','beta235/test_monitors.py','beta236/test_displays.py','beta237/test_desktop.py','beta238/test_persistence.py','beta240/test_phase1.py','beta241/test_phase2.py','beta242/test_journal.py','release234/test_library.py'):
            subprocess.run([sys.executable,str(ROOT/test),str(td)],check=True)
        transport=(ROOT/'release239/test_update_transport.py').read_text(encoding='utf-8').replace('2.3.10','2.4.3')
        (td/'transport.py').write_text(transport,encoding='utf-8');subprocess.run([sys.executable,str(td/'transport.py'),str(td)],check=True)
        app=replace_app(pub.read(EXE),src);icon=td/'ECT.ico';icon.write_bytes(pub.read('_internal/ECT.ico'));stub=td/'stub.exe';(td/'Setup.cs').write_text(cs,encoding='utf-8')
        subprocess.run([a.csc,'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001','/out:'+str(stub),'/win32icon:'+str(icon),'/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll','/reference:System.IO.Compression.dll','/reference:System.Web.Extensions.dll','/reference:Microsoft.CSharp.dll',str(td/'Setup.cs')],check=True)
        for corporate,base in ((False,pub),(True,company)):
            with tempfile.TemporaryFile() as temp:
                with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
                    for entry in base.infolist():
                        name=entry.filename
                        if name==EXE:w.writestr(name,app)
                        elif name.startswith('modernization_source/') and name.split('/')[-1] in src and name.count('/')==1:w.writestr(name,src[name.split('/')[-1]])
                        elif name=='modernization_source/native_setup.cs':w.writestr(name,cs)
                        elif name=='README.txt':w.writestr(name,('ЕЦТ Переводы 2.4.2 — рабочая версия Windows 10/11 x64.\nУстановите поверх предыдущей версии. Записи и пользовательские данные сохраняются.\n').encode('utf-8-sig'))
                        else:w.writestr(name,base.read(name))
                temp.seek(0);archive=temp.read()
            with zipfile.ZipFile(io.BytesIO(archive)) as verify:
                assert verify.testzip() is None and (OAUTH in verify.namelist())==corporate and 'ECT_Perevody_Beta.exe' not in verify.namelist()
                if corporate:assert verify.read(OAUTH)==company.read(OAUTH)
            b=stub.read_bytes();assert 1024<len(b)<4194304
            footer=struct.pack(FOOTER,b'ECTSET02' if corporate else b'ECTSET01',len(b),len(archive),hashlib.sha256(archive).digest());path=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe';path.write_bytes(checksum(bytearray(b+archive+footer)));print(path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
    # Test the actual 2.3.9 production updater against the new package.
    import types
    m=types.ModuleType('legacy_updater');exec(pub.read('modernization_source/updater.py'),m.__dict__)
    def info(corporate):
        f=a.out/f'ECT_Perevody_{VERSION}_{"Company_" if corporate else ""}Setup.exe'
        return dict(version=VERSION,url=f'https://github.com/SeGitEr/ect-perevody/releases/download/v{VERSION}/{f.name}',sha256=hashlib.sha256(f.read_bytes()).hexdigest(),size=f.stat().st_size)
    data=info(False);m.verify_package(a.out/'ECT_Perevody_2.4.2_Setup.exe',m.parse_manifest(data));data.update(notes=' '.join(NOTES),employee_download=info(True))
    (a.out/'update.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
