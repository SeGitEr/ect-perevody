"""Phase 1 of 2.4.0 TEST; surgical modifications on verified 2.3.9 TEST."""
from pathlib import Path
HERE=Path(__file__).resolve().parent

def once(s,a,b):
    n=s.count(a)
    if n!=1:raise RuntimeError(f'anchor {a[:110]!r}: {n}')
    return s.replace(a,b,1)
def inc(n):return (HERE/n).read_text(encoding='utf-8')
def section(s,start,end,body):
    a=s.index(start);b=s.index(end,a+len(start));return s[:a]+body.rstrip()+'\n'+s[b:]

def patch_app(s):
    s=once(s,'from ect_drive import Drive,today,retention_cutoff,StorageFullError','from ect_drive import Drive,today,retention_cutoff,StorageFullError,UploadPaused')
    s=once(s,'class Recorder(old.Recorder):',inc('reliability.inc')+'\nclass Recorder(old.Recorder):')
    s=section(s,'    def _capture_video(self):','    def _mux(self):',inc('capture.inc'))
    s=once(s,'cmd=[str(ffmpeg),"-hide_banner","-loglevel","error","-y","-i",str(self.video_path)]','cmd=[str(ffmpeg),"-hide_banner","-loglevel","error","-n"]+capture_input(self.temp_dir)')
    s=once(s,'temp=self.final_path.with_name(self.final_path.stem+".partial.mp4")','temp=self.final_path.with_name(self.final_path.stem+"."+os.urandom(4).hex()+".partial.mp4")')
    s=once(s,'os.replace(temp,self.final_path);shutil.rmtree(self.temp_dir,ignore_errors=True)','validate_mp4(temp,ffmpeg);secure_publish(temp,self.final_path);shutil.rmtree(self.temp_dir,ignore_errors=True)')
    s=once(s,'and (p/"screen.avi").is_file() and (p/"screen.avi").stat().st_size>100','and video_sources(p) and not (p/"recovered.ok").exists()')
    s=once(s,'inputs=[folder/"screen.avi"]+[p for p in (folder/"mic.wav",folder/"system.wav") if p.is_file() and not p.is_symlink() and p.stat().st_size>100]\n    cmd=[str(ffmpeg),"-hide_banner","-loglevel","error","-n","-fflags","+genpts"]\n    for p in inputs:cmd.extend(["-i",str(p)])','inputs=[None]+[p for p in (folder/"mic.wav",folder/"system.wav") if p.is_file() and not p.is_symlink() and p.stat().st_size>100]\n    cmd=[str(ffmpeg),"-hide_banner","-loglevel","error","-n","-fflags","+genpts"]+capture_input(folder)\n    for p in inputs[1:]:cmd.extend(["-i",str(p)])')
    s=once(s,'"-movflags","+faststart",str(temp)])\n    r=subprocess.run','"-movflags","+faststart","-shortest",str(temp)])\n    r=subprocess.run')
    s=once(s,'[1:a][2:a]amix=inputs=2:duration=longest[a]","-map","0:v","-map","[a]","-c:a","aac"','[1:a][2:a]amix=inputs=2:duration=longest,apad[a]","-map","0:v","-map","[a]","-c:a","aac"')
    s=once(s,'elif len(inputs)==2:cmd.extend(["-map","0:v","-map","1:a","-c:a","aac"])','elif len(inputs)==2:cmd.extend(["-map","0:v","-map","1:a","-c:a","aac","-af","apad"])')
    s=once(s,'    if r.returncode or not temp.exists() or temp.stat().st_size<128:raise RuntimeError("Исходник повреждён или не удалось перекодировать. Исходники не удалены.")\n    os.replace(temp,final);return final',
           '''    if (r.returncode or not temp.exists() or temp.stat().st_size<128) and len(inputs)>1:
        # A hard shutdown may leave an invalid WAV header. Do not lose intact screen segments.
        temp.unlink(missing_ok=True)
        final=final.with_name(final.name.replace('_ЕЦТ_Переводы.mp4','_без_звука_ЕЦТ_Переводы.mp4'))
        temp=final.with_suffix('.partial.mp4')
        cmd=[str(ffmpeg),'-hide_banner','-loglevel','error','-n']+capture_input(folder)+['-map','0:v','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
        r=subprocess.run(cmd,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode or not temp.exists() or temp.stat().st_size<128:raise RuntimeError("Исходник повреждён или не удалось перекодировать. Исходники не удалены.")
    validate_mp4(temp,ffmpeg);secure_publish(temp,final)
    try:(folder/"recovered.ok").write_text("verified",encoding="ascii")
    except OSError:pass
    return final''')
    s=once(s,'self.active_upload=None;self.quota_data=None','self.active_upload=None;self.upload_cancel=None;self.recent_upload=None;self.quota_data=None')
    s=once(s,'        self.restore_record_target()\n    @Slot(object)','        QTimer.singleShot(1600,self.recovery_notice)\n        self.restore_record_target()\n    def recovery_notice(self):\n        if self.recorder or self.saving or self.recovering:return\n        try:count=len(recovery_candidates())\n        except OSError:return\n        if count:self.status.setText(f"Найдены незавершённые записи: {count}. Откройте восстановление.");self.recovery_btn.setToolTip(f"Восстановить незавершённые записи ({count})")\n    @Slot(object)')
    s=section(s,'    def show_uploads(self):','    def refresh_recovery(self):',inc('center.inc'))
    s=once(s,'        active=self.active_upload;self.active_upload=None','        active=self.active_upload;self.active_upload=None;self.upload_cancel=None\n        paused=isinstance(error,UploadPaused)')
    s=once(s,'                if error:\n                    kind="quota" if is_full else "network"','                if paused:self.pending_upload.pause(active,True)\n                elif error:\n                    kind="quota" if is_full else "network"')
    s=once(s,'                else:self.pending_upload.done(active);self.quota_next=0','                else:\n                    self.recent_upload=Path(active["path"]).name;self.pending_upload.done(active);self.quota_next=0\n                    if not self.recorder and not self.saving:self.tray.showMessage("ЕЦТ Переводы","Видео загружено в Google Drive.",QSystemTrayIcon.MessageIcon.Information,3000)')
    s=once(s,'        self.refresh_cloud()\n        if error:\n            if active:','        self.refresh_cloud()\n        if paused:\n            self.cloud_status_update("Загрузка приостановлена. Локальная запись сохранена.")\n            QTimer.singleShot(100,self.cloud_tick);return\n        if error:\n            if active:')
    s=once(s,'            self.active_upload=item\n            self._upload_sample=None','            self.active_upload=item;self.upload_cancel=threading.Event();cancel=self.upload_cancel\n            self._upload_sample=None')
    s=once(s,'            self.work(lambda:self.drive.upload(item["path"],item["date"],self.bridge.progress.emit,auto_share,self.bridge.quota.emit),self.uploaded);return','''            def transfer():
                if cancel.is_set():raise UploadPaused('Пауза')
                self.bridge.progress.emit('Проверка MP4 перед загрузкой…')
                validate_mp4(item['path'])
                return self.drive.upload(item['path'],item['date'],self.bridge.progress.emit,auto_share,self.bridge.quota.emit,cancel=cancel)
            self.work(transfer,self.uploaded);return''')
    s=once(s,'if last and now-last[0]>=.1 and done>=last[1]:suffix=" · "+self.format_bytes((done-last[1])/(now-last[0]))+"/с"','''if last and now-last[0]>=.1 and done>last[1]:
                        rate=(done-last[1])/(now-last[0]);left=max(0,int((int(size[2])*1024-done)/rate))
                        suffix=" · "+self.format_bytes(rate)+f"/с · около {left//60}:{left%60:02d}"''')
    s=once(s,'        if not self.refresh_disk():\n            QMessageBox.warning(self,"Мало места","Недостаточно свободного места для записи. Освободите место или измените папку записей.");return','''        issue=preflight(self.config,old.ROOT,Path(sys._MEIPASS)/'ffmpeg.exe')
        if issue:
            self.status.setText(issue);QMessageBox.warning(self,'Проверка готовности',issue);return
        if not self.refresh_disk():
            QMessageBox.warning(self,"Мало места","Недостаточно свободного места для записи. Освободите место или измените папку записей.");return''')
    s=once(s,'            if free<100_000_000 and self.recorder and not self.saving:','            if free<250_000_000 and self.recorder and not self.saving:')
    s=once(s,'            return free>=100_000_000','            return free>=250_000_000')
    s=once(s,'self.disk_timer.start(10000)','self.disk_timer.start(5000)')
    s=once(s,'        if self.update_busy:return\n        if not manual and not startup','        if self.update_busy or self.recorder or self.saving or self.starting:return\n        if not manual and not startup')
    s=once(s,'        if self.update_busy:return\n        self.update_busy=True;self.update_btn.setEnabled(False);self.update_cancel','        if self.update_busy or self.recorder or self.saving or self.starting:return\n        self.update_busy=True;self.update_btn.setEnabled(False);self.update_cancel')
    s=once(s,'animations=True,low_mode=False,panel_vertical=False','animations=(os.cpu_count() or 2)>2,low_mode=(os.cpu_count() or 2)<=2,panel_vertical=False')
    s=once(s,'        report.setPlainText("\\n".join(lines))\n        row=QHBoxLayout();check=QPushButton("Проверить связь");row.addWidget(check);copy=QPushButton("Копировать отчёт");row.addWidget(copy);layout.addLayout(row)',
           '''        issue=preflight(self.config,old.ROOT,Path(sys._MEIPASS)/"ffmpeg.exe")
        lines.append("Проверка локального сохранения: "+(issue or "готово"))
        lines.append("Профиль: "+str(self.config.get("profile","")))
        lines.append("Экономичный интерфейс: "+("да" if self.config.get("low_mode") else "нет"))
        lines.append("Сегменты восстановления: "+str(SEGMENT_SECONDS)+" с")
        try:lines.append("Мониторы: "+str(len(recording_displays())))
        except Exception:lines.append("Мониторы: не удалось проверить")
        report.setPlainText("\\n".join(lines))
        row=QHBoxLayout();check=QPushButton("Проверить связь");row.addWidget(check);copy=QPushButton("Копировать отчёт");row.addWidget(copy);save=QPushButton("Сохранить TXT");row.addWidget(save);layout.addLayout(row)
        def save_report():
            path,_=QFileDialog.getSaveFileName(dlg,"Сохранить диагностический отчёт","ECT-diagnostic.txt","TXT (*.txt)")
            if path:
                try:Path(path).write_text(report.toPlainText(),encoding="utf-8-sig")
                except OSError:QMessageBox.warning(dlg,"Диагностика","Не удалось сохранить отчёт.")
        save.clicked.connect(save_report)''')
    # The former runtime probe expected the old manifest at the time of 2.3.9 build.
    s=s.replace('assert package["version"]=="2.3.8"','assert updater.version(package["version"])>=(2,3,8)')
    s=once(s,'    if len(sys.argv)>2 and sys.argv[1]=="--picker-network-check"','    if len(sys.argv)>2 and sys.argv[1]=="--phase1-check":return phase1_check(sys.argv[2])\n    if len(sys.argv)>2 and sys.argv[1]=="--picker-network-check"')
    s=once(s,'\ndef run():\n','\n'+inc('runtime.inc')+'\ndef run():\n')
    compile(s,'aurora.py','exec');return s

def patch_drive(s):
    s=once(s,'class StorageFullError(RuntimeError):','class UploadPaused(RuntimeError):pass\n\nclass StorageFullError(RuntimeError):')
    s=once(s,'def upload(self,path,date,progress,auto_share=True,quota_changed=lambda _:None):','def upload(self,path,date,progress,auto_share=True,quota_changed=lambda _:None,cancel=None):')
    s=once(s,'        stage="Проверка локального файла"\n        try:','''        def check_cancel():
            if cancel is not None and cancel.is_set():raise UploadPaused('Загрузка приостановлена.')
        stage="Проверка локального файла"
        try:
            check_cancel()''')
    s=once(s,'                            if status!=308:raise RuntimeError("Google не подтвердил загрузку.")','                            check_cancel()\n                            if status!=308:raise RuntimeError("Google не подтвердил загрузку.")')
    s=once(s,'            if isinstance(e,StorageFullError):raise','            if isinstance(e,(StorageFullError,UploadPaused)):raise')
    compile(s,'drive.py','exec');return s

def patch_queue(s):
    s=section(s,'    def available(self,','    def done(self,',inc('queue.inc'));compile(s,'upload_queue.py','exec');return s

def patch_updater(s):return once(s,'VERSION="2.3.9"','VERSION="2.4.0"')
def patch_setup(s):return once(s,'const string Version="2.3.9"','const string Version="2.4.0"')
