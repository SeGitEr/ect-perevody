# Optional transcription. No speech processing, download or menu entry by default.
SPEECH_ENGINE_URL="https://github.com/ggml-org/whisper.cpp/releases/download/v1.7.6/whisper-bin-x64.zip"
SPEECH_ENGINE_SHA="0d2eca299c248f965bd0341bcb219db4b433c7f0c0ce2200d4df85765e8156a9"
SPEECH_MODEL_URL="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"
SPEECH_MODEL_SHA="465707469ff3a37a2b9b8d8f89f2f99de7299dac"

def speech_password(password,salt=None):
    import hashlib
    if not isinstance(password,str) or not 8<=len(password)<=256:raise ValueError("Пароль должен содержать от 8 до 256 символов.")
    salt=os.urandom(24) if salt is None else salt
    return {"version":1,"salt":salt.hex(),"hash":hashlib.pbkdf2_hmac("sha256",password.encode("utf-8"),salt,300000).hex()}

def speech_password_ok(password,record):
    import hmac
    try:
        if record["version"]!=1 or len(record["salt"])!=48 or len(record["hash"])!=64:return False
        return hmac.compare_digest(speech_password(password,bytes.fromhex(record["salt"]))["hash"],record["hash"])
    except (TypeError,KeyError,ValueError):return False

def speech_root():return old.CONFIG.parent/"speech-local"
def speech_paths(root):return Path(root)/"engine"/"whisper-cli.exe",Path(root)/"ggml-base.bin"
def speech_ready(root):
    exe,model=speech_paths(root);return exe.is_file() and model.is_file() and 140_000_000<model.stat().st_size<160_000_000

def speech_download(url,checksum,algorithm,limit,dest,cancel,progress):
    import hashlib, ssl
    from urllib import request,parse
    # HTTPS with normal certificate and hostname validation. No auth or cookies.
    class HTTPSOnly(request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            p=parse.urlsplit(newurl)
            if p.scheme!="https" or p.username or p.password or p.port not in (443,None):raise ValueError("Небезопасный адрес загрузки.")
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    client=request.build_opener(HTTPSOnly(),request.HTTPSHandler(context=ssl.create_default_context()))
    h=hashlib.new(algorithm);total=0
    with client.open(request.Request(url,headers={"User-Agent":"ECT-Perevody/2.4.3"}),timeout=30) as res,open(dest,"xb") as f:
        while True:
            if cancel.is_set():raise InterruptedError("Загрузка отменена.")
            b=res.read(262144)
            if not b:break
            total+=len(b)
            if total>limit:raise ValueError("Размер компонента превышает допустимый.")
            h.update(b);f.write(b);progress(total,limit)
    if h.hexdigest()!=checksum:raise ValueError("Контрольная сумма компонента не совпала. Файл отклонён.")

def speech_extract_engine(archive,folder):
    import zipfile
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();cli=[n for n in names if n.replace("\\","/").rsplit("/",1)[-1].lower()=="whisper-cli.exe"]
        if len(cli)!=1:raise ValueError("В архиве отсутствует whisper-cli.exe.")
        prefix=cli[0].rsplit("/",1)[0]+"/" if "/" in cli[0] else ""
        folder.mkdir(parents=True,exist_ok=False);total=0;seen=set()
        for item in z.infolist():
            if not item.filename.startswith(prefix):continue
            base=item.filename[len(prefix):]
            if not re.fullmatch(r"[A-Za-z0-9_.-]+\.(?:dll|exe|txt)",base,re.I):continue
            if base.lower() in seen:raise ValueError("Повторяющийся компонент.")
            seen.add(base.lower());total+=item.file_size
            if total>200_000_000:raise ValueError("Слишком большой архив.")
            with z.open(item) as src,(folder/base).open("xb") as dst:shutil.copyfileobj(src,dst)
        if not (folder/"whisper-cli.exe").is_file():raise ValueError("Не удалось извлечь движок.")

def speech_install(root,cancel,progress,local_files=None):
    import tempfile,hashlib
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    if speech_ready(root):return root
    with tempfile.TemporaryDirectory(prefix="setup-",dir=root) as td:
        tmp=Path(td);archive=tmp/"engine.zip";model=tmp/"model.bin"
        if local_files:
            for src,dst,alg,want,maxsize in ((local_files[0],archive,"sha256",SPEECH_ENGINE_SHA,80_000_000),(local_files[1],model,"sha1",SPEECH_MODEL_SHA,160_000_000)):
                h=hashlib.new(alg);size=0
                with open(src,"rb") as f,dst.open("xb") as out:
                    while True:
                        if cancel.is_set():raise InterruptedError("Установка отменена.")
                        data=f.read(262144)
                        if not data:break
                        size+=len(data)
                        if size>maxsize:raise ValueError("Слишком большой файл.")
                        h.update(data);out.write(data)
                if h.hexdigest()!=want:raise ValueError("Контрольная сумма выбранного файла не совпала.")
        else:
            progress("Загрузка движка Whisper…");speech_download(SPEECH_ENGINE_URL,SPEECH_ENGINE_SHA,"sha256",80_000_000,archive,cancel,lambda a,b:progress(f"Движок: {a//1000000} МБ"))
            progress("Загрузка русскоязычной модели (142 МиБ)…");speech_download(SPEECH_MODEL_URL,SPEECH_MODEL_SHA,"sha1",160_000_000,model,cancel,lambda a,b:progress(f"Модель: {a//1000000} МБ из ~148 МБ"))
        if cancel.is_set():raise InterruptedError("Установка отменена.")
        speech_extract_engine(archive,tmp/"engine")
        # Fail before publication if the exact downloaded build cannot run on this CPU.
        r=subprocess.run([str(tmp/"engine"/"whisper-cli.exe"),"--help"],capture_output=True,timeout=20,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if b"--model" not in r.stdout+r.stderr:raise RuntimeError("Движок несовместим с этим ПК. Запись экрана продолжит работать.")
        if cancel.is_set():raise InterruptedError("Установка отменена.")
        target=root/"engine"
        if target.exists():shutil.rmtree(target)
        os.rename(tmp/"engine",target);os.replace(model,root/"ggml-base.bin")
    return root

def speech_docx(path,lines):
    import zipfile
    def xml(s):return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    paragraphs="".join('<w:p><w:r><w:t xml:space="preserve">'+xml(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]","",line))+'</w:t></w:r></w:p>' for line in lines)
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels",'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml",'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+paragraphs+'<w:sectPr/></w:body></w:document>')

def speech_publish(source,srt,txt,destination,cancel):
    import tempfile
    destination=Path(destination);destination.mkdir(exist_ok=True,parents=True)
    final=destination/(Path(source).stem+"_"+os.urandom(4).hex())
    with tempfile.TemporaryDirectory(prefix=".ect-text-",dir=destination) as td:
        stage=Path(td)/"output";stage.mkdir()
        (stage/"Текст.txt").write_text(txt,encoding="utf-8-sig");(stage/"Субтитры.srt").write_text(srt,encoding="utf-8-sig")
        lines=["Расшифровка: "+Path(source).name,"Автоматическое распознавание. Проверьте точность текста.",""]
        for block in re.split(r"\n\s*\n",srt.replace("\r","").strip()):
            p=block.splitlines()
            if len(p)>=3 and "-->" in p[1]:lines.append("["+p[1]+"] "+" ".join(p[2:]))
        if len(lines)==3:lines.extend(txt.splitlines())
        speech_docx(stage/"Расшифровка.docx",lines)
        if cancel.is_set():raise InterruptedError("Расшифровка отменена.")
        os.rename(stage,final)
    return final

def speech_transcribe(path,root,ffmpeg,cancel,language,progress):
    import tempfile
    path=Path(path).resolve();root=Path(root).resolve();exe,model=speech_paths(root)
    if not speech_ready(root):raise ValueError("Сначала установите движок и модель в защищённом разделе.")
    if language not in ("ru","auto","en"):raise ValueError("Недопустимый язык.")
    if not path.is_file() or path.suffix.lower()!=".mp4":raise ValueError("Выберите локальный MP4.")
    with tempfile.TemporaryDirectory(prefix="job-",dir=root) as td:
        tmp=Path(td);progress("Подготовка звука…")
        # Existing mixed audio only. No new microphone capture, no transmission of audio.
        media_process([str(ffmpeg),"-hide_banner","-loglevel","error","-nostdin","-n","-i",str(path),"-map","0:a:0","-vn","-ac","1","-ar","16000","-c:a","pcm_s16le",str(tmp/"audio.wav")],cancel)
        progress("Распознаём речь локально…")
        threads=max(1,min(4,(os.cpu_count() or 2)-1))
        cmd=[str(exe),"-m",os.path.relpath(model,tmp),"-f","audio.wav","-l",language,"-t",str(threads),"-ng","-otxt","-osrt","-of","transcript"]
        media_process(cmd,cancel,timeout=12*3600,cwd=tmp)
        srt=(tmp/"transcript.srt").read_text(encoding="utf-8-sig");txt=(tmp/"transcript.txt").read_text(encoding="utf-8-sig")
        if not txt.strip():txt="Разборчивая речь не обнаружена."
        progress("Сохраняем текст…")
        return speech_publish(path,srt,txt,path.parent/"Расшифровки",cancel)

class SpeechAccess(QDialog):
    def __init__(self,owner,create):
        super().__init__(owner);self.setWindowTitle("Защищённый раздел");self.resize(390,190);lay=QVBoxLayout(self)
        label=QLabel("Создайте пароль для этого ПК. Запомните его." if create else "Введите пароль.");label.setWordWrap(True);lay.addWidget(label)
        self.password=QLineEdit();self.password.setEchoMode(QLineEdit.EchoMode.Password);self.password.setMaxLength(256);lay.addWidget(self.password)
        self.repeat=None
        if create:
            self.repeat=QLineEdit();self.repeat.setEchoMode(QLineEdit.EchoMode.Password);self.repeat.setMaxLength(256);self.repeat.setPlaceholderText("Повторите пароль");lay.addWidget(self.repeat)
        row=QHBoxLayout();ok=QPushButton("Продолжить");ok.clicked.connect(self.accept);row.addWidget(ok);no=QPushButton("Отмена");no.clicked.connect(self.reject);row.addWidget(no);lay.addLayout(row)
        self.password.returnPressed.connect(self.accept if not create else self.repeat.setFocus)
        if self.repeat:self.repeat.returnPressed.connect(self.accept)
    def accept(self):
        if self.repeat and (len(self.password.text())<8 or self.password.text()!=self.repeat.text()):
            QMessageBox.warning(self,"Пароль","Введите не менее 8 символов; оба поля должны совпадать.");return
        super().accept()
