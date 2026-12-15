"""Google storage quota and non-modal upload notifications in isolated TEST 2.1.4."""
def once(s,old,new):
    assert s.count(old)==1,(old[:100],s.count(old));return s.replace(old,new,1)

def drive(s):
    s=once(s,'        self.status=status\n','        self.status=status;self.reason=reason\n')
    s=once(s,'def request(url,method="GET",data=None,headers=None):','''class StorageFullError(RuntimeError):
    def __init__(self,message="Недостаточно места в Google Drive.",quota=None):
        super().__init__(message);self.quota=quota

def quota_summary(raw):
    """Google omits limit for unlimited storage; never infer 0 from missing values."""
    if not isinstance(raw,dict):raw={}
    def number(key):
        try:
            value=raw.get(key)
            if isinstance(value,bool) or value is None:return None
            n=int(value)
            return n if n>=0 else None
        except (ValueError,TypeError,OverflowError):return None
    limit,usage,trash=number("limit"),number("usage"),number("usageInDriveTrash")
    return dict(limit=limit,usage=usage,trash=trash,free=max(0,limit-usage) if limit is not None and usage is not None else None)

def request(url,method="GET",data=None,headers=None):''')
    s=once(s,'    def list(self,query):','''    def storage_quota(self):
        # drive.file already permits about.get; only storage metadata is requested.
        result=self.json_call(API+"/about?fields=storageQuota(limit,usage,usageInDriveTrash)")
        raw=result.get("storageQuota")
        if not isinstance(raw,dict) or not raw:raise RuntimeError("Google не сообщил сведения о хранилище.")
        return quota_summary(raw)
    def list(self,query):''')
    s=once(s,'def upload(self,path,date,progress,auto_share=True):','def upload(self,path,date,progress,auto_share=True,quota_changed=lambda _:None):')
    s=once(s,'            session=self.load_session(identity,folder,stat)\n','''            session=self.load_session(identity,folder,stat)
            if not session:
                # Query only for a new upload: an existing session might already reserve space.
                stage="Проверка свободного места";progress(stage+"…")
                try:quota=self.storage_quota()
                except Exception:quota=None # unavailable quota must not prevent a normal upload
                if quota is not None:
                    quota_changed(quota)
                    free=quota.get("free")
                    if free is not None and free<size:raise StorageFullError("Недостаточно свободного места для видео. Освободите место в Google Drive или выберите другой аккаунт.",quota)
''')
    s=once(s,'        except Exception as e:\n            # Never include the session URL, access token or filename in network diagnostics.','''        except Exception as e:
            if isinstance(e,StorageFullError):raise
            if isinstance(e,DriveHTTPError) and e.reason=="storageQuotaExceeded":raise StorageFullError() from None
            # Never include the session URL, access token or filename in network diagnostics.''')
    return s

def queue(s):
    s=once(s,'                return\n        self.items.append(dict(path=path,date=date,automatic=automatic,retry=0,attempts=0));self.save()', '                return x\n        item=dict(path=path,date=date,automatic=automatic,retry=0,attempts=0);self.items.append(item);self.save();return item')
    s=once(s,'    def fail(self,item,now=None):','    def fail(self,item,now=None,error=None,kind="network"):')
    s=once(s,'        self.save()\n    def retry_now(self,automatic):','''        if error is not None:
            item["last_error"]=str(error)[:350];item["error_kind"]=kind
            if kind=="quota":item["retry"]=max(item["retry"],(time.time() if now is None else now)+300)
        self.save()
    def mark_waiting(self,item,error,kind):
        if item in self.items:
            item["last_error"]=str(error)[:350];item["error_kind"]=kind;self.save()
    def retry_now(self,automatic):''')
    return s

METHODS='''    @staticmethod
    def format_bytes(value):
        if value is None:return "неизвестно"
        n=max(0,int(value))
        if n>=1000000000:return f"{n/1000000000:.2f} ГБ"
        if n>=1000000:return f"{n/1000000:.1f} МБ"
        if n>=1000:return f"{n/1000:.1f} КБ"
        return f"{n} Б"
    def render_quota(self):
        q=self.quota_data
        if not self.drive.connected():
            self.quota_label.setText("Хранилище Google: подключите аккаунт.");self.quota_bar.hide();return
        if q is None:
            self.quota_label.setText("Хранилище Google: место исчерпано (отказ Google)." if self.quota_full else ("Хранилище Google: проверяем…" if self.quota_busy else "Хранилище Google: данные пока недоступны."));self.quota_bar.hide();return
        free,usage,limit=q.get("free"),q.get("usage"),q.get("limit")
        parts=["Хранилище Google: занято "+self.format_bytes(usage)]
        if limit is not None:parts[0]+=" / "+self.format_bytes(limit)
        else:parts.append("лимит не указан Google")
        if free is not None:parts.append("свободно "+self.format_bytes(free))
        if q.get("trash"):parts.append("в корзине Drive "+self.format_bytes(q["trash"]))
        if self.quota_full:parts.append("⚠ Недостаточно места для видео")
        elif free==0:parts.append("⚠ Место закончилось")
        elif free is not None and limit and free/limit<=0.10:parts.append("⚠ Осталось мало места")
        if self.quota_stale:parts.append("последние известные данные — не обновились")
        self.quota_label.setText(" · ".join(parts))
        if usage is not None and limit is not None:
            percent=100 if limit==0 else min(100,max(0,round(usage*100/limit)))
            self.quota_bar.setValue(percent);self.quota_bar.show()
            color="#d83e57" if self.quota_full or free==0 else ("#d88b22" if percent>=90 else "#21a982")
            self.quota_bar.setStyleSheet("QProgressBar {border:1px solid #577089;border-radius:4px;text-align:center;min-height:12px;max-height:12px;} QProgressBar::chunk {background:"+color+";border-radius:3px;}")
        else:self.quota_bar.hide()
    @Slot(object)
    def set_quota(self,q):
        self.quota_data=q;self.quota_stale=False;self.quota_full=False;self.quota_next=time.monotonic()+300;self.render_quota()
    def refresh_quota(self):
        if self.busy or not self.drive.connected():return
        self.quota_busy=True;self.render_quota()
        if not self.work(self.drive.storage_quota,self.set_quota):self.quota_busy=False
    def refresh_upload_banner(self):
        pending=len(self.pending_upload.items);failed=[x for x in self.pending_upload.items if x.get("last_error")]
        if self.queue_problem:
            msg="⚠ Не удалось поставить запись в очередь. Файл сохранён локально; выберите его вручную."
        elif failed:
            last=failed[-1];msg=f"⚠ Не загружено: {len(failed)} из {pending}. "+str(last.get("last_error",""))+". Записи остаются на компьютере."
        elif pending:msg=f"В очереди Google Drive: {pending}."
        else:msg=""
        self.upload_banner.setText(msg);self.upload_banner.setVisible(bool(msg))
        theme=THEMES.get(self.config.get("theme"),THEMES["Aurora Cloud"])
        warning="#b62d43" if self.config.get("theme")=="Светлая · ЕЦТ" else "#ff9da8"
        self.upload_banner.setStyleSheet("font-weight:600;color:"+(warning if failed or self.queue_problem else theme["label"])+";")
    def notify_upload(self,item,error,kind):
        # Notify on the first failure or a change of reason; do not spam on every retry.
        if item is not None and not item.get("automatic"):return
        if item is not None and item.get("notice_kind")==kind:return
        if item is not None:
            item["notice_kind"]=kind
            try:self.pending_upload.save()
            except OSError:pass
        self.pending_notice=("Автозагрузка не завершена","Недостаточно места в Google Drive. Запись сохранена локально." if kind=="quota" else "Запись сохранена локально. "+("Подключите Google Drive." if kind=="offline" else "Проверьте очередь загрузки в ЕЦТ Переводы."))
        self.maybe_notify_upload()
    def maybe_notify_upload(self):
        # A Windows notification must not cover an ongoing screen recording.
        if not self.pending_notice or self.recorder or self.saving or time.monotonic()<self.notice_after:return
        title,msg=self.pending_notice;self.pending_notice=None;self.notice_after=time.monotonic()+60
        try:self.tray.showMessage(title,msg,QSystemTrayIcon.MessageIcon.Warning,10000)
        except Exception:pass # persistent in-app banner remains, even if Windows hides toasts
'''

def aurora(s):
    s=once(s,'QProgressDialog,QScrollArea)','QProgressDialog,QScrollArea,QProgressBar,QSystemTrayIcon)')
    s=once(s,'from ect_drive import Drive,today,retention_cutoff','from ect_drive import Drive,today,retention_cutoff,StorageFullError')
    s=once(s,'    progress=Signal(str)\n','    progress=Signal(str)\n    quota=Signal(object)\n')
    s=once(s,'self.active_upload=None;self.update_busy=False','self.active_upload=None;self.quota_data=None;self.quota_full=False;self.quota_stale=False;self.quota_busy=False;self.quota_next=0;self.queue_problem=False;self.pending_notice=None;self.notice_after=0;self.update_busy=False')
    s=once(s,'self.bridge.auth_url.connect(self.show_auth_url,Qt.ConnectionType.QueuedConnection)','self.bridge.auth_url.connect(self.show_auth_url,Qt.ConnectionType.QueuedConnection);self.bridge.quota.connect(self.set_quota,Qt.ConnectionType.QueuedConnection)')
    s=once(s,'        row=QHBoxLayout();self.connect_btn=QPushButton','''        quota_row=QHBoxLayout();self.quota_label=QLabel("");self.quota_label.setWordWrap(True);quota_row.addWidget(self.quota_label,1);self.quota_refresh=QPushButton("Обновить место");self.quota_refresh.clicked.connect(self.refresh_quota);quota_row.addWidget(self.quota_refresh);root.addLayout(quota_row)
        self.quota_bar=QProgressBar();self.quota_bar.setRange(0,100);self.quota_bar.setTextVisible(False);self.quota_bar.hide();root.addWidget(self.quota_bar)
        self.upload_banner=QLabel("");self.upload_banner.setWordWrap(True);self.upload_banner.hide();root.addWidget(self.upload_banner)
        row=QHBoxLayout();self.connect_btn=QPushButton''')
    s=once(s,'        self.setting("theme",name)\n','        self.setting("theme",name)\n        if hasattr(self,"upload_banner"):self.refresh_upload_banner()\n')
    s=once(s,'    def refresh_cloud(self):\n',METHODS+'    def refresh_cloud(self):\n')
    s=once(s,'        self.auto_share.setEnabled(True)\n','        self.auto_share.setEnabled(True)\n        self.quota_refresh.setEnabled(ok and not self.busy);self.render_quota();self.refresh_upload_banner()\n')
    s=once(s,'except Exception as e:self.bridge.done.emit(None,str(e))','except Exception as e:self.bridge.done.emit(None,e)')
    s=once(s,'        active=self.active_upload;self.active_upload=None\n','''        active=self.active_upload;self.active_upload=None
        is_full=isinstance(error,StorageFullError);quota_error=bool(self.quota_busy and error is not None)
        if self.quota_busy:
            self.quota_busy=False
            if quota_error:self.quota_stale=True;self.quota_next=time.monotonic()+120
        if is_full:
            if error.quota is not None:self.quota_data=error.quota
            else:self.quota_stale=True
            self.quota_full=True;self.quota_next=0
        error=str(error) if error is not None else None
''')
    s=once(s,'                if error:self.pending_upload.fail(active)\n                else:self.pending_upload.done(active)','''                if error:
                    kind="quota" if is_full else "network"
                    self.pending_upload.fail(active,error=error,kind=kind);self.notify_upload(active,error,kind)
                else:self.pending_upload.done(active);self.quota_next=0''')
    s=once(s,'            else:\n                self.cloud_status_update("Google Drive: "+error+" • Локальные записи не изменены.")','''            elif quota_error:
                self.render_quota() # keep any existing upload error visible
            else:
                self.cloud_status_update("Google Drive: "+error+" • Локальные записи не изменены.")''')
    s=once(s,'            self.cloud_status_update(result);self.refresh_records()','            self.cloud_status_update(result);self.quota_data=None;self.quota_full=False;self.quota_stale=False;self.quota_next=0;self.refresh_records()')
    s=once(s,'        self.last_auto=None;self.cloud_status_update("Google Drive: отключён");self.refresh_cloud()','        self.last_auto=None;self.quota_data=None;self.quota_full=False;self.quota_stale=False;self.quota_next=0;self.pending_notice=None;self.cloud_status_update("Google Drive: отключён");self.refresh_cloud()')
    s=once(s,'        try:self.pending_upload.add(path,date,automatic)\n        except Exception as e:self.cloud_status_update("Не удалось поставить запись в очередь: "+str(e));return','''        try:
            item=self.pending_upload.add(path,date,automatic);self.queue_problem=False
            if not self.drive.connected():
                self.pending_upload.mark_waiting(item,"Google Drive не подключён","offline");self.notify_upload(item,"Google Drive не подключён","offline")
        except Exception as e:
            self.queue_problem=True;self.cloud_status_update("Не удалось поставить запись в очередь: "+str(e));self.refresh_upload_banner()
            if automatic:self.notify_upload(None,"Ошибка очереди","queue")
            return''')
    s=once(s,'        if count:self.refresh_records()\n','        self.quota_next=0\n        if count:self.refresh_records()\n')
    s=once(s,'    def cloud_tick(self):\n        if self.busy','    def cloud_tick(self):\n        self.maybe_notify_upload()\n        if self.busy')
    s=once(s,'        if item:\n            self.active_upload=item','        self.refresh_upload_banner()\n        if item:\n            self.active_upload=item')
    s=once(s,'self.drive.upload(item["path"],item["date"],self.bridge.progress.emit,auto_share)','self.drive.upload(item["path"],item["date"],self.bridge.progress.emit,auto_share,self.bridge.quota.emit)')
    s=once(s,'            self.work(cleanup,cleaned)\n    def start_record','            self.work(cleanup,cleaned);return\n        if time.monotonic()>=self.quota_next:self.refresh_quota()\n    def start_record')
    s=once(s,'        if self.quitting:self.quitting=False;self.quit_app()\n','        self.maybe_notify_upload()\n        if self.quitting:self.quitting=False;self.quit_app()\n')
    return s
