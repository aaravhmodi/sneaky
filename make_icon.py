"""Draws icon.png: a closed eye on a purple-to-blue gradient."""
from PIL import Image, ImageDraw

S = 2048  # drawn large, then shrunk for smooth edges
a, b = (123, 63, 242), (55, 151, 240)
# a 2x2 image stretched up gives a clean diagonal gradient
corners = Image.new("RGB", (2, 2))
mid = tuple((x + y) // 2 for x, y in zip(a, b))
corners.putdata([a, mid, mid, b])
img = corners.resize((S, S), Image.BILINEAR, box=(0.5, 0.5, 1.5, 1.5))
d = ImageDraw.Draw(img)

W = 108
def stroke(points):  # stamp dots along the path: wide polylines leave nicks
    steps = 400 // (len(points) - 1)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
      for i in range(steps + 1):
        x, y = x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps
        d.ellipse((x - W / 2, y - W / 2, x + W / 2, y + W / 2), fill="white")

def lid(t):  # the closed lid: a downward curve
    p0, p1, p2 = (464, 880), (1024, 1440), (1584, 880)
    return tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t ** 2 * p2[i] for i in (0, 1))

stroke([lid(i / 100) for i in range(101)])
for t, dx, dy in ((.14, -150, 150), (.38, -65, 215), (.62, 65, 215), (.86, 150, 150)):
    x, y = lid(t)
    stroke([(x, y), (x + dx, y + dy)])

img.resize((512, 512), Image.LANCZOS).save("icon.png")
