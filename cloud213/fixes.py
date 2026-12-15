"""Changes for the isolated 2.1.3 candidate, applied to verified 2.1.2 sources."""
def once(s,old,new):
    assert s.count(old)==1, (old[:120],s.count(old))
    return s.replace(old,new,1)

def aurora(s):
    s=once(s,'self.last_auto=None;self.pending_upload=', 'self.last_auto=None;self.cleanup_next=0;self.cleanup_cancel=None;self.pending_upload=')
    s=once(s,'self.auto_clean.toggled.connect(self.toggle_clean);root.addWidget(self.auto_clean)', 'self.auto_clean.toggled.connect(self.toggle_clean);root.addWidget(self.auto_clean)\n        self.clean_hint=QLabel("");self.clean_hint.setWordWrap(True);root.addWidget(self.clean_hint)\n        self.retry_btn=QPushButton("Повторить загрузку сейчас");self.retry_btn.clicked.connect(self.retry_uploads);root.addWidget(self.retry_btn)')
    s=once(s,'self.auto_clean.setEnabled(ok and not self.busy);self.auto_upload.setEnabled(ok)', 'self.auto_clean.setEnabled(True);self.auto_upload.setEnabled(True)')
    s=once(s,'        self.auto_share.setEnabled(ok)\n','''        self.auto_share.setEnabled(True)
        self.retry_btn.setEnabled(ok and not self.busy and any(self.auto_upload.isChecked() or not x.get("automatic") for x in self.pending_upload.items))
        if self.auto_clean.isChecked():
            self.clean_hint.setText("Автоочистка включена: после завершения облачной операции." if self.busy else ("Автоочистка включена: Google Drive не подключён." if not ok else "Автоочистка включена: хранить 3 календарных дня."))
        else:self.clean_hint.setText("Автоочистка выключена.")
''')
    s=once(s,'        active=self.active_upload;self.active_upload=None\n','        active=self.active_upload;self.active_upload=None\n        if self.cleanup_cancel is not None:\n            self.cleanup_cancel=None\n            if error:self.cleanup_next=time.monotonic()+120\n')
    s=once(s,'            self.cloud_status_update("Drive: "+error+(" • Повтор загрузки автоматически." if active else "")+" • Локальные записи не изменены.")\n            self.link_status.setText("Операция не выполнена: "+error)', '''            if active:
                seconds=max(1,int(active.get("retry",time.time())-time.time()+1));delay=max(1,(seconds+59)//60)
                self.cloud_status_update("Загрузка отложена: "+error+f" • Повтор примерно через {delay} мин. Запись сохранена локально.")
                self.link_status.setText("Видео ещё не загружено. Оно сохранено в очереди; можно повторить вручную.")
            else:
                self.cloud_status_update("Google Drive: "+error+" • Локальные записи не изменены.")
                self.link_status.setText("Облачная операция не выполнена: "+error)''')
    s=once(s,'        self.setting("drive_auto_upload",value)\n        if value:self.cloud_tick()', '        self.setting("drive_auto_upload",value)\n        self.refresh_cloud()\n        if value:self.cloud_tick()')
    s=once(s,'        self.cloud_status_update("Запись в очереди загрузки Google Drive.")\n        self.cloud_tick()', '        self.cloud_status_update("Запись в очереди загрузки Google Drive.")\n        self.refresh_cloud();self.cloud_tick()\n    def retry_uploads(self):\n        if self.busy:return\n        try:self.pending_upload.retry_now(self.auto_upload.isChecked())\n        except OSError as e:self.cloud_status_update("Ошибка очереди: "+str(e));return\n        self.cloud_tick()')
    s=once(s,'        self.setting("drive_auto_clean",value);self.last_auto=None\n        if value:self.cloud_tick()', '''        self.setting("drive_auto_clean",value);self.last_auto=None;self.cleanup_next=0
        if not value and self.cleanup_cancel is not None:self.cleanup_cancel.set()
        self.refresh_cloud()
        if value:self.cloud_tick()''')
    s=once(s,'self.auto_clean.blockSignals(False);return','self.auto_clean.blockSignals(False);self.refresh_cloud();return')
    s=once(s,'''        if self.config.get("drive_auto_clean") and self.last_auto!=date and not self.recorder and not self.saving:
            self.last_auto=date
            def cleanup():
                folder,files=self.drive.candidates(date)
                return self.drive.trash(folder,date,files) if files else (0,[])
            self.work(cleanup,self.clean_result)''','''        if self.config.get("drive_auto_clean") and self.last_auto!=date and time.monotonic()>=self.cleanup_next and not self.recorder and not self.saving:
            cancel=threading.Event();self.cleanup_cancel=cancel
            def cleanup():
                folder,files=self.drive.candidates(date)
                return self.drive.trash(folder,date,files,cancel=cancel) if files and not cancel.is_set() else (0,[])
            def cleaned(result):
                if self.auto_clean.isChecked() and not cancel.is_set():
                    if result[1]:self.cleanup_next=time.monotonic()+120
                    else:self.last_auto=date
                    self.clean_result(result)
                else:self.cloud_status_update("Автоочистка остановлена. Локальные записи сохранены.")
            self.work(cleanup,cleaned)''')
    return s

def queue(s):
    return once(s,'    def clear(self):','''    def retry_now(self,automatic):
        for item in self.items:
            if automatic or not item.get("automatic"):item["retry"]=0
        self.save()
    def clear(self):''')

UPLOAD='''    def upload(self,path,date,progress,auto_share=True):
        stage="Проверка локального файла"
        try:
            p=Path(path);stat=p.stat();size=stat.st_size
            if not size:raise ValueError("Пустой файл.")
            stage="Проверка доступа к Google Drive";progress(stage+"…")
            folder=self.folder(True)
            identity=hashlib.sha256((p.name+"|"+str(size)+"|"+date).encode()).hexdigest()
            stage="Проверка ранее загруженных записей";progress(stage+"…")
            def existing():
                files=self.list(f"trashed = false and '{qs(folder)}' in parents and appProperties has {{ key='recordingId' and value='{identity}' }}")
                if not files:return None
                found=next((x for x in files if eligible(x,folder,date)),None)
                if found is None:raise RuntimeError("Найдена запись с неподходящими метаданными.")
                return found["id"]
            def result(file_id,already=False):
                self.drop_session(identity)
                progress("Drive: 100%")
                return self.upload_result(file_id,p.name,date,auto_share,progress,already)
            found=existing()
            if found:return result(found,True)
            metadata=dict(name=p.name,mimeType="video/mp4",parents=[folder],appProperties=dict(app=TAG,recordedDate=date,recordingId=identity))
            session=self.load_session(identity,folder,stat)
            def open_session():
                return self.call(UPLOAD+"?uploadType=resumable&fields=id","POST",payload(metadata),{"Content-Type":"application/json; charset=utf-8","X-Upload-Content-Type":"video/mp4","X-Upload-Content-Length":str(size)})
            def probe(url):
                for attempt in range(3):
                    try:return self.call(url,"PUT",b"",{"Content-Length":"0","Content-Range":f"bytes */{size}"})
                    except TransientNetworkError:
                        if attempt==2:raise
                        time.sleep(2**attempt)
            for restart in range(2):
                stage="Создание или восстановление сеанса загрузки";progress(stage+"…")
                try:
                    if session:
                        url=session;response=probe(url)
                    else:
                        _,h,_=open_session();url=header(h,"Location")
                        if not safe_session(url):raise RuntimeError("Google не вернул безопасный адрес загрузки.")
                        self.save_session(identity,folder,stat,url);session=url
                        response=(308,{},b"")
                    offset=0;failures=0;chunk_size=1024*1024
                    stage="Передача видео"
                    with p.open("rb") as f:
                        while True:
                            status,h,body=response
                            if status in (200,201):
                                fid=parse(body).get("id")
                                if not fid:raise TransientNetworkError("Google не вернул ID. Проверим запись при следующей попытке.")
                                return result(fid)
                            if status!=308:raise RuntimeError("Google не подтвердил загрузку.")
                            ack=header(h,"Range");match=re.fullmatch(r"bytes=0-(\\d+)",ack or "")
                            if ack and not match:raise RuntimeError("Google вернул неподтверждённое состояние части файла.")
                            next_offset=int(match.group(1))+1 if match else 0
                            if not 0<=next_offset<size:raise TransientNetworkError("Ожидаем подтверждение завершения загрузки.")
                            if next_offset>offset:failures=0
                            offset=next_offset
                            progress(f"Drive: {offset*100//size}% · {offset//1024} / {size//1024} КБ")
                            current=p.stat()
                            if (current.st_size,current.st_mtime_ns)!=(size,stat.st_mtime_ns):raise RuntimeError("Локальная запись изменилась во время загрузки.")
                            f.seek(offset);chunk=f.read(chunk_size)
                            if not chunk:raise RuntimeError("Локальная запись недоступна.")
                            try:
                                response=self.call(url,"PUT",chunk,{"Content-Type":"video/mp4","Content-Length":str(len(chunk)),"Content-Range":f"bytes {offset}-{offset+len(chunk)-1}/{size}"})
                                if response[0]==308:
                                    a=header(response[1],"Range");m=re.fullmatch(r"bytes=0-(\\d+)",a or "")
                                    if not m or int(m.group(1))+1<=offset:
                                        failures+=1
                                        if failures>3:raise TransientNetworkError("Google не подтверждает новые части файла.")
                                        time.sleep(min(2**failures,8))
                            except TransientNetworkError:
                                failures+=1
                                if failures>4:raise
                                chunk_size=256*1024
                                progress("Связь прервана. Проверяем, сколько видео принято Google…")
                                time.sleep(min(2**failures,8));response=probe(url)
                except DriveHTTPError as e:
                    if e.status not in (404,410) or not session:raise
                    self.drop_session(identity);session=None
                    found=existing()
                    if found:return result(found,True)
                    if restart:raise TransientNetworkError("Сеанс Google истёк. Повторим загрузку позже.")
            raise TransientNetworkError("Сеанс Google не подтверждён.")
        except Exception as e:
            # Never include the session URL, access token or filename in network diagnostics.
            if isinstance(e,(TransientNetworkError,DriveHTTPError,ValueError,RuntimeError)):
                message=str(e)
            else:message="Ошибка "+type(e).__name__
            raise RuntimeError(stage+": "+message) from None
'''

HTTP='''class TransientNetworkError(RuntimeError): pass
class DriveHTTPError(RuntimeError):
    def __init__(self,status,reason=""):
        self.status=status
        details={"storageQuotaExceeded":"Недостаточно места в Google Drive","insufficientFilePermissions":"Недостаточно прав","domainPolicy":"Политика организации ограничивает доступ","invalid_grant":"Необходимо заново подключить Google","authError":"Необходимо заново подключить Google"}
        super().__init__(f"Google HTTP {status}"+(" — "+details[reason] if reason in details else ""))

def request(url,method="GET",data=None,headers=None):
    req=ur.Request(url,data=data,headers=headers or {},method=method)
    try:
        with ur.urlopen(req,timeout=35) as r:return r.status,dict(r.headers.items()),r.read()
    except ue.HTTPError as e:
        if e.code==308:return e.code,dict(e.headers.items()),e.read()
        reason=""
        try:
            raw=json.loads(e.read(16384));err=raw.get("error")
            reason=err if isinstance(err,str) else ((err or {}).get("errors") or [{}])[0].get("reason","")
        except Exception:pass
        if e.code in (408,429,500,502,503,504) or reason in ("rateLimitExceeded","userRateLimitExceeded","backendError"):
            raise TransientNetworkError(f"Временная ошибка Google (HTTP {e.code}).") from None
        raise DriveHTTPError(e.code,reason) from None
    except (ue.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as e:
        cause=getattr(e,"reason",e)
        if isinstance(cause,ssl.SSLCertVerificationError):raise RuntimeError("Не удалось подтвердить сертификат Google. Проверьте дату Windows и обновления сертификатов.") from None
        code=getattr(cause,"winerror",None) or getattr(cause,"errno",None)
        kind="Истекло время ожидания" if isinstance(cause,TimeoutError) else "Соединение прервано"
        raise TransientNetworkError(kind+(f" (код {code})" if isinstance(code,int) else "")+". Проверьте интернет и доступ к Google Drive.") from None

def safe_session(url):
    try:
        p=up.urlparse(url or "")
        return p.scheme=="https" and p.hostname in ("www.googleapis.com","googleapis.com") and p.port in (None,443) and not p.username and not p.password and not p.fragment
    except ValueError:return False

'''
SESSION='''    def session_path(self,identity):return self.root/("drive-upload-"+identity+".dat")
    def load_session(self,identity,folder,stat):
        try:
            item=self.sessions.get(identity)
            if item is None:item=json.loads(protected(self.session_path(identity).read_bytes(),True))
            if item.get("folder")==folder and item.get("size")==stat.st_size and item.get("mtime")==stat.st_mtime_ns and safe_session(item.get("url")) and time.time()-item.get("saved",0)<6*86400:
                return item["url"]
        except Exception:pass
        self.drop_session(identity);return None
    def save_session(self,identity,folder,stat,url):
        item=dict(folder=folder,size=stat.st_size,mtime=stat.st_mtime_ns,url=url,saved=time.time());self.sessions[identity]=item
        try:atomic(self.session_path(identity),protected(payload(item)))
        except Exception:pass # keep the live session in memory if DPAPI or storage unavailable
    def drop_session(self,identity):
        self.sessions.pop(identity,None)
        try:self.session_path(identity).unlink(missing_ok=True)
        except OSError:pass
'''

def drive(s):
    s=once(s,'import urllib.error as ue','import urllib.error as ue\nimport re, ssl, http.client')
    a=s.index('class TransientNetworkError(');b=s.index('def payload(obj):',a);s=s[:a]+HTTP+s[b:]
    s=once(s,'        self.token=None\n','        self.token=None;self.sessions={}\n')
    s=once(s,'        self.token_path.unlink(missing_ok=True); self.token=None','''        self.token_path.unlink(missing_ok=True); self.token=None;self.sessions.clear()
        for p in self.root.glob("drive-upload-*.dat"):
            try:p.unlink()
            except OSError:pass''')
    # Retry access/GET; token exchange happens inside try and can itself hit a temporary network failure.
    a=s.index('    def call(self,');b=s.index('    def json_call',a)
    s=s[:a]+'''    def call(self,url,method="GET",body=None,headers=None):
        for attempt in range(3 if method=="GET" else 1):
            try:
                h={"Authorization":"Bearer "+self.access()};h.update(headers or {})
                return request(url,method,body,h)
            except TransientNetworkError:
                if method!="GET" or attempt==2:raise
                time.sleep(2**attempt)
'''+s[b:]
    a=s.index('    def upload(self,');b=s.index('    def recordings(',a);s=s[:a]+SESSION+UPLOAD+s[b:]
    s=once(s,'def trash(self,folder,cutoff,files):','def trash(self,folder,cutoff,files,cancel=None):')
    s=once(s,'        for f in files:\n            try:\n                url=API+', '        for f in files:\n            if cancel is not None and cancel.is_set():break\n            try:\n                url=API+')
    s=once(s,'                self.json_call(url+"?fields=id,trashed","PATCH",{"trashed":True});ok+=1','                if cancel is not None and cancel.is_set():break\n                self.json_call(url+"?fields=id,trashed","PATCH",{"trashed":True});ok+=1')
    return s
