def map_capture_displays(bounds_list,native,qt_screens):
    """MSS rectangles are authoritative. Qt screen association is presentation-only.

    qt_screens: (object, name, logical (x,y,w,h), device pixel ratio, primary).
    Return all distinct valid capture rectangles, even if Qt names/count do not match.
    """
    bounds_list=list(dict.fromkeys(tuple(b) for b in bounds_list if b[2]>0 and b[3]>0))
    native={display_id(k):tuple(v) for k,v in native.items()}
    out=[];used_numbers=set()
    for pos,bounds in enumerate(bounds_list,1):
        names=[n for n,b in native.items() if b==bounds]
        by_name=[s for s in qt_screens if display_id(s[1]) in names]
        x,y,w,h=bounds
        # Windows Qt keeps monitor origins in native units; sizes may be DPI scaled.
        by_geometry=[s for s in qt_screens if s[2][:2]==(x,y) and
                     (abs(s[2][2]*s[3]-w)<=2 and abs(s[2][3]*s[3]-h)<=2 or s[2][2:]==(w,h))]
        if len(by_name)==1:match=by_name[0]
        elif len(by_geometry)==1:match=by_geometry[0]
        elif len(bounds_list)==len(qt_screens)==1:match=qt_screens[0]
        else:match=None
        nums=[int(m.group(1)) for n in names if (m:=re.fullmatch(r"display(\d+)",n))]
        if not nums and match:
            m=re.fullmatch(r"display(\d+)",display_id(match[1]))
            if m:nums=[int(m.group(1))]
        out.append((match[0] if match else None,bounds,nums[0] if len(nums)==1 else None,(x,y)==(0,0)))
    # Reserve actual Windows display numbers before assigning fallback numbers.
    reserved={d[2] for d in out if d[2] is not None}
    result=[]
    for screen,bounds,number,primary in out:
        if number is None or number in used_numbers:
            number=1
            while number in reserved or number in used_numbers:number+=1
        used_numbers.add(number)
        result.append((screen,bounds,number,primary))
    return sorted(result,key=lambda d:d[2])

def recording_displays():
    screens=QApplication.screens();primary=QApplication.primaryScreen()
    with old.mss.MSS() as sct:
        mss_bounds=[tuple(m[k] for k in ("left","top","width","height")) for m in sct.monitors[1:]]
        try:native=native_display_bounds()
        except Exception:native={}
    qt=[]
    for screen in screens:
        g=screen.geometry()
        qt.append((screen,screen.name(),(g.x(),g.y(),g.width(),g.height()),screen.devicePixelRatio(),screen==primary))
    out=map_capture_displays(mss_bounds,native,qt)
    if not out:raise RuntimeError("Устройство захвата не обнаружило ни одного монитора.")
    return out

