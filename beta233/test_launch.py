"""Windows GUI test of the default launch, opt out and safe running upgrade."""
import ctypes, os, subprocess, sys, tempfile, time
from pathlib import Path
from ctypes import wintypes

setup=Path(sys.argv[1]).resolve()
kernel=ctypes.WinDLL("kernel32",use_last_error=True)
kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
kernel.OpenProcess.restype=wintypes.HANDLE
kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
kernel.WaitForSingleObject.restype=wintypes.DWORD
kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
kernel.CloseHandle.argtypes=[wintypes.HANDLE]
kernel.TerminateProcess.argtypes=[wintypes.HANDLE,wintypes.UINT]
def install(mode,target,report):
    p=subprocess.run([str(setup),mode,str(target),str(report)],timeout=420)
    data=report.read_text(encoding="utf-8-sig") if report.exists() else "missing report"
    if p.returncode or not data.startswith("OK"):
        log=Path(tempfile.gettempdir())/"ECT-Perevody-Aurora-Beta-setup.log"
        if log.exists():print(log.read_text(encoding="utf-8-sig",errors="replace")[-14000:],flush=True)
        raise AssertionError((p.returncode,data))
with tempfile.TemporaryDirectory(prefix="ECT-launch-CI-") as root:
    root=Path(root);target=root/"Установка";report=root/"gui.txt";ready=Path(str(report)+".ready")
    install("--ci-ui-launch",target,report)
    until=time.monotonic()+80
    pid=None
    while time.monotonic()<until:
        if ready.exists():
            try:pid=int(ready.read_text(encoding="utf-8"));break
            except ValueError:pass
        time.sleep(.25)
    assert pid is not None,"Installer exited but the default-launch application never opened"
    handle=kernel.OpenProcess(0x00100000|0x1000|0x0001,False,pid)
    assert handle,"Launched application not running"
    try:
        assert kernel.WaitForSingleObject(handle,0)==258,"Application exited unexpectedly"
        print("GUI_INSTALLER_CLOSED_AND_DEFAULT_LAUNCH_WINDOW_VISIBLE",flush=True)
        install("--ci-upgrade",target,root/"upgrade.txt")
        assert kernel.WaitForSingleObject(handle,10000)==0,"Application remained open after upgrade"
        code=wintypes.DWORD()
        assert kernel.GetExitCodeProcess(handle,ctypes.byref(code)) and code.value==0,code.value
        assert (target/"ECT_Perevody_Beta.exe").is_file() and not list(root.glob(".ECT-backup-*")) and not list(root.glob(".ECT-stage-*"))
        print("RUNNING_APPLICATION_COOPERATIVE_SHUTDOWN_AND_UPGRADE_OK",flush=True)
    finally:
        if kernel.WaitForSingleObject(handle,0)==258:
            kernel.TerminateProcess(handle,1);kernel.WaitForSingleObject(handle,10000)
        kernel.CloseHandle(handle)
    other=root/"Без запуска";report=root/"optout.txt"
    install("--ci-ui-install",other,report)
    time.sleep(3)
    assert not Path(str(report)+".ready").exists(),"Explicit launch opt-out ignored"
    print("GUI_INSTALL_COMPLETED_WITH_LAUNCH_OPT_OUT_OK",flush=True)
