"""Add V6 station navigation to a fresh, single sheet KiCad PDF export.

Usage: python schematic_navigation.py BOARD.kicad_sch native.pdf Schematic.pdf
Requires pypdf and reportlab. All positions originate in the native drawing's
top-left millimetre coordinate system. Never overwrite the input PDF.
"""
import argparse
import io
import re
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import ArrayObject, DictionaryObject, Fit, NameObject, TextStringObject
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth


def symbol_locations(source):
    locations = {}
    for block in re.split(r'\n\t(?=\(symbol\s)', source)[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)', block)[1]
        unit = int(re.search(r'\(unit (\d+)', block)[1])
        at = re.search(r'\(at ([\d.]+) ([\d.]+)', block)
        locations[ref, unit] = tuple(map(float, at.groups()))
    return locations


class Drawing:
    def __init__(self, native):
        self.writer = PdfWriter(clone_from=native)
        if 'Station index' in self.writer.named_destinations:
            raise ValueError('Use a fresh native export. This PDF already contains station navigation.')
        if len(self.writer.pages) != 1:
            raise ValueError('Expected one native sheet')
        self.page = self.writer.pages[0]
        w, h = self.page.mediabox.upper_right
        self.height = float(h)
        self.buffer = io.BytesIO()
        self.ink = Canvas(self.buffer, pagesize=(float(w), self.height))
        self.targets = {}
        self.links = []
        self.remote = {}

    def rect(self, bounds):
        x, y, right, bottom = bounds
        return (x*mm, self.height-bottom*mm, right*mm, self.height-y*mm)

    def target(self, name, bounds, parent=None):
        left, bottom, right, top = self.rect(bounds)
        # Explicit XYZ destinations expose a usable position and zoom to PDFKit.
        zoom = min(810 / (right-left), 580 / (top-bottom))
        fit = Fit.xyz(left=left, top=top, zoom=zoom)
        self.targets[name] = fit
        self.writer.add_named_destination_array(TextStringObject(name), ArrayObject([self.page.indirect_reference, fit.fit_type, *fit.fit_args]))
        return self.writer.add_outline_item(name, 0, parent=parent, fit=fit)

    def row(self, x, y, items):
        font, size = 'Helvetica-Bold', 6.3
        for label, target in items:
            width = stringWidth(label, font, size)/mm
            self.ink.setFont(font, size)
            self.ink.setFillColorRGB(.14, .31, .48)
            self.ink.setStrokeColorRGB(.22, .41, .56)
            self.ink.setLineWidth(.38)
            self.ink.drawString(x*mm, self.height-y*mm, label)
            self.ink.line(x*mm, self.height-y*mm-1, (x+width)*mm, self.height-y*mm-1)
            self.links.append(((x-.5, y-2.6, x+width+.5, y+.9), target))
            x += width+5

    def save(self, path):
        self.ink.save()
        self.page.merge_page(PdfReader(self.buffer).pages[0])
        for bounds, dest in self.links:
            if dest in self.remote:
                link = Link(rect=self.rect(bounds), url="Schematic.pdf")
                link[NameObject('/A')] = DictionaryObject({
                    NameObject('/S'): NameObject('/GoToR'),
                    NameObject('/F'): TextStringObject('../Motherboard/Schematic.pdf'),
                    NameObject('/D'): TextStringObject(self.remote[dest]),
                })
            else:
                link = Link(rect=self.rect(bounds), target_page_index=0, fit=self.targets[dest])
            link[NameObject('/Contents')] = TextStringObject(dest)
            self.writer.add_annotation(0, link)
        # KiCad writes its local document syntax as a literal file URI. In a PDF,
        # bare relative URI references resolve against the document instead.
        for item in self.page.get('/Annots', []):
            act = item.get_object().get('/A', {})
            uri = str(act.get('/URI',''))
            if uri in {'file://About.pdf','file://README.txt','file://Assembly.pdf'}:
                act[NameObject('/URI')] = TextStringObject(uri.removeprefix('file://'))
        self.page.compress_content_streams()
        self.writer.write(path)


def build(sheet, native, output, stations=range(1,5)):
    if output.suffix.lower() != '.pdf' or native.resolve() == output.resolve():
        raise ValueError('Keep the raw export separate from the navigable drawing')
    source = sheet.read_text()
    pos = symbol_locations(source)
    mother = sheet.stem == 'Motherboard'
    if not mother and sheet.stem != 'Daughterboard':
        raise ValueError('Unknown board')
    d = Drawing(native)
    if d.writer.metadata.title != 'ISS26A | ' + sheet.stem:
        raise ValueError('The native PDF title does not match the schematic board')
    index = 'Station index'
    d.target(index, (245,13,603,44) if mother else (177,13,407,44))
    for i in stations:
        station = f'Station {i}'
        # Each index entry consists of a station name and its adjacent path label.
        m = re.search(r'\(text "S'+str(i)+r'   [^"]+" [^\n]*?\(at ([\d.]+) ([\d.]+)',source)
        ix, iy = map(float,m.groups())
        x,y = pos[f'D{10+i}' if mother else f'D{i}1',1]
        if mother:
            a,b = pos[f'U{i}',1]
            sx,sy = pos[f'U{i}',2]
            lower = f'{station}  /  D{10+i} lower input'
            upper = f'{station}  /  J2.{2*i-1} upper shaper'
            shaper = f'{station}  /  U{i}B lower shaper'
            adc = f'{station}  /  U6 channels {2*i-2} and {2*i-1}'
            parent = d.target(lower,(x-50,y-54,x+181,y+48))
            d.target(upper,(a-56,b-42,a+127,b+41),parent)
            d.target(shaper,(sx-61,sy-41,sx+127,sy+48),parent)
            kx,ky = pos['U6',1]
            # The eight analog pin pairs are in order down the left of U6.
            label = re.search(r'\(text "AIN'+str(2*i-2)+r'P" [^\n]*?\(at ([\d.]+) ([\d.]+)',source)
            _,pin_y = map(float,label.groups())
            d.target(adc,(kx-94,pin_y-7,kx+147,pin_y+17),parent)
            d.links.append(((ix-1,iy-3,ix+112,iy+3),lower))
            d.row(x-40,y+39,[(f'U{i}B lower shaper',shaper),(f'J2.{2*i-1} upper path',upper),('U6 inputs',adc),('Index',index)])
            for xx,yy in [(a+18,b-32),(sx-46,sy+43)]:
                d.row(xx,yy,[('U6 inputs',adc),('Lower input',lower),('Index',index)])
            d.row(kx+96,pin_y+2,[(f'S{i} detector input',lower),('Index',index)])
        else:
            amp = f'{station}  /  U{i}1 charge amplifier'
            joint = f'{station}  /  J1.{2*i-1} output'
            landing = f'{station}  /  D{i}1 landing'
            parent = d.target(landing,(x-59,y-49,x+57,y+43))
            d.target(amp,(x+14,y-38,x+146,y+38),parent)
            m = re.search(r'\(text "IN   J1\.'+str(2*i-1)+r'" [^\n]*?\(at ([\d.]+) ([\d.]+)',source)
            jx,jy = map(float,m.groups())
            d.target(joint,(jx-7,jy-11,jx+143,jy+10),parent)
            d.links.append(((ix-1,iy-3,ix+93,iy+3),landing))
            d.row(x-38,y+38,[(f'U{i}1 amplifier',amp),(f'J1.{2*i-1}',joint),('Index',index)])
            d.row(x+57,y+37,[(f'OUT{i}A at J1.{2*i-1}',joint),('Index',index)])
            handoff = f'Motherboard J2.{2*i-1} to ADC {2*i-2}'
            d.remote[handoff] = f'{station}  /  J2.{2*i-1} upper shaper'
            d.row(jx+9,jy+4,[(handoff,handoff),('Index',index)])
            d.ink.setStrokeColorRGB(.22, .41, .56)
        d.ink.setLineWidth(.7)
        d.ink.line(ix*mm, d.height-(iy+2.3)*mm, (ix+28)*mm, d.height-(iy+2.3)*mm)
    d.save(output)
    return d


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('sheet','native','output'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    build(args.sheet,args.native,args.output)
