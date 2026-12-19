"""Read-only discovery across the two recognized ECT channels; retention/upload stay isolated."""
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("anchor "+a[:100])
    return s.replace(a,b,1)

def patch_drive(s):
    s=once(s,'TAG="ect-perevody-beta"','TAG="ect-perevody-beta"\nLIBRARY_TAGS=("ect-perevody","ect-perevody-beta")')
    a=s.index('    def recordings(self):')
    b=s.index('    def permissions(self,url):',a)
    s=s[:a]+'''    def library_folders(self,tag):
        if tag not in LIBRARY_TAGS:raise ValueError("Неизвестный тип папки.")
        query=("trashed = false and mimeType = 'application/vnd.google-apps.folder' "
               f"and appProperties has {{ key='app' and value='{tag}' }}")
        return [f["id"] for f in self.list(query)
                if f.get("id") and not f.get("trashed") and
                f.get("mimeType")=="application/vnd.google-apps.folder" and
                (f.get("appProperties") or {}).get("app")==tag]
    def library_valid(self,f,folder,tag):
        props=f.get("appProperties") or {}
        date=props.get("recordedDate")
        try:valid_date=dt.date.fromisoformat(date).isoformat()==date
        except (ValueError,TypeError):valid_date=False
        return bool(tag in LIBRARY_TAGS and valid_date and not f.get("trashed") and
                    f.get("id") and f.get("mimeType")=="video/mp4" and
                    props.get("app")==tag and folder in (f.get("parents") or []))
    def recordings(self):
        # Both channels use the same OAuth client; only files within recognized app folders
        # are returned, never an arbitrary scan of someone's entire Drive.
        items={}
        for tag in LIBRARY_TAGS:
            for folder in self.library_folders(tag):
                query=(f"trashed = false and '{qs(folder)}' in parents and mimeType = 'video/mp4' "
                       f"and appProperties has {{ key='app' and value='{tag}' }}")
                for f in self.list(query):
                    if self.library_valid(f,folder,tag):
                        items[f["id"]]=dict(f,channel="TEST" if tag==TAG else "Основная")
        return sorted(items.values(),key=lambda f:((f.get("appProperties") or {}).get("recordedDate",""),f.get("name",""),f["id"]),reverse=True)
    def library_data(self):
        records=self.recordings()
        account=""
        try:
            account=str((self.json_call(API+"/about?fields=user(emailAddress)").get("user") or {}).get("emailAddress") or "")
        except Exception:pass # Optional account label may not prevent access to recordings.
        return dict(records=records,account=account)
    def checked_recording(self,file_id,include_library=False):
        # Manual sharing checks current membership for the particular channel, not the
        # beta cleanup folder. No access is opened merely by listing/copying.
        url=API+"/files/"+up.quote(file_id,safe="")
        f=self.json_call(url+"?fields=id,name,mimeType,parents,appProperties,trashed,webViewLink,resourceKey")
        tag=(f.get("appProperties") or {}).get("app")
        if not include_library and tag!=TAG:raise RuntimeError("Операция разрешена только для тестовой записи.")
        if f.get("id")!=file_id or tag not in LIBRARY_TAGS or not any(
                self.library_valid(f,folder,tag) for folder in self.library_folders(tag)):
            raise RuntimeError("Файл удалён либо не является записью этой программы.")
        return url,f
'''+s[b:]
    s=once(s,"def get_share_link(self,file_id,enable=False):","def get_share_link(self,file_id,enable=False,include_library=False):")
    s=s.replace("self.checked_recording(file_id)","self.checked_recording(file_id,include_library)")
    compile(s,'drive.py','exec')
    return s
