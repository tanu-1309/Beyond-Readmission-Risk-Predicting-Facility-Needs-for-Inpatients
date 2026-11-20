"""Original artwork for the final deck: cream and lavender healthcare style."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "deck_assets_pa"
S = 4
LAV, PALE, CORAL, SKIN, WHITE = "#B4A2EE", "#DDD3FA", "#D9694C", "#F3C19B", "#FFFFFF"


def art(name, w, h, paint, turn=0):
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = lambda *v: [x * S for x in v]
    box = lambda x0, y0, x1, y1, r, fill: d.rounded_rectangle(p(x0, y0, x1, y1), r * S, fill=fill)
    oval = lambda x0, y0, x1, y1, fill=None, line=None, wd=0: d.ellipse(p(x0, y0, x1, y1), fill=fill, outline=line, width=wd * S)
    line = lambda pts, wd, fill: d.line(p(*pts), fill=fill, width=wd * S, joint="curve")
    cross = lambda x, y, r, fill: (box(x - r / 3, y - r, x + r / 3, y + r, 3, fill), box(x - r, y - r / 3, x + r, y + r / 3, 3, fill))
    paint(d, p, box, oval, line, cross)
    if turn:
        im = im.rotate(turn, expand=True, resample=Image.BICUBIC)
    im.resize((im.width // S, im.height // S), Image.LANCZOS).save(OUT / f"c_{name}.png")


def heart(d, p, box, oval, line, cross):
    oval(150, 40, 270, 160, CORAL), oval(240, 40, 360, 160, CORAL)
    d.polygon(p(156, 128, 354, 128, 255, 260), fill=CORAL)
    d.arc(p(170, 62, 240, 132), 180, 255, fill=WHITE, width=9 * S)
    # hand holding it
    box(0, 300, 120, 400, 30, SKIN)
    d.polygon(p(70, 300, 200, 240, 300, 262, 410, 215, 440, 245, 320, 340, 190, 380, 90, 385), fill=SKIN)
    oval(395, 205, 450, 255, SKIN)
    line([190, 285, 275, 300], 8, "#E3A87F")
    line([250, 175, 330, 175, 355, 120, 385, 240, 410, 150, 430, 175, 500, 175], 6, CORAL)


def kit(d, p, box, oval, line, cross):
    box(65, 25, 135, 70, 14, LAV), box(80, 40, 120, 70, 6, (0, 0, 0, 0))
    box(20, 55, 180, 170, 22, LAV), cross(100, 112, 34, WHITE)


def plus(d, p, box, oval, line, cross):
    cross(60, 60, 55, CORAL)


def mask(d, p, box, oval, line, cross):
    d.arc(p(5, 30, 75, 120), 90, 270, fill=LAV, width=9 * S), d.arc(p(125, 30, 195, 120), 270, 90, fill=LAV, width=9 * S)
    box(35, 35, 165, 135, 34, PALE)
    for y in (60, 85, 110):
        line([52, y, 148, y], 6, LAV)


def stetho(d, p, box, oval, line, cross):
    d.arc(p(35, -30, 145, 130), 0, 180, fill=LAV, width=13 * S)
    line([35, 50, 35, 15], 13, LAV), line([145, 50, 145, 15], 13, LAV)
    d.arc(p(90, 80, 185, 210), 20, 180, fill=LAV, width=13 * S)
    oval(150, 105, 205, 160, PALE, LAV, 12)


def clipboard(d, p, box, oval, line, cross):
    box(25, 30, 175, 210, 18, LAV), box(42, 50, 158, 194, 8, WHITE), box(70, 12, 130, 55, 10, PALE)
    for y in (85, 115, 145, 170):
        line([62, y, 138, y], 8, PALE)


def thermo(d, p, box, oval, line, cross):
    box(80, 15, 120, 150, 20, LAV), oval(65, 130, 135, 200, LAV), box(93, 70, 107, 165, 7, CORAL), oval(80, 145, 120, 185, CORAL)


def magnify(d, p, box, oval, line, cross):
    line([128, 128, 185, 185], 24, LAV), oval(20, 20, 150, 150, PALE, LAV, 16), cross(85, 85, 34, LAV)


def bottle(d, p, box, oval, line, cross):
    box(60, 15, 140, 55, 10, LAV), box(45, 50, 155, 195, 22, PALE), box(45, 90, 155, 165, 0, LAV), cross(100, 127, 28, WHITE)


def hospital(d, p, box, oval, line, cross):
    box(55, 30, 165, 200, 10, PALE), box(10, 90, 60, 200, 8, LAV), box(160, 90, 210, 200, 8, LAV), cross(110, 65, 26, LAV)
    for x in (75, 125):
        for y in (110, 145):
            box(x, y, x + 20, y + 22, 3, WHITE)
    box(95, 175, 125, 200, 3, LAV)


def pills(d, p, box, oval, line, cross):
    box(20, 70, 180, 140, 35, LAV), box(100, 70, 180, 140, 35, PALE), box(100, 70, 135, 140, 0, PALE)


if __name__ == "__main__":
    art("heart", 520, 410, heart)
    art("kit", 200, 190, kit, 8)
    art("plus", 120, 120, plus, -15)
    art("mask", 200, 170, mask, -18)
    art("stetho", 220, 230, stetho, 12)
    art("clipboard", 200, 220, clipboard, 18)
    art("thermo", 200, 210, thermo, -40)
    art("magnify", 200, 200, magnify)
    art("bottle", 200, 210, bottle, 15)
    art("hospital", 220, 210, hospital)
    art("pills", 200, 210, pills, 35)
    print("art written to", OUT)
