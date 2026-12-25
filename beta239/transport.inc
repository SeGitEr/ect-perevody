class UpdateNetworkError(RuntimeError):
    """No verified connection; the caller may offer a manual browser download."""

class _TransferFailure(Exception):
    pass

def _network_reason(exc):
    cause=getattr(exc,"reason",exc)
    if isinstance(cause,ssl.SSLCertVerificationError):
        return "Не удалось подтвердить SSL-сертификат сервера."
    if isinstance(cause,TimeoutError):
        return "Истекло время ожидания сервера."
    return "Соединение с сервером обновлений прервано."

def _urllib_transfer(url,download,consume,cancel):
    from urllib.error import HTTPError,URLError
    import http.client
    if not source_allowed(url,download):
        raise ValueError("Неофициальный адрес обновления.")
    req=request.Request(url,headers={"User-Agent":"ECT-Perevody/"+VERSION,"Cache-Control":"no-cache"})
    try:
        res=opener(download).open(req,timeout=30 if download else 12)
    except HTTPError as e:
        e.close()
        raise UpdateNetworkError(f"Сервер обновлений вернул HTTP {e.code}.") from None
    except (URLError,OSError,http.client.HTTPException) as e:
        raise _TransferFailure(_network_reason(e)) from None
    with res:
        if not source_allowed(res.geturl(),download):
            raise ValueError("Неофициальный сервер обновлений.")
        while True:
            if cancel and cancel.is_set():raise InterruptedError("Загрузка отменена.")
            try:chunk=res.read(65536)
            except (OSError,http.client.HTTPException) as e:raise _TransferFailure(_network_reason(e)) from None
            if not chunk:break
            consume(chunk)

def _winhttp_transfer(url,download,consume,cancel):
    """Windows Schannel trust store; HTTPS-only, explicitly validated redirects."""
    import ctypes
    from ctypes import wintypes as w
    dll=ctypes.WinDLL("winhttp.dll",use_last_error=True,winmode=0x800)
    H=ctypes.c_void_p;P=ctypes.c_void_p;D=w.DWORD;B=w.BOOL;S=w.LPCWSTR
    def bind(name,result,*args):
        f=getattr(dll,name);f.restype=result;f.argtypes=list(args);return f
    op=bind("WinHttpOpen",H,S,D,S,S,D)
    con=bind("WinHttpConnect",H,H,S,w.WORD,D)
    req=bind("WinHttpOpenRequest",H,H,S,S,S,S,P,D)
    option=bind("WinHttpSetOption",B,H,D,P,D)
    timeout=bind("WinHttpSetTimeouts",B,H,w.INT,w.INT,w.INT,w.INT)
    send=bind("WinHttpSendRequest",B,H,S,D,P,D,D,ctypes.c_size_t)
    recv=bind("WinHttpReceiveResponse",B,H,P)
    query=bind("WinHttpQueryHeaders",B,H,D,S,P,ctypes.POINTER(D),ctypes.POINTER(D))
    read=bind("WinHttpReadData",B,H,P,D,ctypes.POINTER(D))
    close=bind("WinHttpCloseHandle",B,H)
    handles=[]
    def checked(value,step):
        if not value:
            code=ctypes.get_last_error()
            hint="Не удалось подтвердить защищённое соединение." if code in (12037,12038,12044,12045,12057,12157,12169,12170,12175,12179) else "Соединение не установлено или прервано."
            raise _TransferFailure(f"Windows HTTPS: {hint} ({step}, код {code}).")
        return value
    def retain(value,step):
        h=checked(value,step);handles.append(h);return h
    def setopt(h,key,value):
        v=D(value);checked(option(h,key,ctypes.byref(v),ctypes.sizeof(v)),"настройка HTTPS")
    def check_cancel():
        if cancel and cancel.is_set():raise InterruptedError("Загрузка отменена.")
    try:
        check_cancel()
        ses=retain(op("ECT-Perevody/"+VERSION,4,None,None,0),"сеанс")
        checked(timeout(ses,10000,15000,30000,30000),"тайм-аут")
        # TLS 1.2 (supported by Windows 10/11). No certificate-ignore flags.
        setopt(ses,84,0x800)
        for _ in range(6):
            check_cancel()
            if not source_allowed(url,download):raise ValueError("Неофициальный адрес обновления.")
            p=parse.urlsplit(url)
            target=(p.path or "/")+("?" + p.query if p.query else "")
            conn=retain(con(ses,p.hostname,443,0),"подключение")
            h=retain(req(conn,"GET",target,None,None,None,0x00800000),"HTTPS-запрос")
            setopt(h,63,1|2|4) # no automatic cookies, redirects, or authentication
            header="Cache-Control: no-cache\r\n"
            checked(send(h,header,len(header),None,0,0,0),"отправка")
            checked(recv(h,None),"ответ")
            status=D();length=D(ctypes.sizeof(status))
            checked(query(h,19|0x20000000,None,ctypes.byref(status),ctypes.byref(length),None),"HTTP-статус")
            if status.value in (301,302,303,307,308):
                n=D(0);query(h,33,None,None,ctypes.byref(n),None) # WINHTTP_QUERY_LOCATION
                if not n.value or n.value>65536:raise ValueError("Некорректный адрес перенаправления.")
                location=ctypes.create_unicode_buffer(n.value//ctypes.sizeof(ctypes.c_wchar)+1)
                checked(query(h,33,None,location,ctypes.byref(n),None),"перенаправление")
                url=parse.urljoin(url,location.value)
                if not source_allowed(url,download):raise ValueError("Неофициальный адрес перенаправления.")
                close(handles.pop());close(handles.pop());continue
            if status.value!=200:
                raise UpdateNetworkError(f"Сервер обновлений вернул HTTP {status.value}.")
            buf=ctypes.create_string_buffer(65536)
            while True:
                check_cancel()
                got=D(0)
                checked(read(h,buf,len(buf),ctypes.byref(got)),"чтение")
                if not got.value:return
                consume(buf.raw[:got.value])
        raise ValueError("Слишком много перенаправлений.")
    finally:
        for h in reversed(handles):close(h)

def _transfer(url,download,consume,reset,cancel=None):
    try:
        _urllib_transfer(url,download,consume,cancel)
    except _TransferFailure as first:
        if cancel and cancel.is_set():raise InterruptedError("Загрузка отменена.") from None
        if os.name!="nt":raise UpdateNetworkError(str(first)) from None
        # Retry only a read-only GET after a transport failure. Discard partial bytes.
        reset()
        try:_winhttp_transfer(url,download,consume,cancel)
        except _TransferFailure as second:
            raise UpdateNetworkError(str(first)+" "+str(second)+" Проверьте дату Windows, сеть и сертификаты.") from None

def check():
    data=bytearray()
    def consume(chunk):
        if len(data)+len(chunk)>32768:raise ValueError("Манифест слишком велик.")
        data.extend(chunk)
    _transfer(MANIFEST,False,consume,data.clear)
    return parse_manifest(json.loads(data))
