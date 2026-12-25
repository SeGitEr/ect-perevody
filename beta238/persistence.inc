def record_target_path():
    # The user's existing per-channel LocalAppData root; never the install folder.
    return Path(old.ROOT)/"recording-target.json"

def record_target_rect(value):
    if not isinstance(value,(list,tuple)) or len(value)!=4 or any(type(v) is not int for v in value):raise ValueError("Invalid rectangle")
    x,y,w,h=value
    if w<4 or h<4 or max(abs(x),abs(y),w,h)>1000000:raise ValueError("Invalid rectangle size")
    return x,y,w,h

def record_target_normalize(data):
    if not isinstance(data,dict) or type(data.get("version")) is not int or data["version"]!=1:raise ValueError("Unknown record target format")
    region=record_target_rect(data.get("region"))
    mode=data.get("mode")
    if mode=="full":return {"version":1,"mode":mode,"region":region}
    if mode!="area":raise ValueError("Invalid record mode")
    raw_layout=data.get("layout")
    if not isinstance(raw_layout,(list,tuple)) or not 1<=len(raw_layout)<=64:raise ValueError("Invalid layout")
    layout=tuple(sorted(record_target_rect(r) for r in raw_layout))
    x,y,w,h=desktop_bounds(layout);a,b,c,d=region
    if not (x<=a and y<=b and a+c<=x+w and b+d<=y+h):raise ValueError("Region outside saved desktop")
    return {"version":1,"mode":mode,"region":region,"layout":layout}

def write_record_target(path,data):
    import tempfile
    data=record_target_normalize(data)
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);temp=None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,prefix=".recording-target-",suffix=".tmp",delete=False) as f:
            temp=Path(f.name);json.dump(data,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp is not None and temp.exists():
            try:temp.unlink()
            except OSError:pass

def read_record_target(path):
    path=Path(path)
    if not path.exists():return None
    with path.open("r",encoding="utf-8") as f:
        return record_target_normalize(json.loads(f.read(65537)))

def record_target_matches(data,displays):
    if data["mode"]=="full":return any(d[1]==data["region"] for d in displays)
    return tuple(sorted(d[1] for d in displays))==data["layout"]
