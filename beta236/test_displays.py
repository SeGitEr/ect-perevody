import ast,re,sys
from pathlib import Path
src=(Path(sys.argv[1])/'aurora.py').read_text(encoding='utf-8')
tree=ast.parse(src)
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('display_id','map_capture_displays')]
assert len(nodes)==2
ns={'re':re};exec(compile(ast.Module(body=nodes,type_ignores=[]),'mapping','exec'),ns)
f=ns['map_capture_displays']
a=(0,0,1920,1080);b=(-2560,-200,2560,1440);c=(1920,0,2560,1440)
qt=[('A','generic',(0,0,1920,1080),1,True),('B','different name',(-2560,-200,1280,720),2,False)]
assert f([b,a],{},qt)==[('B',b,1,False),('A',a,2,True)]
# This reproduces the name/geometry/count mismatch which blocked 2.3.5.
q=[('A','unrelated',(0,0,1280,720),1.5,True),('B','unrelated',(1280,0,1280,720),2,False)]
r=f([a,c],{r'\\.\DISPLAY1':a,r'\\.\DISPLAY2':(1280,0,1280,720)},q)
assert r==[('A',a,1,True),(None,c,2,False)],r
assert f([a,b],{},q)==[('A',a,1,True),(None,b,2,False)]
# capture must work if Qt enumerates fewer displays, or none.
assert f([a,b],{},q[:1])==[('A',a,1,True),(None,b,2,False)]
assert f([a,b],{},[])==[(None,a,1,True),(None,b,2,False)]
# Windows native numbering with reversed MSS enumeration.
match=f([b,a],{r'\\.\DISPLAY1':a,r'\\.\DISPLAY3':b},qt)
assert match==[('A',a,1,True),('B',b,3,False)],match
# No duplicate mirrored regions or invalid rectangles.
assert f([a,a,(0,0,0,20)],{},qt)==[('A',a,1,True)]
print('CAPTURE_DISPLAYS_OK: mismatched names, DPI, missing Qt screens, native numbering, duplicate bounds')
