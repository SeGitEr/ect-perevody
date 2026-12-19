SETUP_KEY="Local\\ECT-Perevody-Aurora-Beta"

def setup_in_progress():
    if sys.platform!="win32":return False
    k=ctypes.windll.kernel32;k.OpenMutexW.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_wchar_p];k.OpenMutexW.restype=ctypes.c_void_p
    k.CloseHandle.argtypes=[ctypes.c_void_p];k.CloseHandle.restype=ctypes.c_int
    handle=k.OpenMutexW(0x00100000,False,SETUP_KEY+"-setup-lock")
    if handle:k.CloseHandle(handle);return True
    return False

class SetupShutdown:
    """Cooperative, channel- and PID-specific Windows shutdown signal."""
    def __init__(self,window):
        self.window=window;self.handle=None;self.requested=False
        if sys.platform!="win32":return
        k=ctypes.windll.kernel32;self.k=k
        k.CreateEventW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_wchar_p];k.CreateEventW.restype=ctypes.c_void_p
        k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32];k.WaitForSingleObject.restype=ctypes.c_uint32
        k.CloseHandle.argtypes=[ctypes.c_void_p];k.CloseHandle.restype=ctypes.c_int
        self.handle=k.CreateEventW(None,False,False,SETUP_KEY+"-close-"+str(os.getpid()))
        if not self.handle:return
        self.timer=QTimer(window);self.timer.timeout.connect(self.poll);self.timer.start(250);QApplication.instance().aboutToQuit.connect(self.close)
    def close(self):
        if self.handle:self.k.CloseHandle(self.handle);self.handle=None
    def poll(self):
        w=self.window
        if not self.requested:
            if not self.handle or self.k.WaitForSingleObject(self.handle,0)!=0:return
            self.requested=True;w.shutdown_requested=True
            w.unregister_hotkeys()
            for timer in (w.cloud_timer,w.update_timer_check):timer.stop()
            for cancel in (w.auth_cancel,w.update_cancel,w.cleanup_cancel):
                if cancel is not None:cancel.set()
            w.status.setText("Обновление · сохраняем данные и закрываем программу…")
        if w.starting:return
        if w.recorder and not w.saving:w.stop_record()
        if any((w.recorder,w.saving,w.busy,w.update_busy,w.recovering,w.diagnostic_busy,w.settings_open,w.shot_busy,w.shot_menu_open,getattr(w,"library_open",False),getattr(w,"tour_open",False),QApplication.activeModalWidget())):return
        w.unregister_hotkeys();w.panel.hide();w.tray.hide();self.timer.stop();QApplication.instance().quit()

