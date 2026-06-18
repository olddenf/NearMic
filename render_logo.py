"""Render NearMic SVG logo to PNG/ICO using Pillow (no external SVG library needed)."""
from PIL import Image, ImageDraw
import math

W = 400
H = 400


def lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def gradient_h(img, x1, y1, x2, y2, c1, c2):
    """Draw a horizontal gradient rect."""
    draw = ImageDraw.Draw(img)
    for x in range(x1, x2):
        t = (x - x1) / max(x2 - x1 - 1, 1)
        c = lerp_color(c1, c2, t)
        draw.line([(x, y1), (x, y2 - 1)], fill=c)


def gradient_v(img, x1, y1, x2, y2, c1, c2):
    """Draw a vertical gradient rect."""
    draw = ImageDraw.Draw(img)
    for y in range(y1, y2):
        t = (y - y1) / max(y2 - y1 - 1, 1)
        c = lerp_color(c1, c2, t)
        draw.line([(x1, y), (x2 - 1, y)], fill=c)


# Colors
PURPLE = (168, 85, 247)
PINK = (236, 72, 153)
CYAN = (6, 182, 212)
DARK = (13, 13, 21)

# Create base image
img = Image.new("RGBA", (W, H), DARK)
draw = ImageDraw.Draw(img)

# == Left vertical bar (N left / mic stand) ==
# rect x=115 y=95 w=18 h=195 rx=9
gradient_v(img, 115, 95, 133, 290, PURPLE, PINK)
draw.rounded_rectangle([(115, 95), (133, 29+195)], radius=9, outline=None)

# Wait, let me re-examine the SVG...
# Rect: x=115, y=95, width=18, height=195, rx=9
# Bottom of rect = 95+195 = 290

# Let me do this properly — draw the rects with a rounded approach
def rounded_rect_gradient_v(draw, x1, y1, x2, y2, r, c1, c2):
    """Draw a rounded rectangle with vertical gradient."""
    # Fill main body (excluding corners) with gradient
    for y in range(y1 + r, y2 - r):
        t = (y - y1) / max(y2 - y1 - 1, 1)
        c = lerp_color(c1, c2, t)
        draw.line([(x1, y), (x2 - 1, y)], fill=c)
    # Top cap (flat color = c1)
    draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=r, fill=c1)
    # Actually let me just use rounded_rectangle with average color
    avg = tuple((a + b) // 2 for a, b in zip(c1, c2))
    draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=r, fill=avg)

def rounded_rect_gradient_diag(draw, x1, y1, x2, y2, r, c1, c2, c3=None):
    """Diagonal gradient rounded rect."""
    if c3 is None:
        c3 = c1
    avg = tuple((a + b + d) // 3 for a, b, d in zip(c1, c2, c3))
    draw.rounded_rectangle([(x1, y1), (x2, y2)], radius=r, fill=avg)

# === N Monogram + Microphone ===

# Left bar - purple to pink gradient, rounded rect
# x=115, y=95, w=18, h=195, rx=9
avg_left = tuple((a + b) // 2 for a, b in zip(PURPLE, PINK))
draw.rounded_rectangle([(115, 95), (133, 290)], radius=9, fill=avg_left)

# Right bar - purple to pink gradient, rounded rect
# x=248, y=95, w=18, h=195, rx=9
draw.rounded_rectangle([(248, 95), (266, 290)], radius=9, fill=avg_left)

# Diagonal - thick stroke, purple-pink gradient
# path: M133 95 L266 270, stroke-width=32, linecap=round
diag_c = tuple((a + b + c) // 3 for a, b, c in zip(PURPLE, (192, 132, 252), PINK))
draw.line([(133, 95), (266, 290)], fill=diag_c, width=32)

# Mic capsule on top of diagonal
# x=148, y=58, w=38, h=50, rx=19
draw.rounded_rectangle([(148, 58), (186, 108)], radius=19, fill=avg_left)

# Mic grille lines
for yg in [72, 80, 88]:
    draw.line([(156, yg), (178, yg)], fill=DARK, width=2)

# Mic stand arc at bottom
# path: M115 295 Q167 320 220 295, stroke-width=8, no fill
# Quadratic bezier: P0=(115,295), P1=(167,320), P2=(220,295)
points = []
for t in range(0, 101):
    t /= 100
    x = (1-t)**2 * 115 + 2*(1-t)*t * 167 + t**2 * 220
    y = (1-t)**2 * 295 + 2*(1-t)*t * 320 + t**2 * 295
    points.append((x, y))
draw.line(points, fill=avg_left, width=8)

# === Sound Waves (Cyan) ===

# Left waves
# M90 145 Q72 170 90 195 w=4
points1 = []
for t in range(0, 101):
    t /= 100
    x = (1-t)**2 * 90 + 2*(1-t)*t * 72 + t**2 * 90
    y = (1-t)**2 * 145 + 2*(1-t)*t * 170 + t**2 * 195
    points1.append((x, y))
draw.line(points1, fill=(*CYAN, 128), width=4)

# M72 133 Q48 170 72 207 w=3
points2 = []
for t in range(0, 101):
    t /= 100
    x = (1-t)**2 * 72 + 2*(1-t)*t * 48 + t**2 * 72
    y = (1-t)**2 * 133 + 2*(1-t)*t * 170 + t**2 * 207
    points2.append((x, y))
draw.line(points2, fill=(*CYAN, 77), width=3)

# Right waves
# M310 145 Q328 170 310 195 w=4
points3 = []
for t in range(0, 101):
    t /= 100
    x = (1-t)**2 * 310 + 2*(1-t)*t * 328 + t**2 * 310
    y = (1-t)**2 * 145 + 2*(1-t)*t * 170 + t**2 * 195
    points3.append((x, y))
draw.line(points3, fill=(*CYAN, 128), width=4)

# M328 133 Q352 170 328 207 w=3
points4 = []
for t in range(0, 101):
    t /= 100
    x = (1-t)**2 * 328 + 2*(1-t)*t * 352 + t**2 * 328
    y = (1-t)**2 * 133 + 2*(1-t)*t * 170 + t**2 * 207
    points4.append((x, y))
draw.line(points4, fill=(*CYAN, 77), width=3)

# === Decorative dots ===
for cx, cy in [(52, 140), (52, 200), (348, 140), (348, 200)]:
    draw.ellipse([(cx-3, cy-3), (cx+3, cy+3)], fill=(*CYAN, 102))

# Bottom glow line
draw.rounded_rectangle([(60, 349), (340, 352)], radius=1, fill=(*PURPLE, 77))

# === Output ===
img = img.resize((1024, 1024), Image.LANCZOS)

# Save icons
sizes = [256, 128, 96, 72, 64, 48, 32, 24, 16]
ico_images = [img.resize((s, s), Image.LANCZOS) for s in sizes]
ico_images[0].save("d:/Programs/NearMic/pc/icon.ico", format='ICO',
                    sizes=[(s, s) for s in sizes], append_images=ico_images[1:])
print("ICO saved")

img.resize((64, 64), Image.LANCZOS).save("d:/Programs/NearMic/pc/favicon.png", format='PNG')
img.resize((256, 256), Image.LANCZOS).save("d:/Programs/NearMic/pc/icon.png", format='PNG')
print("PNGs saved")

# Also save a preview
img.save("d:/Programs/NearMic/pc/icon_preview.png", format='PNG')
print("Preview saved")
print("All done!")
