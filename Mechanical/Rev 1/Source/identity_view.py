"""Draw the sampled relief and its installed station key for the fit record."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REV=Path(__file__).resolve().parent.parent
WORK=REV/'.work'

def render():
    rows=json.loads((WORK/'station_relief_raster.json').read_text())
    canvas=Image.new('RGB',(1220,630),'#eef2f3')
    d=ImageDraw.Draw(canvas)
    font='/System/Library/Fonts/Supplemental/Arial.ttf'
    bold='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    def text(x,y,s,n=22,weight=False,ink='#182f39'):
        d.text((x,y),s,font=ImageFont.truetype(bold if weight else font,n),fill=ink)
    text(45,29,'Station marks on towers and drawers',37,True)
    text(45,81,'CAD relief viewed from each drawer pull side',23,False,'#405964')
    columns=('Top left','Top right','Bottom left','Bottom right')
    for column,position in enumerate(columns):
        x=200+248*column
        text(x,137,f'{column+1}  {position}',24,True)
        for row,part in enumerate(('tower','drawer')):
            matrix=rows[f'{column+1} {part}']
            image=Image.new('RGB',(len(matrix[0]),len(matrix)))
            image.putdata([tuple(round(a+(b-a)*(min(v,.52)/.52)**.65) for a,b in
                                 ((54,226),(72,235),(82,233)))
                           for line in matrix for v in line])
            image=image.resize((206,108),Image.Resampling.LANCZOS)
            y=193+158*row
            d.rounded_rectangle((x-11,y-11,x+218,y+119),radius=8,fill='#dce4e7')
            canvas.paste(image,(x,y))
    text(46,223,'Tower wall',20,True)
    text(46,381,'Drawer grip',20,True)
    text(45,533,'Brighter areas show raised detail. The filled cell follows the PCB station key.',21,False,'#405964')
    text(45,569,'Maximum nominal relief is 0.52 mm. Physical readability still needs a printed sample.',21,False,'#405964')
    canvas.save(REV/'Views/Station identities.png')

if __name__=='__main__':
    render()
