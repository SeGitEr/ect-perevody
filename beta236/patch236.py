from pathlib import Path
import re
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def patch_setup(s):return s.replace('\r\n','\n').replace('2.3.5','2.3.6')
def patch_app(s):
    here=Path(__file__).parent
    start=s.index('def recording_displays():\n');end=s.index('def display_pixmap(bounds):\n',start)
    s=s[:start]+(here/'displays.inc').read_text(encoding='utf-8')+'\n'+s[end:]
    start=s.index('    def __init__(self,screen,bounds,pix):\n',s.index('class RecordingAreaOverlay'))
    end=s.index('    def mouseReleaseEvent',start)
    s=s[:start]+(here/'overlay.inc').read_text(encoding='utf-8')+s[end:]
    s=once(s,'if self.shutdown_requested or chosen not in recording_displays():raise RuntimeError("Конфигурация мониторов изменилась. Выберите экран заново.")','''if self.shutdown_requested:raise RuntimeError("Выбор области отменён.")
            current=next((d for d in recording_displays() if d[1]==bounds),None)
            if current is None:raise RuntimeError("Конфигурация мониторов изменилась. Выберите экран заново.")
            chosen=current;screen=chosen[0]''')
    s=once(s,'self.record_display=(screen.name(),bounds);self.region=region','self.record_display=bounds;self.region=region')
    s=once(s,'if not any((d[0].name(),d[1])==chosen for d in displays):','if not any(d[1]==chosen for d in displays):')
    s=once(s,'        screen=app.primaryScreen()\n        fixtures=[(screen,(0,0,1920,1080),1,True),(screen,(-2560,-200,2560,1440),2,False)]','''        screen=app.primaryScreen()
        fixtures=[(screen,(0,0,1920,1080),1,True),(None,(-2560,-200,2560,1440),2,False)]
        mapped=map_capture_displays([d[1] for d in fixtures],{},[(screen,"Qt-only name",(0,0,1920,1080),1,True)])
        assert len(mapped)==2 and mapped[1][0] is None
        fallback=RecordingAreaOverlay(None,fixtures[1][1],QPixmap(256,144))
        assert fallback.preview_fallback
        fallback.resize(1280,720);fallback.selection=QRect(50,20,100,60);fallback_selected=[]
        fallback.finished.connect(fallback_selected.append);fallback.save_selection()
        assert fallback_selected==[(-2460,-160,200,120)],fallback_selected''')
    s=once(s,'"native_preview":True,"second_monitor_selection":True','"native_preview":True,"unmatched_monitor_fallback":True,"second_monitor_selection":True')
    compile(s,'aurora.py','exec');return s
