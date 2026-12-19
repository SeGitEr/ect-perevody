from pathlib import Path
HERE=Path(__file__).parent
def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:160]!r}: {s.count(a)}")
    return s.replace(a,b)
def patch_app(s):
    s=once(s,'QLinearGradient,QConicalGradient','QLinearGradient,QConicalGradient,QRadialGradient')
    a=s.index('class RibbonFrame(QFrame):');b=s.index('class ButtonHalo(QWidget):',a)
    s=s[:a]+(HERE/'visual.inc').read_text(encoding='utf-8')+'\n'+s[b:]
    s=once(s,'class Main(old.MainWindow):',(HERE/'shutdown.inc').read_text(encoding='utf-8')+'\nclass Main(old.MainWindow):')
    s=once(s,'self._icon_buttons=[];self._ribbon_frames=[];self._button_halos=[];self.visual_phase=0.','self._icon_buttons=[];self._ribbon_frames=[];self._button_halos=[];self._ambient_canvases=[];self.visual_phase=0.;self.snow_phase=0.;self.shutdown_requested=False')
    s=once(s,'content=QWidget();content.setObjectName("Content");outer=QVBoxLayout(content);','content=AmbientCanvas(self);content.setObjectName("Content");outer=QVBoxLayout(content);')
    s=once(s,'body=QWidget();body.setObjectName("Content");layout=QVBoxLayout(body);','body=AmbientCanvas(self,not self.page_scrollers);body.setObjectName("Content");layout=QVBoxLayout(body);')
    s=once(s,';top.addWidget(self.render_btn)','')
    s=once(s,'row.addStretch(1)\n    window.site_btn','if hasattr(window,"render_btn"):row.addWidget(window.render_btn)\n    row.addStretch(1)\n    window.site_btn')
    s=once(s,'self.render_btn.setFixedSize(48,33)','self.render_btn.setFixedSize(64,34)')
    s=once(s,'self.render_btn.setText("HD" if enabled else "ECO")','self.render_btn.setText("HD" if enabled else "ECO")')
    s=once(s,'for frame in self._ribbon_frames:frame.update()','for frame in self._ribbon_frames:frame.update()\n        for canvas in self._ambient_canvases:canvas.update()')
    s=once(s,'self.visual_phase=(self.visual_phase+4.0)%360','self.visual_phase=(self.visual_phase+2.0)%360;self.snow_phase=(self.snow_phase+.6)%100000')
    s=once(s,'if theme in ("Neon Ribbon","Christmas Glow"):\n            for frame','if theme in ("Neon Ribbon","Christmas Glow"):\n            for canvas in self._ambient_canvases:\n                if canvas.isVisible():canvas.update()\n            for frame')
    s=once(s,'rect(4,11,16,10,2);q.drawArc(QRectF(8,3,11,14),0,180*16);line(8,10,8,8);circle(12,16,1)','rect(4,12,16,9,2);q.drawArc(QRectF(10,2,10,12),0,180*16);line(10,8,10,12);line(20,8,20,9);circle(12,16.5,1)\n    elif name=="access_ready":\n        rect(4,12,16,9,2);q.drawArc(QRectF(10,2,10,12),0,180*16);line(10,8,10,12);line(20,8,20,9);line(8,16,11,19);line(11,19,16,14)')
    s=once(s,'btn.setText("");set_icon(btn,ico,name)','if btn is self.share_btn:\n                ico="access_ready" if self.verified_file and self.verified_file==self.cloud_records.currentData() else "unlock"\n                btn.setToolTip("Доступ подтверждён · повторно проверить" if ico=="access_ready" else "Открыть доступ по ссылке")\n            btn.setText("");set_icon(btn,ico,name)')
    s=once(s,'self.link_field.clear();self.link_row.hide()','self.link_field.clear();self.link_row.hide()\n            if hasattr(self,"_icon_buttons"):self.refresh_icons()')
    s=once(s,'self.verified_file=file_id;self.link_field.setText(link);self.link_row.show()','self.verified_file=file_id;self.link_field.setText(link);self.link_row.show();self.refresh_icons()')
    for signature in ('start_record(self)','cloud_tick(self)','check_updates(self,manual=False)','start_update(self,upd)','offer_install(self)','offer_update(self)','open_settings(self)','show_snapshot_menu(self)','open_library(self)','start_cloud(self)'):
        s=once(s,'    def '+signature+':\n','    def '+signature+':\n        if getattr(self,"shutdown_requested",False):return\n')
    s=once(s,'    def work(self,fn,callback=None):\n        if self.busy','    def work(self,fn,callback=None):\n        if getattr(self,"shutdown_requested",False):return False\n        if self.busy')
    s=once(s,'self.update_busy=False;self.update_btn.setEnabled(True)\n        if kind=="download":','self.update_busy=False;self.update_btn.setEnabled(True)\n        if self.shutdown_requested:\n            if self.update_dialog:self.update_dialog.close();self.update_dialog=None\n            self.update_cancel=None;return\n        if kind=="download":')
    s=once(s,'    window=Main();window.show();QTimer.singleShot(900,window.maybe_tour);return app.exec()','    if setup_in_progress():return 0\n    window=Main();shutdown=SetupShutdown(window);window.show();QTimer.singleShot(900,lambda:None if window.shutdown_requested else window.maybe_tour());return app.exec()')
    # Test fixture uses the same real Main and named event, isolated user files.
    s=once(s,'\ndef run():\n','''\ndef shutdown_fixture(path):
    import tempfile
    app=QApplication(["shutdown-fixture","-platform","offscreen"]);app.setQuitOnLastWindowClosed(False)
    with tempfile.TemporaryDirectory() as td:
        old.ROOT=Path(td);old.CONFIG=old.ROOT/"config.json";old.DEFAULTS["folder"]=str(old.ROOT/"recordings")
        w=Main();w.cloud_timer.stop();w.update_timer_check.stop()
        w.start_cloud=lambda:None;w.check_updates=lambda *a:None
        shutdown=SetupShutdown(w);assert shutdown.handle
        Path(path).write_text(str(os.getpid()),encoding="utf-8")
        QTimer.singleShot(240000,app.quit);return app.exec()

def run():
    if len(sys.argv)>2 and sys.argv[1]=="--shutdown-fixture":return shutdown_fixture(sys.argv[2])
''')
    s=once(s,'assert window.render_btn.text()=="ECO" and window.start_btn.property("low_render")','assert window.render_btn.text()=="ECO" and window.start_btn.property("low_render") and window.render_btn.parentWidget() is window.footer')
    s=once(s,'window.cloud_records.clear()\n        window._start_snapshot("ellipse",screen);',"""assert window.display_verified_link("stable-fixture","https://drive.google.com/file/d/stable-fixture/view")
        assert "подтверждён" in window.share_btn.toolTip()
        window.invalidate_link();assert window.share_btn.toolTip()=="Открыть доступ по ссылке"
        window.cloud_records.clear()
        window._start_snapshot("ellipse",screen);""")
    compile(s,'aurora.py','exec')
    return s
