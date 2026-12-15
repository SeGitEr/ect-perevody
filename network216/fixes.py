from pathlib import Path
def drive(s):
    start=s.index('def request(url,method=')
    end=s.index('def safe_session(',start)
    s=s[:start]+Path(__file__).with_name('native.py').read_text(encoding='utf-8')+'\n'+s[end:]
    marker='    def connected(self):'
    assert s.count(marker)==1
    return s.replace(marker,'    def transport_name(self):return "Windows TLS" if _native_selected else "OpenSSL"\n'+marker)
def aurora(s):
    marker='def run():\n    if len(sys.argv)>2 and sys.argv[1]=="--footer-check":'
    assert s.count(marker)==1
    s=s.replace('        self.quota_label.setText(" · ".join(parts))','        transport=getattr(self.drive,"transport_name",lambda:"")()\n        if transport=="Windows TLS":parts.append("Windows TLS")\n        self.quota_label.setText(" · ".join(parts))' )
    marker2='        self.link_status.setText(f"Облачных записей: {len(records)}.'
    assert s.count(marker2)==1
    s=s.replace(marker2,'        self.cloud_status_update("Google Drive: подключён"+(" · Windows TLS" if self.drive.transport_name()=="Windows TLS" else ""))\n'+marker2)
    return s.replace(marker,'''def network_check(path):
    # Public unauthenticated requests, no local tokens or user data.
    import json
    import ect_drive
    results={}
    for key,url,method,data,headers in (("Drive",ect_drive.API+"/about?fields=storageQuota","GET",None,{}),("OAuth",ect_drive.TOKEN,"POST",b"grant_type=diagnostic_invalid",{"Content-Type":"application/x-www-form-urlencoded"})):
        for name,fn in (("OpenSSL",ect_drive._urllib_raw),("WinHTTP",ect_drive._winhttp_raw)):
            try:
                status,_,_=fn(url,method,data,headers)
                results[key+" "+name]={"http":status}
            except Exception as e:results[key+" "+name]={"error":str(e) if isinstance(e,(ect_drive.TransportFailure,ect_drive.NetworkSecurityError)) else type(e).__name__}
    Path(path).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    return 0

def run():
    if len(sys.argv)>2 and sys.argv[1]=="--network-check":return network_check(sys.argv[2])
    if len(sys.argv)>2 and sys.argv[1]=="--footer-check":''')
