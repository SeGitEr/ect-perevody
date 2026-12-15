# Source inserted into ect_drive. No new DLLs or Python dependencies.
class TransportFailure(TransientNetworkError):
    """Transport failure, distinct from completed HTTP errors."""

class NetworkSecurityError(RuntimeError):
    pass

def _google_target(url):
    # Never forward OAuth secrets or session URLs to an untrusted redirect.
    try:
        u=up.urlsplit(url)
        if u.scheme!="https" or u.hostname not in ("www.googleapis.com","googleapis.com","oauth2.googleapis.com") or u.port not in (None,443) or u.username or u.password or u.fragment:
            raise ValueError()
        return u.hostname,(u.path or "/")+("?" + u.query if u.query else "")
    except (ValueError,TypeError):
        raise NetworkSecurityError("Неподдерживаемый адрес Google API.") from None

class _NoRedirect(ur.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def _urllib_raw(url,method,data,headers):
    _google_target(url)
    req=ur.Request(url,data=data,headers=headers or {},method=method)
    opener=ur.build_opener(_NoRedirect())
    try:
        with opener.open(req,timeout=35) as r:return r.status,dict(r.headers.items()),r.read()
    except ue.HTTPError as e:
        try:return e.code,dict(e.headers.items()),e.read(16384)
        finally:e.close()
    except (ue.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as e:
        cause=getattr(e,"reason",e)
        if isinstance(cause,ssl.SSLCertVerificationError):
            raise NetworkSecurityError("OpenSSL: не удалось подтвердить сертификат Google. Проверьте дату Windows и обновления сертификатов.") from None
        code=getattr(cause,"winerror",None) or getattr(cause,"errno",None)
        kind=("SSL/TLS: соединение неожиданно закрыто" if isinstance(cause,ssl.SSLEOFError) else "Истекло время ожидания" if isinstance(cause,TimeoutError) else "Соединение прервано")
        raise TransportFailure("OpenSSL: "+kind+(f" (код {code})" if isinstance(code,int) else "")) from None

def _winhttp_raw(url,method,data,headers):
    """Synchronous WinHTTP HTTPS, TLS 1.2, no redirects and no insecure flags."""
    host,target=_google_target(url)
    if os.name!="nt":raise TransportFailure("WinHTTP доступен только в Windows.")
    from ctypes import wintypes as w
    # Load the OS DLL by absolute system path; no search in the app directory.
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
    def check(value,step):
        if not value:
            code=ctypes.get_last_error()
            message=f"WinHTTP: {step} (код {code})"
            if code in (12037,12038,12044,12045,12057,12157,12169,12170,12175,12179):
                raise NetworkSecurityError(message+". Не удалось установить проверенное TLS-соединение.")
            raise TransportFailure(message)
        return value
    def retain(value,step):
        h=check(value,step);handles.append(h);return h
    def setopt(h,key,value):
        v=D(value);check(option(h,key,ctypes.byref(v),ctypes.sizeof(v)),"настройка HTTPS")
    try:
        # Automatic user/system proxy selection, including configured PAC, on Windows 8.1+.
        ses=retain(op("ECT-Perevody",4,None,None,0),"открытие сетевого сеанса")
        check(timeout(ses,10000,15000,35000,35000),"настройка тайм-аутов")
        setopt(ses,84,0x00000800) # WINHTTP_OPTION_SECURE_PROTOCOLS: TLS 1.2 only
        conn=retain(con(ses,host,443,0),"подключение к Google")
        h=retain(req(conn,method,target,None,None,None,0x00800000),"создание HTTPS-запроса")
        setopt(h,63,1|2|4) # disable cookies, redirects and automatic authentication
        # No OS account credentials are sent. OAuth uses the explicit Authorization header.
        parts=[]
        for k,v in (headers or {}).items():
            if not isinstance(k,str) or not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9-]+",k) or any(ord(c)<32 or ord(c)>126 for c in v):
                raise NetworkSecurityError("Недопустимый заголовок Google API.")
            parts.append(k+": "+v+"\r\n")
        hdr="".join(parts)
        body=data if data is not None else b""
        if not isinstance(body,bytes):raise TypeError("Expected bytes")
        buffer=ctypes.create_string_buffer(body) if body else None
        check(send(h,hdr or None,len(hdr),buffer,len(body),len(body),0),"отправка запроса")
        check(recv(h,None),"получение ответа Google")
        # Numeric HTTP status, then raw headers+CRLF (308 is not followed).
        status=D();n=D(ctypes.sizeof(status))
        check(query(h,19|0x20000000,None,ctypes.byref(status),ctypes.byref(n),None),"код ответа")
        n=D(0);query(h,22,None,None,ctypes.byref(n),None)
        if not n.value or n.value>262144:raise TransportFailure("WinHTTP: не получены заголовки ответа.")
        raw=ctypes.create_unicode_buffer(n.value//ctypes.sizeof(ctypes.c_wchar)+1)
        check(query(h,22,None,raw,ctypes.byref(n),None),"заголовки ответа")
        response_headers={}
        for line in raw.value.split("\r\n")[1:]:
            k,sep,v=line.partition(":")
            if sep:response_headers[k.strip()]=v.strip()
        chunks=[];total=0;buf=ctypes.create_string_buffer(65536)
        while True:
            got=D(0)
            check(read(h,buf,len(buf),ctypes.byref(got)),"чтение ответа Google")
            if not got.value:break
            total+=got.value
            if total>16*1024*1024:raise RuntimeError("Слишком большой ответ Google.")
            chunks.append(buf.raw[:got.value])
        return status.value,response_headers,b"".join(chunks)
    finally:
        for h in reversed(handles):close(h)

def _response(status,headers,body):
    if status in (200,201,204,308) or 200<=status<300:return status,headers,body
    reason=""
    try:
        err=json.loads(body[:16384]).get("error")
        reason=err if isinstance(err,str) else ((err or {}).get("errors") or [{}])[0].get("reason","")
    except Exception:pass
    if status in (408,429,500,502,503,504) or reason in ("rateLimitExceeded","userRateLimitExceeded","backendError"):
        raise TransientNetworkError(f"Временная ошибка Google (HTTP {status}).")
    raise DriveHTTPError(status,reason)

# Prefer existing connection path. On a genuine transport failure, use native
# Windows TLS for subsequent requests. Never replay a mutating request blindly:
# upload code checks the confirmed range, and later queue attempts check identity.
_native_selected=False
def request(url,method="GET",data=None,headers=None):
    global _native_selected
    _google_target(url)
    if _native_selected:
        return _response(*_winhttp_raw(url,method,data,headers))
    try:
        response=_urllib_raw(url,method,data,headers)
    except TransportFailure as e:
        if os.name!="nt":raise
        _native_selected=True
        if method not in ("GET","HEAD"):
            raise TransportFailure(str(e)+". Переключились на Windows TLS; повторим после проверки состояния операции.") from None
        # Read-only operation can safely be requested again.
        response=_winhttp_raw(url,method,data,headers)
    return _response(*response)
