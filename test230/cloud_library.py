"""Small, dependency-free model for the ECT TEST Google Drive video library.

Only app-owned files are shown. API calls belong in the existing Drive worker,
not the Qt UI thread.
"""
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class CloudVideo:
    file_id: str
    name: str
    mime_type: str
    modified_time: str
    web_view_link: str
    size: int

def normalize_video(record):
    if not isinstance(record,dict):
        return None
    mime=str(record.get("mimeType") or "")
    name=str(record.get("name") or "")
    if mime not in ("video/mp4","video/webm","video/x-matroska") and not name.lower().endswith((".mp4",".webm",".mkv")):
        return None
    file_id=str(record.get("id") or "").strip()
    if not file_id or "/" in file_id or len(file_id)>256:
        return None
    link=str(record.get("webViewLink") or "")
    if not link.startswith("https://drive.google.com/"):
        link="https://drive.google.com/file/d/"+file_id+"/view"
    try:size=max(0,int(record.get("size") or 0))
    except (TypeError,ValueError):size=0
    return CloudVideo(file_id,name or "Без названия",mime,str(record.get("modifiedTime") or ""),link,size)

def filter_videos(records,query="",newest=True):
    query=str(query).casefold().strip()
    items=[item for row in records if (item:=normalize_video(row)) is not None]
    if query:
        items=[item for item in items if query in item.name.casefold()]
    return sorted(items,key=lambda item:(item.modified_time,item.name.casefold()),reverse=newest)

def list_query(page_token=None,page_size=100):
    """Drive files.list parameters; use existing authenticated session and appData scope."""
    if not isinstance(page_size,int) or not 1<=page_size<=1000:
        raise ValueError("Invalid page size")
    args={"q":"trashed = false and (mimeType = 'video/mp4' or mimeType = 'video/webm' or mimeType = 'video/x-matroska')",
          "fields":"nextPageToken,files(id,name,mimeType,modifiedTime,webViewLink,size,description)",
          "pageSize":page_size,"orderBy":"modifiedTime desc"}
    if page_token:
        args["pageToken"]=str(page_token)
    return args
