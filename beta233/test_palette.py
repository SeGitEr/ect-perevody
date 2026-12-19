import runpy,sys
from pathlib import Path
themes=runpy.run_path(str(Path(sys.argv[1])/"themes.py"))["THEMES"]
t=themes["Emerald Depth"]
def lum(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return sum(v*(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4) for v,x in zip([.2126,.7152,.0722],c))
def ratio(a,b):
    x,y=sorted([lum(a),lum(b)])
    return (y+.05)/(x+.05)
for a,b in [('accent','bg'),('accent','panel'),('heading','bg'),('label','bg'),('text','field'),('primary','field')]:
    r=ratio(t[a],t[b]);assert r>=4.5,(a,b,r)
assert ratio(t["primary"],"#FFFFFF")>=4.5
print("EMERALD_PALETTE_CONTRAST_OK")
