from pathlib import Path
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def patch_setup(s):return s.replace('\r\n','\n').replace('2.3.4','2.3.5')
def patch_app(s):
    here=Path(__file__).parent
    s=once(s,'\ndef glyph(name,color):','\n'+(here/'monitors.inc').read_text(encoding='utf-8')+'\n\ndef glyph(name,color):')
    s=once(s,'    def start_record(self):\n', (here/'main.inc').read_text(encoding='utf-8')+'\n    def start_record(self):\n')
    s=once(s,'        if not self.refresh_disk():\n            QMessageBox.warning(self,"Мало места"', '''        if getattr(self,"record_display_busy",False):return
        try:
            if not self.validate_record_display():return
        except Exception as exc:
            QMessageBox.warning(self,"Выбор монитора",str(exc));return
        if not self.refresh_disk():
            QMessageBox.warning(self,"Мало места"''')
    s=once(s,'or self.diagnostic_busy or getattr(self,"tour_open",False)', 'or getattr(self,"record_display_busy",False) or self.diagnostic_busy or getattr(self,"tour_open",False)')
    s=once(s,'    def show_snapshot_menu(self):\n        if getattr(self,"shutdown_requested",False):return','    def show_snapshot_menu(self):\n        if getattr(self,"shutdown_requested",False) or getattr(self,"record_display_busy",False):return')
    s=once(s,'    def toggle_window(self):\n        if not getattr(self,"shot_busy",False):super().toggle_window()', '    def toggle_window(self):\n        if not getattr(self,"shot_busy",False) and not getattr(self,"record_display_busy",False):super().toggle_window()')
    s=once(s,'\ndef run():\n',''+(here/'check.inc').read_text(encoding='utf-8')+'\ndef run():\n    if len(sys.argv)>2 and sys.argv[1]=="--monitor-check":return monitor_ui_check(sys.argv[2])\n')
    compile(s,'aurora.py','exec');return s
