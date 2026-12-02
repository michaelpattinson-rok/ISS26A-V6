from PIL import Image, ImageDraw,ImageFont
from pathlib import Path
import runpy
here=Path(__file__).resolve().parent.parent
d=runpy.run_path(str(here/'Source/dimensions.py'))
S=2
bg='#f5f5ef';ink='#182e31';muted='#526662';green='#164f48';light='#ecf4e7';ring='#f0c876';copper='#dba764'
def font(n,bold=False):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',round(n*S))
def sheet(w,h):
    im=Image.new('RGB',(w*S,h*S),bg);return im,ImageDraw.Draw(im)
def txt(p,t,size,color=ink,bold=False,anchor='la'):
    dr.text(tuple(round(a*S) for a in p),t,font=font(size,bold),fill=color,anchor=anchor)
def line(coords,col,width=1):
    dr.line([tuple(round(v*S) for v in p) for p in coords],fill=col,width=round(width*S))
def rect(xy,col,outline=None,wd=1):
    dr.rectangle(tuple(round(v*S) for v in xy),fill=col,outline=outline,width=round(wd*S))
def circ(cx,cy,r,fill,edge=None,wd=1):
    dr.ellipse(tuple(round(v*S) for v in (cx-r,cy-r,cx+r,cy+r)),fill=fill,outline=edge,width=round(wd*S))
def save(im,name):
    im.resize((im.width//S,im.height//S),Image.Resampling.LANCZOS).save(here/(name+'.png'))
def header(title,sub):
    txt((60,35),title,38,bold=True);txt((62,86),sub,18,muted)
def measure(x1,x2,y,label):
    line([(x1,y),(x2,y)],muted);line([(x1,y-5),(x1,y+5)],muted);line([(x2,y-5),(x2,y+5)],muted)
    w=dr.textlength(label,font=font(15))/S
    rect(((x1+x2-w)/2-7,y-12,(x1+x2+w)/2+7,y+12),bg);txt(((x1+x2)/2,y),label,15,muted,anchor='mm')

im,dr=sheet(1360,805)
header('Motherboard','Top view  /  Host nose at left  /  X from nose, Y from card center')
k=10.6;ox=80;oy=394
def mb(x,y): return ox+k*x,oy-k*y
measure(ox,ox+112*k,134,'112.0 mm')
import math
edge=[(0,19.9),(4,19.9),(4,21.4),(4.5,21.4),(4.5,21.9)]
half=d['BASE'][1]/2;r=half-d['BODY_WIDTH']/2
for a,b in d['RAIL_RELIEFS']:
    edge.extend((a-r*math.cos(t*math.pi/32),half-r*math.sin(t*math.pi/32)) for t in range(17))
    edge.extend((b+r*math.sin(t*math.pi/32),half-r*math.cos(t*math.pi/32)) for t in range(17))
edge.append((d['BASE'][0],half))
poly=edge+[(x,-y) for x,y in reversed(edge)]
dr.polygon([(round(a*S),round(b*S)) for a,b in [mb(x,y) for x,y in poly]],fill=green)
txt(mb(4,1.2),'HOST',15,light,True);txt(mb(4,-1.3),'No mounting holes',14,light)
for i,(x,y) in enumerate(d['BRACKET'],1):
    a,b=mb(x,y);circ(a,b,1.1*k,bg);txt((a+18 if x>70 else a-18,b),'B'+str(i),14,light,True,'lm' if x>70 else 'rm')
for i,(x,y) in enumerate(d['FEET'],1):
    a,b=mb(x,y);circ(a,b,1.1*k,bg)
    for sign in (-1,1):line([mb(x+sign*u,y+sign*v) for u,v in ((2.2,3.45),(3.45,3.45),(3.45,2.2))],ring,2)
    txt((a,b-50 if y>0 else b+50),'P'+str(i),15,ring,True,'mm')
for st,x,side,_ in d['STATIONS']:
    lx,ly,_=d['lower_landing'](x,side);px,py=mb(lx,ly)
    direction=d['lower_landing'](x,side)[2]
    for j in (-1,1):
        a,b=mb(lx,ly+j*direction*1.27);circ(a,b,.8*k,copper);circ(a,b,.4*k,bg)
    t=px-14 if x<75 else px+14
    txt((t,py),'L'+str(st),15,light,True,'rm' if x<75 else 'lm')
for x in d['SEAM_X']:
    a,b=mb(x-.45,-.60);e,f=mb(x+.45,-2.40);rect((a,b,e,f),copper)
txt(mb(75,1.6),'UPRIGHT JOINT',14,light,True,'mm')
x0,x1,y0,y1=d['FAR'];a,b=mb(x0,y1);e,f=mb(x1,y0)
rect((a,b,e,f),None,'#a2d6bc',2);txt(((a+e)/2,(b+f)/2),'FAR',14,light,True,'mm')
txt((80,653),'41.6 mm body   ·   43.8 mm at the three guide lands   ·   1.6 mm thick',20,ink,True)
txt((80,696),'B1 to B4  Bracket screws',17,muted);txt((385,696),'P1 to P4  Printed feet',17,muted);txt((665,696),'Eight Ø2.2 mm mounting holes',17,muted)
txt((80,743),'L1 to L4  Lower detector leads. The 18 solder lands face the removable inspection shutter.',17,muted)
save(im,'Motherboard holes')

im,dr=sheet(1360,788)
header('FDS100 daughterboard','View from negative Y  /  Host nose at left  /  X and Z in the installed cassette')
left,right,bottom,top_edge=d['UP']; k=13.1;ox=(1360-(d['EAR'][1]-left)*k)/2;oy=638
def up(x,z):return ox+(x-left)*k,oy-z*k
def upbox(x0,x1,z0,z1,col):
    a,b=up(x0,z1);e,f=up(x1,z0);rect((a,b,e,f),col)
measure(ox,up(d['EAR'][1],0)[0],128,'57.0 mm across the ear')
upbox(left,right,bottom,top_edge,green)
upbox(*d['TOE'],0,bottom+.05,green)
upbox(*d['EAR'],green)
for st,x,side,_ in d['STATIONS']:
    cx,cy=up(x+side*4.5,32.1)
    for j,(xx,zz) in enumerate(d['upper_leads'](x,side)):
        a,b=up(xx,zz);circ(a,b,.8*k,copper);circ(a,b,.4*k,bg)
        txt((a,b+22),('A','G','K')[j],12,light,True,'mm')
    txt((cx,cy+48),f'FDS100  {st}',15,light,True,'mm')
    qx,qy=cx-9,cy+69
    rect((qx,qy,qx+18,qy+18),None,light)
    line([(qx+9,qy),(qx+9,qy+18)],light);line([(qx,qy+9),(qx+18,qy+9)],light)
    dx=((st-1)%2)*9;dy=((st-1)//2)*9;rect((qx+dx,qy+dy,qx+dx+9,qy+dy+9),light)
for i,(x,z) in enumerate(d['UP_SCREWS']+list(d['UPPER_FIXINGS']),1):
    a,b=up(x,z)
    if i==4:
        rect((a-.3*k,b-1.1*k,a+.3*k,b+1.1*k),bg)
        for side in (-1,1):circ(a+.3*k*side,b,1.1*k,bg)
    else:circ(a,b,1.1*k,bg)
    txt((a,b-28 if i<4 else b+24),'M'+str(i),15,light,True,'mm')
for x in d['SEAM_X']:upbox(x-.45,x+.45,.25,2.45,copper)
txt(up(75,4.5),'18 solder contacts',16,light,True,'mm')
txt((80,684),'36.4 mm tall at the tongue   ·   1.6 mm thick   ·   M4 has 0.6 mm of extra length along X',19,ink,True)
txt((80,734),'A  Anode       G  Case       K  Cathode        All dimensions in mm.',17,muted)
save(im,'Daughterboard holes')

from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
root=here/'.work'
def font(n,strong=False):return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if strong else '')+'.ttf',n)
bg='#f5f5ef';ink='#172e30';muted='#4a6260'
im=Image.new('RGB',(1800,910),bg)
dr=ImageDraw.Draw(im)
def label(x,y,string,size,bold=False):dr.text((x,y),string,font=font(size,bold),fill=ink if bold else muted)
def panel(name,l,t,w,h):
    a=Image.open(root/(name+'.png')).convert('RGB')
    a=a.resize((w,h),Image.Resampling.LANCZOS);im.paste(a,(l,t))
label(48,32,'MicroLab cassette',44,True)
label(50,93,'ISS26A V6   /   Mechanical fit',22)
panel('closed',48,156,1050,654)
label(49,822,'Assembled',25,True)
label(49,861,'Four M3 × 8 screws release the central light blocker and the drawer locks.',20)
panel('inside',1122,91,630,392)
label(1122,492,'Inside the near tower',21,True)
label(1122,524,'One drawer removed, one withdrawn. Front wall sectioned.',16)
panel('bracket',1122,564,500,311)
label(1122,878,'Underside • bracket in blue, motherboard hidden',19,True)
im.save(root.parent/'Assembly.png',optimize=True)
