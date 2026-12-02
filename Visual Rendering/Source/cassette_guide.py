"""Build Mechanical/Cassette.pdf from the Rev 3 gallery. Requires ReportLab and Pillow."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / "Cool Images/Rev 3 assembly"
OUTPUT = ROOT / "Mechanical/Cassette.pdf"
W, H = 612, 792
INK, GREEN, GRAY = "#16292a", "#23615e", "#4b5958"


def build(path):
    c = Canvas(str(path), pagesize=(W, H), invariant=True, pageCompression=True)
    c.setTitle("ISS26A V6 | Rev 3 cassette")
    c.setAuthor("ISS26A")
    def label(x, y, value, size=11, *, bold=False, color=INK):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.setFillColor(HexColor(color))
        c.drawString(x, H-y, value)

    def note(x, y, lines):
        for i, line in enumerate(lines):
            label(x, y+15*i, line, 10, color=GRAY)

    def image(name, x, top, width, height):
        with Image.open(GALLERY / name) as im:
            im = im.convert("RGB")
            im.thumbnail((int(width*3), int(height*3)), Image.Resampling.LANCZOS)
            ratio = min(width/im.width, height/im.height)
            w, h = im.width*ratio, im.height*ratio
            data = BytesIO()
            im.save(data, "JPEG", quality=94, subsampling=0)
        c.drawImage(ImageReader(data), x+(width-w)/2, H-top-(height+h)/2, w, h)

    def rule(y):
        c.setStrokeColor(HexColor("#afc1bc"))
        c.setLineWidth(.65)
        c.line(38,H-y,W-38,H-y)

    def header(title, page):
        label(38,43,"ISS26A V6   /   MECHANICAL",9,bold=True,color=GREEN)
        label(488,43,"Rev 3 cassette",11)
        rule(54)
        label(38,96,title,28,bold=True)
        rule(748)
        label(38,768,"ISS26A   /   Cassette",9,color=GRAY)
        label(546,768,f"{page} / 2",9,color=GRAY)

    header("Four detector stations",1)
    note(38,121,["Two removable tower shells cover the upright. Each station holds an upper FDS100",
                 "and a lower FDS1010 on the same axis, with space for a material sample between them."])
    image("06 Cassette closed.png",38,151,536,237)
    label(38,406,"Closed cassette",12,bold=True)
    note(38,423,["The MicroLab plug is at the left. The printed holder supports the boards at a right angle."])
    rule(444)
    image("05 Four wired stations.png",38,462,251,157)
    label(38,644,"Shells removed",12,bold=True)
    note(38,662,["The upright separates the two station pairs.",
                     "Both detector windows face the lid."])
    label(314,482,"Station map",14,bold=True)
    note(314,503,["Viewed from the end opposite MicroLab."])
    for i,(pos,material,channels) in enumerate([
        ("1   Upper left","PP","0 / 1"),("2   Upper right","Spectrum HDPE","2 / 3"),
        ("3   Lower left","Neat HDPE","4 / 5"),("4   Lower right","Empty control","6 / 7")]):
        y=553+29*i
        for x,txt in [(314,pos),(406,material),(532,channels)]: label(x,y,txt,10)
    for x,txt in [(314,"Position"),(406,"Material"),(532,"ADC")]: label(x,528,txt,10,bold=True,color=GREEN)
    note(314,687,["Each ADC pair lists the upper channel first."])
    c.showPage()

    header("The board joint and detector frame",2)
    note(38,122,["Solder the supported boards together before installing the detector bodies."])
    image("02 The eighteen mating lands.png",38,147,258,137)
    image("04 Station one exploded.png",316,141,255,153)
    label(38,313,"Board joint",13,bold=True)
    note(38,334,["The upright front meets the motherboard top.",
                     "Leave the shells, shutter and frames off to",
                     "reach and inspect all 18 fillets."])
    label(316,313,"Station 1 frame",13,bold=True)
    note(316,334,["The fork retains the upper can. The keeper",
                     "supports the lower ceramic. Seat each detector",
                     "before forming its leads."])
    rule(391)
    label(38,421,"Through one station",16,bold=True)
    # Functional section only. Represent the detectors and sample as separate layers.
    for i,(name,desc) in enumerate([
        ("Upper FDS100","Charge amplifier on the upright"),
        ("Coupon pocket","Material in stations 1 to 3. Empty in station 4."),
        ("Lower FDS1010","Charge amplifier on the motherboard")]):
        top=442+32*i
        c.setFillColor(HexColor(("#dbeae6","#f2eadd","#dbeae6")[i]))
        c.rect(38,H-top-25,151,25,fill=1,stroke=0)
        label(49,top+17,name,11,bold=True); label(201,top+17,desc,11)
    note(38,555,["Order from lid to motherboard. Layers are shown schematically."])
    rule(577)
    label(38,607,"H2D plates and hardware",16,bold=True)
    note(38,632,["V6 Mech.3mf holds four black PLA fit plates. Use 0.4 mm nozzles and 0.16 mm layers.",
                 "V6 PCB's.3mf holds both boards and the separate reader. Use 0.2 mm nozzles.",
                 "The production cassette plates specify black PETG."])
    note(38,678,["PCB mounts use M1.4 × 5 mm screws and nuts. The cassette uses M2.5 × 6 mm screws,",
                     "nuts and four keeper inserts. Check detector retention and host seating on the physical build."])
    c.showPage()
    c.save()


if __name__ == "__main__":
    with TemporaryDirectory(dir=OUTPUT.parent) as scratch:
        staged = Path(scratch) / OUTPUT.name
        build(staged)
        staged.replace(OUTPUT)
