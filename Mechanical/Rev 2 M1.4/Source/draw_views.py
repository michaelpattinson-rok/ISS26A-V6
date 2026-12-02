"""Draw the mounting datums from the native KiCad hole coordinates."""
from html import escape
import json
from pathlib import Path

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
FILL='#eef3f4'
INK='#142c37'
FAINT='#526a74'
TEAL='#126956'
BLUE='#225c97'
PAPER='#ffffff'

class Drawing:
    def __init__(self):
        self.content=['<svg xmlns="http://www.w3.org/2000/svg" height="850" width="1280" viewBox="0 0 1280 850">']
        self.rect(0,0,1280,850,PAPER)
        self.content.append('<g font-family="Arial, sans-serif">')

    def rect(self,x,y,w,h,fill,stroke='none',r=0):
        self.content.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')

    def text(self,x,y,text,size=15,*,color=INK,bold=False,anchor='start'):
        self.content.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                            f'text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(text)}</text>')

    def line(self,x,y,u,v,c=FAINT,width=1):
        self.content.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{width}"/>')

    def circle(self,x,y,r,fill,stroke='none',w=1.5):
        self.content.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>')

    def save(self,path):
        path.write_text(''.join(self.content+['</g></svg>']))

def run():
    drawing=Drawing()
    d=drawing
    data=json.loads((WORK/'boards.json').read_text())
    d.text(52,62,'V6 PCB mounting',36,bold=True)
    d.text(52,94,'Rev 2 · M1.4 × 5 mm at all PCB mount points · dimensions in mm',18,color=FAINT)
    d.line(52,113,1228,113)
    d.text(52,151,'Motherboard',23,bold=True)
    d.text(52,175,'Top view · X toward the distal end · Y up',14,color=FAINT)
    ox,oy=65,325
    scale=6.55
    d.rect(ox,oy-21.9*scale,112*scale,43.8*scale,FILL,'#a5b8bf',7)
    d.line(ox,oy,ox+112*scale,oy,'#c4d0d3')
    for ref,item in data['Motherboard']['mounts'].items():
        x,y=item['native_mm']
        x,y=x-100,100-y
        px,py=ox+x*scale,oy-y*scale
        foot=int(ref[1:])>4
        color=BLUE if foot else TEAL
        d.circle(px,py,.8*scale,PAPER,color,2)
        right=1 if x>75 else -1
        d.line(px+6*right,py,px+14*right,py,color)
        d.text(px+20*right,py+5,ref,16,bold=True,color=color,anchor='start' if right>0 else 'end')
    d.circle(74,496,5,PAPER,TEAL,2)
    d.text(89,501,'H1–H4  Upright bracket',15)
    d.circle(319,496,5,PAPER,BLUE,2)
    d.text(334,501,'H5–H8  Shared holder feet',15)
    d.text(581,501,'All eight Ø1.60 nonplated',15,color=FAINT)
    d.line(52,529,804,529)
    d.text(52,569,'Upright',23,bold=True)
    d.text(52,593,'Locations viewed from the screw head side. Seat M3 at the round datum first.',14,color=FAINT)
    ux,uz,r=180,802,9
    # Schematic board envelope. Hole positions and slot proportions follow the native board.
    d.rect(ux,uz-19.0*9,51*9,19*9,FILL,'#a5b8bf',6)
    d.rect(ux+51*9,uz-19*9,6*9,9*9,FILL,'#a5b8bf',1)
    for ref,item in data['Daughterboard']['mounts'].items():
        x,y=item['native_mm']
        px=ux+(x-47)*r
        z=70-y
        py=(uz-19*r)+(36.4-z)*4.7
        if ref=='M4':
            d.rect(px-11,py-8,22,16,PAPER,BLUE,8)
            d.line(px+12,py,691,py,BLUE)
        else:
            d.circle(px,py,7,PAPER,TEAL,2)
            d.text(px+13,py+5,ref,16,bold=True,color=TEAL)
    d.text(695,680,'M4  2.20 × 1.60',14,color=BLUE)
    d.text(695,706,'M1–M3  Ø1.60',14,color=TEAL)
    d.line(829,140,829,805)
    d.text(858,152,'One screw stack',23,bold=True)
    d.text(858,181,'Head bears directly on the PCB.',15,color=FAINT)
    x,y=1004,329
    s=60
    blocks=[(-1.02,0,2.50,'#294b60'),(0,1.60,3.0,'#5c9589'),(1.60,3.25,3.0,'#bacbd0'),
            (3.25,4.45,3.0,'#6682a0')]
    for a,b,w,c in blocks:
        d.rect(x-w*19,y+a*s,w*38,(b-a)*s,c)
    d.rect(x-9,y,18,5*s,'#243f52')
    for a,b,label in ((0,1.60,'1.60  PCB'),(1.60,3.25,'1.65  support'),(3.25,4.45,'1.20  nut'),
                      (4.45,5,'0.55  tip beyond nut')):
        yy=y+(a+b)*s/2
        d.line(1064,yy,1090,yy)
        d.text(1098,yy+5,label,14)
    d.text(858,690,'3.00 mm nominal nut across flats',16,bold=True)
    d.text(858,716,'3.24 mm printed nut pocket',15,color=FAINT)
    d.text(858,741,'No washer at this stack',15,color=FAINT)
    d.text(858,766,'Verify the kit dimensions before printing.',15,color=FAINT)
    d.text(52,825,'Hole centers from the routed KiCad boards. Use the native boards for fabrication.',14,color=FAINT)
    folder=REV/'Drawings'
    folder.mkdir(exist_ok=True)
    d.save(folder/'PCB mounts and screw stack.svg')

if __name__=='__main__': run()
