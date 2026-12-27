# TEST 2.4.0: immutable completed capture segments and verified finalization.
SEGMENT_SECONDS=30

def secure_publish(src,dst):
    """Never overwrite a different recording, including a race after selection."""
    if os.name=='nt':os.rename(src,dst) # Windows fails if destination exists
    else:
        os.link(src,dst);src.unlink()

def video_sources(folder):
    folder=Path(folder)
    files=sorted(p for p in folder.glob('screen-*.avi') if re.fullmatch(r'screen-\d{6}\.avi',p.name) and not p.is_symlink() and p.is_file() and p.stat().st_size>100)
    if files:return files
    for p in (folder/'screen.avi',folder/'screen.partial.avi'):
        if p.is_file() and not p.is_symlink() and p.stat().st_size>100:return [p]
    return []

def capture_input(folder):
    files=video_sources(folder)
    if not files:raise RuntimeError('Не найдены завершённые фрагменты видео. Исходники сохранены.')
    if len(files)==1:return ['-i',str(files[0])]
    listing=Path(folder)/'segments.txt'
    # Only strictly validated ASCII basenames can enter the concat list.
    listing.write_text(''.join("file '"+p.name+"'\n" for p in files),encoding='ascii')
    return ['-f','concat','-safe','1','-i',str(listing)]

def validate_mp4(path,ffmpeg=None):
    ffmpeg=ffmpeg or Path(sys._MEIPASS)/'ffmpeg.exe'
    path=Path(path)
    if not path.is_file() or path.stat().st_size<128:raise RuntimeError('MP4 не создан или пуст.')
    # Decode a frame to verify video, then scan packet structure with no re-encoding.
    base=[str(ffmpeg),'-hide_banner','-v','error','-xerror','-i',str(path),'-map','0:v:0']
    for args in (['-frames:v','1','-f','null','-'],['-map','0:a?','-c','copy','-f','null','-']):
        r=subprocess.run(base+args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if r.returncode:raise RuntimeError('Не удалось проверить целостность MP4. Исходники сохранены.')

def writable_location(path):
    import tempfile
    path=Path(path);path.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix='.ect-check-',dir=path) as f:f.write(b'ECT');f.flush()

def preflight(config,root,ffmpeg):
    if not Path(ffmpeg).is_file():return 'Компонент сохранения видео отсутствует. Переустановите TEST.'
    try:
        writable_location(config['folder']);writable_location(Path(root)/'temp')
        if min(free_space(config['folder']),free_space(root))<250_000_000:return 'Недостаточно свободного места для записи (минимум 250 МБ).'
    except (OSError,ValueError,KeyError):return 'Нет доступа к папке записи или временным файлам. Выберите доступную папку.'
    return None

