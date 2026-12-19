"""Editable screenshot selection geometry for ECT 2.3 TEST.

Pure Python: safe to test on CI without Qt or a display.
Coordinates are in screen pixels. Exporters use the points in order.
"""
from dataclasses import dataclass
import math

@dataclass
class Point:
    x: float
    y: float

class Selection:
    """Shape with draggable control points; no size sliders."""
    def __init__(self, mode, points):
        if mode not in ("rectangle", "ellipse", "polygon", "lasso"):
            raise ValueError("Unsupported selection mode")
        if len(points)<(2 if mode in ("rectangle","ellipse") else 3):
            raise ValueError("Not enough selection points")
        self.mode=mode
        self.points=[Point(float(x),float(y)) for x,y in points]

    def handles(self):
        if self.mode in ("rectangle","ellipse"):
            a,b=self.points
            return [Point(a.x,a.y),Point(b.x,a.y),Point(b.x,b.y),Point(a.x,b.y)]
        return self.points[:]

    def drag_handle(self,index,x,y):
        if self.mode in ("rectangle","ellipse"):
            if not 0<=index<4:raise IndexError(index)
            h=self.handles()
            opposite=h[(index+2)%4]
            self.points=[Point(float(x),float(y)),opposite]
        else:
            if not 0<=index<len(self.points):raise IndexError(index)
            self.points[index]=Point(float(x),float(y))

    def move(self,dx,dy):
        for p in self.points:
            p.x+=dx;p.y+=dy

    def bounds(self):
        xs=[p.x for p in self.points];ys=[p.y for p in self.points]
        return min(xs),min(ys),max(xs),max(ys)

    def contains(self,x,y):
        if self.mode=="rectangle":
            l,t,r,b=self.bounds()
            return l<=x<=r and t<=y<=b
        if self.mode=="ellipse":
            l,t,r,b=self.bounds()
            rx=(r-l)/2;ry=(b-t)/2
            return rx>0 and ry>0 and ((x-(l+r)/2)/rx)**2+((y-(t+b)/2)/ry)**2<=1
        inside=False
        points=self.points
        for a,b in zip(points,points[1:]+points[:1]):
            if (a.y>y)!=(b.y>y):
                crossing=(b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x
                if x<crossing:inside=not inside
        return inside

    def rgba_mask(self,width,height,origin=(0,0)):
        """Return 8-bit alpha mask bytes, 255 inside and 0 outside."""
        if width<0 or height<0 or width*height>100_000_000:
            raise ValueError("Invalid image dimensions")
        ox,oy=origin
        return bytes(255 if self.contains(x+ox+.5,y+oy+.5) else 0
                     for y in range(height) for x in range(width))
