"""Install through the real GUI, then update a running test application."""
import subprocess,sys,tempfile,time,hashlib
from pathlib import Path
setup=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix="ECT-shutdown-CI-") as root:
    root=Path(root);target=root/"Установка";report=root/"gui.txt"
    result=subprocess.run([str(setup),"--ci-ui-install",str(target),str(report)],timeout=420)
    assert result.returncode==0 and report.read_text(encoding="utf-8-sig")=="OK",report.read_text(encoding="utf-8-sig")
    print("GUI_INSTALL_COMPLETED_AND_CLOSED",flush=True)
    exe=target/"ECT_Perevody_Beta.exe";ready=root/"ready.txt";report=root/"upgrade.txt"
    proc=subprocess.Popen([str(exe),"--shutdown-fixture",str(ready)],cwd=str(target))
    try:
        until=time.monotonic()+80
        while not ready.exists() and proc.poll() is None and time.monotonic()<until:time.sleep(.25)
        assert ready.exists() and proc.poll() is None,proc.poll()
        result=subprocess.run([str(setup),"--ci-upgrade",str(target),str(report)],timeout=420)
        if result.returncode:
            log=Path(tempfile.gettempdir())/"ECT-Perevody-Aurora-Beta-setup.log"
            print("Fixture PID",proc.pid,"poll",proc.poll(),"ready PID",ready.read_text(encoding="utf-8"),flush=True)
            print(log.read_text(encoding="utf-8-sig",errors="replace")[-18000:],flush=True)
        assert result.returncode==0 and report.read_text(encoding="utf-8-sig").startswith("OK"),report.read_text(encoding="utf-8-sig")
        assert proc.wait(timeout=10)==0
        assert exe.is_file() and not list(root.glob(".ECT-backup-*")) and not list(root.glob(".ECT-stage-*"))
        print("RUNNING_APPLICATION_COOPERATIVE_SHUTDOWN_AND_UPGRADE_OK",flush=True)
    finally:
        if proc.poll() is None:proc.terminate();proc.wait(timeout=10)
