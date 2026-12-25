def download(update,progress,cancel):
    upd=parse_manifest(update)
    if not upd:raise ValueError("Версия не новее установленной.")
    if cancel.is_set():raise InterruptedError("Загрузка отменена.")
    root=Path(tempfile.mkdtemp(prefix="ECT-update-"))
    part=root/"setup.part";dest=root/f"ECT_Perevody_{upd['version']}_Beta_Setup.exe"
    try:
        with part.open("xb") as out:
            total=0
            def consume(chunk):
                nonlocal total
                if cancel.is_set():raise InterruptedError("Загрузка отменена.")
                total+=len(chunk)
                if total>upd["size"]:raise ValueError("Получен файл неверного размера.")
                out.write(chunk);progress(total*100//upd["size"])
            def reset():
                nonlocal total
                out.seek(0);out.truncate();total=0;progress(0)
            _transfer(upd["url"],True,consume,reset,cancel)
        verify_package(part,upd)
        if cancel.is_set():raise InterruptedError("Загрузка отменена.")
        os.replace(part,dest);return dest
    except BaseException:
        for p in (part,dest):p.unlink(missing_ok=True)
        try:root.rmdir()
        except OSError:pass
        raise
