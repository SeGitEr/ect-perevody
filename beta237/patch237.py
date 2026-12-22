from pathlib import Path
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def patch_setup(s):return s.replace('\r\n','\n').replace('2.3.6','2.3.7')
def patch_app(s):
    here=Path(__file__).parent
    i=s.index('\ndef glyph(name,color):')
    s=s[:i]+'\n'+(here/'desktop.inc').read_text(encoding='utf-8')+'\n'+s[i:]
    a=s.index('    def pick_region(self):\n',s.index('    def primary_region(self):\n'))
    b=s.index('    def start_record(self):\n',a)
    s=s[:a]+(here/'main.inc').read_text(encoding='utf-8')+'\n'+s[b:]
    s=once(s,'        result={"ok":True,"actual_monitor_count":len(actual),','''        native=DesktopRegionSession(actual)
        native.start()
        assert len(native.panes)==(1 if native.fallback else len(actual))
        if not native.fallback:assert all(pane_physical_bounds(p)==p.bounds for p in native.panes)
        cancelled=[];native.finished.connect(lambda r,e:cancelled.append((r,e)));native.end(None);assert cancelled==[(None,None)] and not native.panes
        session=DesktopRegionSession(fixtures)
        session.first=(-100,-100);session.move((100,100));assert session.region==(-100,-100,201,201)
        results=[];session.finished.connect(lambda r,e:results.append((r,e)));session.commit((100,100));assert results==[((-100,-100,201,201),None)]
        result={"ok":True,"desktop_area_no_chooser":True,"cross_monitor_selection":True,"native_overlay":not native.fallback,"actual_monitor_count":len(actual),''')
    compile(s,'aurora.py','exec');return s
