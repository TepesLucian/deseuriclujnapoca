"""Draw the integration icon: a green waste bin with a calendar badge."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

S = 2048  # draw big, scale down for anti-aliasing
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "custom_components/deseuri_cluj/brand"
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

GREEN = (46, 125, 50, 255)
DARK = (27, 94, 32, 255)
LIGHT = (102, 187, 106, 255)
WHITE = (255, 255, 255, 255)
RED = (229, 57, 53, 255)
GREY = (176, 190, 197, 255)
INK = (38, 50, 56, 255)

def u(x):  # units on a 100 grid
    return int(x * S / 100)


def pill(x0, y0, x1, y1, fill):
    """Vertical capsule without the seam rounded_rectangle leaves at full radius."""
    w = x1 - x0
    d.rectangle([x0, y0 + w // 2, x1, y1 - w // 2], fill=fill)
    d.ellipse([x0, y0, x1, y0 + w], fill=fill)
    d.ellipse([x0, y1 - w, x1, y1], fill=fill)

# handle
d.rounded_rectangle([u(36), u(6), u(58), u(16)], radius=u(3), outline=DARK, width=u(3.2))
# lid
d.rounded_rectangle([u(14), u(13), u(80), u(22)], radius=u(3), fill=DARK)
# body: trapezoid, wider at the top
d.polygon([(u(18), u(25)), (u(76), u(25)), (u(70), u(94)), (u(24), u(94))], fill=GREEN)
# ridges
for x0, x1 in ((31, 34), (45.5, 48.5), (60, 63)):
    top, bot = 33, 82
    pill(u(x0), u(top), u(x1), u(bot), LIGHT)

# calendar badge, lower right
cx0, cy0, cx1, cy1 = 52, 52, 96, 96
d.rounded_rectangle([u(cx0) - u(2), u(cy0) - u(2), u(cx1) + u(2), u(cy1) + u(2)], radius=u(7), fill=(0, 0, 0, 0))
d.rounded_rectangle([u(cx0), u(cy0), u(cx1), u(cy1)], radius=u(6), fill=WHITE, outline=INK, width=u(2.4))
d.rounded_rectangle([u(cx0), u(cy0), u(cx1), u(cy0 + 12)], radius=u(6), fill=RED, outline=INK, width=u(2.4))
d.rectangle([u(cx0) + u(1.2), u(cy0 + 6), u(cx1) - u(1.2), u(cy0 + 12) - u(1.2)], fill=RED)
d.line([u(cx0), u(cy0 + 12), u(cx1), u(cy0 + 12)], fill=INK, width=u(2.4))
# rings
for rx in (62, 86):
    pill(u(rx - 1.8), u(cy0 - 5), u(rx + 1.8), u(cy0 + 4), INK)
# day grid 3x3, one highlighted
gx, gy, step, r = 60.5, 71, 9.5, 2.6
for row in range(3):
    for col in range(3):
        x, y = u(gx + col * step), u(gy + row * step)
        if (row, col) == (1, 1):
            d.ellipse([x - u(4.2), y - u(4.2), x + u(4.2), y + u(4.2)], fill=GREEN)
        else:
            d.ellipse([x - u(r), y - u(r), x + u(r), y + u(r)], fill=GREY)

bbox = img.getbbox()
img = img.crop(bbox)
w, h = img.size
side = max(w, h)
square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
square.paste(img, ((side - w) // 2, (side - h) // 2))
out.mkdir(parents=True, exist_ok=True)
for name, px in (("icon.png", 256), ("icon@2x.png", 512), ("logo.png", 256), ("logo@2x.png", 512)):
    square.resize((px, px), Image.LANCZOS).save(out / name, optimize=True)

print("ok", bbox)
