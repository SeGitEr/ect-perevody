import ast,math,sys
from pathlib import Path
source=(Path(sys.argv[1])/'aurora.py').read_text(encoding='utf-8')
tree=ast.parse(source)
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('screenshot_box','physical_selection','display_id')]
assert len(nodes)==3
ns={'math':math}
exec(compile(ast.Module(body=nodes,type_ignores=[]),'geometry','exec'),ns)
f=ns['physical_selection']
assert ns['display_id'](r'\\.\DISPLAY2')=='display2'
assert f((1920,0,2560,1440),1280,720,50,20,150,80)==(2020,40,200,120)
assert f((-2560,-200,2560,1440),1280,720,50,20,150,80)==(-2460,-160,200,120)
assert f((0,-1080,1920,1080),1920,1080,0,0,1920,1080)==(0,-1080,1920,1080)
assert f((0,0,1920,1080),1280,720,100,100,0,0)==(0,0,150,150)
assert f((0,0,1920,1080),1280,720,1279,719,1285,730)==(1918,1078,2,2)
assert f((0,0,1920,1080),1280,720,-10,-10,-1,-1) is None
assert f((0,0,1920,1080),0,720,1,1,100,100) is None
print('MULTI_MONITOR_GEOMETRY_OK: left/right/above, mixed DPI, reverse drag, edge clamp and invalid selection')
