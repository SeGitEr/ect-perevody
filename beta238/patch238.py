"""Preserve the last confirmed recording target between launches."""
import ast
from pathlib import Path

def once(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f"anchor {a[:150]!r}: {s.count(a)}")
    return s.replace(a,b)

def patch_setup(s):return s.replace('2.3.7','2.3.8')

def patch_app(s):
    here=Path(__file__).parent
    s=once(s,'\ndef glyph(name,color):','\n'+(here/'persistence.inc').read_text(encoding='utf-8')+'\n\ndef glyph(name,color):')
    s=once(s,'    def can_select_record_region(self):\n',(here/'main.inc').read_text(encoding='utf-8')+'\n    def can_select_record_region(self):\n')
    s=once(s,'            self.status.setText(f"● Монитор {number} · весь экран · {bounds[2]} × {bounds[3]}")','            self.status.setText(f"● Монитор {number} · весь экран · {bounds[2]} × {bounds[3]}")\n            self.remember_record_target()')
    s=once(s,'            self.status.setText(f"● Область · {region[2]} × {region[3]}")','            self.status.setText(f"● Область · {region[2]} × {region[3]}")\n            self.remember_record_target()')
    s=once(s,'    def validate_record_display(self):\n        displays=recording_displays()', '    def validate_record_display(self):\n        if getattr(self,"record_target_needs_selection",False):\n            QMessageBox.warning(self,"Запись","Сохранённая область недоступна. Выберите область или экран заново.");return False\n        displays=recording_displays()')
    # Restore only after base initialization, status label and all controls are ready.
    tree=ast.parse(s)
    main=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Main')
    init=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='__init__')
    assert not isinstance(init.body[-1],(ast.Return,ast.Raise))
    lines=s.splitlines(keepends=True);lines.insert(init.end_lineno,'        self.restore_record_target()\n');s=''.join(lines)
    s=once(s,'\ndef run():\n','\n'+(here/'runtime_check.inc').read_text(encoding='utf-8')+'\n\ndef run():\n    if len(sys.argv)>2 and sys.argv[1] in ("--region-check-write","--region-check-read","--region-check-full","--region-check-read-full"):return recording_target_check(sys.argv[1],sys.argv[2])\n')
    compile(s,'aurora.py','exec')
    return s
