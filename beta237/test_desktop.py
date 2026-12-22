import ast,sys
from pathlib import Path
s=(Path(sys.argv[1])/'aurora.py').read_text(encoding='utf-8');tree=ast.parse(s)
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('desktop_bounds','desktop_selection')]
ns={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'desktop','exec'),ns)
a=(-1366,0,1366,768);b=(0,0,2560,1440);c=(0,-1080,1920,1080)
f=ns['desktop_bounds'];select=ns['desktop_selection'];bounds=f([a,b,c])
assert bounds==(-1366,-1080,3926,2520)
assert select(bounds,(-500,100),(-100,300))==(-500,100,401,201)
assert select(bounds,(-100,100),(100,200))==(-100,100,201,101)
assert select(bounds,(100,200),(-100,100))==(-100,100,201,101)
assert select(bounds,(100,-400),(200,300))==(100,-400,101,701)
assert select(bounds,(-2000,-2000),(-1000,0))==(-1366,-1080,367,1081)
assert select(bounds,(1,1),(2,2)) is None
main=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Main')
methods={n.name:n for n in main.body if isinstance(n,ast.FunctionDef)}
assert 'RecordMonitorDialog' not in ast.unparse(methods['pick_region'])
assert 'DesktopRegionSession' in ast.unparse(methods['open_record_area'])
assert 'RecordMonitorDialog' in ast.unparse(methods['full_screen'])
print('DESKTOP_REGION_OK: no chooser, signed coordinates, reversed cross-monitor drag, topology validation')
