"""Draw the new mechanical screw schedule, from the verified fit report."""
import json
from pathlib import Path
import sys

REV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REV.parent/'Rev 2 M1.4'/'Source'))
from draw_views import Drawing, BLUE, FAINT, FILL, INK, PAPER, TEAL

def diagram():
    data=json.loads((REV/'.work'/'motion.json').read_text())
    groups=(
        ('Tower to base',next(r for r in data['instrument']['schedule'] if r[0].startswith('Tower')),4,'Captive hex nut'),
        ('FDS1010 keeper',next(r for r in data['instrument']['schedule'] if r[0].endswith('keeper')),4,'Heat set insert'),
        ('Upper coupon arm',next(r for r in data['instrument']['schedule'] if r[0].endswith('arm')),4,'Captive hex nut'),
        ('Bench probe plate',data['fixture']['schedule'][0],2,'Captive hex nut'))
    d=Drawing()
    d.text(52,68,'V6 mechanical fasteners',36,bold=True)
    d.text(52,104,'Rev 2 · M2.5 mechanical joints · dimensions in mm',18,color=FAINT)
    d.line(52,125,1228,125)
    for i,(name,row,quantity,hardware) in enumerate(groups):
        col=i%2
        q=i//2
        x,y=52+600*col,154+270*q
        d.rect(x,y,575,247,FILL,'#c1d0d3',9)
        d.text(x+22,y+40,name,24,bold=True)
        d.text(x+22,y+71,f'{quantity} × M2.5 × {row[1]}  ·  {hardware}',17,color=FAINT)
        d.text(x+22,y+117,f'{row[2]:.2f}   head seat to thread entry',15)
        d.text(x+22,y+146,f'{row[3]:.2f}   nominal thread engagement',15)
        d.text(x+22,y+175,f'{row[4]:.2f}   tip beyond engaged thread',15)
        start=x+371
        scale=14
        h=y+124
        d.rect(start-12,h-21,30,42,BLUE,r=4)
        d.rect(start+17,h-6,scale*row[1],12,'#294b60')
        nut_x=start+17+scale*row[2]
        d.rect(nut_x,h-19,scale*row[3],38,TEAL,r=3)
        d.rect(start+17,h-4,scale*row[1],8,'#294b60')
        d.text(x+22,y+215,'Access from '+('the side' if i==2 else ('the bench front' if i==3 else 'above')),
               14,color=FAINT)
    d.line(52,703,1228,703)
    d.text(52,737,'PCB attachment',21,bold=True)
    d.text(52,768,'Use M1.4 × 5 at every screw that passes through a PCB.',16,color=INK)
    d.text(52,798,'The lower coupon arm is a keyed hook. The upper screw secures the yoke and station frame.',16,color=INK)
    d.text(52,827,'Check the actual screw heads, nuts, insert dimensions and tool before printing.',14,color=FAINT)
    folder=REV/'Drawings'
    folder.mkdir(exist_ok=True)
    d.save(folder/'Mechanical fasteners.svg')

if __name__=='__main__': diagram()
