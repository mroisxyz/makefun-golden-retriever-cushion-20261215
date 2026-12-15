"""Deny Everything: a golden retriever in an exploded sofa cushion.

Draws one 1024x1024 editorial cartoon with nothing but the standard library:
flat vector shapes filled by a scanline rasterizer at 2x supersampling, then
encoded as a PNG with zlib and struct. The joke is carried by the pose: the dog
sits squarely on the evidence, chin up and eyes half shut in serene denial,
while the cushion behind it keeps emptying itself into the room.
"""

import math
import os
import struct
import zlib


class Canvas:
    """An RGB raster with a supersampled backing store, drawn in output pixels."""

    def __init__(self, w, h, ss, bg):
        self.w, self.h, self.ss = w, h, ss
        self.W, self.H = w * ss, h * ss
        self.buf = bytearray(bytes(bg) * (self.W * self.H))

    def _span(self, y, x0, x1, color):
        if x0 < 0:
            x0 = 0
        if x1 > self.W:
            x1 = self.W
        if x1 <= x0:
            return
        base = (y * self.W + x0) * 3
        self.buf[base:base + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def _poly(self, pts, color):
        """Fill a polygon given in backing-store coordinates (even-odd rule)."""
        n = len(pts)
        if n < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.H - 1, int(max(ys)) + 1)
        edges = []
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            if ay == by:
                continue
            edges.append((ax, ay, bx, by))
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for ax, ay, bx, by in edges:
                lo, hi = (ay, by) if ay < by else (by, ay)
                if lo <= yc < hi:
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(round(xs[i])), int(round(xs[i + 1])), color)

    def _s(self, pts):
        k = self.ss
        return [(x * k, y * k) for x, y in pts]

    def polygon(self, pts, color):
        self._poly(self._s(pts), color)

    def ellipse_pts(self, cx, cy, rx, ry, steps=72):
        return [(cx + rx * math.cos(2 * math.pi * i / steps),
                 cy + ry * math.sin(2 * math.pi * i / steps)) for i in range(steps)]

    def ellipse(self, cx, cy, rx, ry, color, steps=72):
        self.polygon(self.ellipse_pts(cx, cy, rx, ry, steps), color)

    def thick_line(self, p0, p1, w, color):
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)

    def outline(self, pts, w, color):
        for i in range(len(pts)):
            self.thick_line(pts[i], pts[(i + 1) % len(pts)], w, color)

    def shape(self, pts, fill, line, w):
        self.outline(pts, w, line)
        self.polygon(pts, fill)

    def blob(self, cx, cy, rx, ry, fill, line, w, steps=72):
        pts = self.ellipse_pts(cx, cy, rx, ry, steps)
        self.shape(pts, fill, line, w)

    def image(self):
        """Box-filter the supersampled buffer down to w x h."""
        ss, W = self.ss, self.W
        w, h = self.w, self.h
        out = bytearray(w * h * 3)
        src = self.buf
        inv = 1.0 / (ss * ss)
        for y in range(h):
            row = bytearray()
            sy = y * ss
            for x in range(w):
                r = g = b = 0
                sx = x * ss
                for dy in range(ss):
                    base = ((sy + dy) * W + sx) * 3
                    for dx in range(ss):
                        o = base + dx * 3
                        r += src[o]
                        g += src[o + 1]
                        b += src[o + 2]
                row += bytes((int(r * inv), int(g * inv), int(b * inv)))
            out[y * w * 3:(y + 1) * w * 3] = row
        return out


def write_png(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ------------------------------------------------------------------ palette
INK = (36, 26, 18)
WALL = (243, 232, 211)
FLOOR = (222, 197, 160)
SOFA = (33, 92, 88)
SOFA_LIGHT = (52, 122, 116)
SOFA_DARK = (22, 66, 63)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (228, 219, 200)
GOLD = (233, 166, 62)
GOLD_DARK = (196, 128, 34)
CREAM = (250, 235, 205)
NOSE = (43, 30, 22)
TONGUE = (226, 106, 120)
COLLAR = (182, 58, 51)


def draw():
    S = 1024
    c = Canvas(S, S, 2, WALL)

    # ---------------------------------------------------------- room
    c.polygon([(0, 0), (1024, 0), (1024, 800), (0, 800)], WALL)
    c.polygon([(0, 800), (1024, 800), (1024, 1024), (0, 1024)], FLOOR)
    c.thick_line((0, 800), (1024, 800), 6, INK)
    # a picture frame, knocked crooked, to sell the chaos
    c.shape([(96, 150), (300, 128), (312, 260), (108, 282)], SOFA_LIGHT, INK, 8)
    c.shape([(120, 172), (288, 154), (296, 240), (128, 258)], WALL, INK, 6)

    # ---------------------------------------------------------- sofa
    c.blob(512, 660, 430, 175, SOFA, INK, 10)
    c.blob(512, 800, 410, 100, SOFA_LIGHT, INK, 10)
    c.blob(140, 700, 92, 150, SOFA, INK, 10)
    c.blob(884, 700, 92, 150, SOFA, INK, 10)
    c.shape([(150, 860), (196, 860), (188, 930), (158, 930)], SOFA_DARK, INK, 8)
    c.shape([(828, 860), (874, 860), (866, 930), (836, 930)], SOFA_DARK, INK, 8)

    # ---------------------------------------------------------- the burst cushion
    c.shape([(196, 610), (392, 596), (404, 700), (208, 716)], SOFA_LIGHT, INK, 8)
    c.shape([(430, 588), (640, 604), (628, 716), (418, 700)], SOFA_LIGHT, INK, 8)
    # the burst seam: a jagged tear across it
    c.polygon([(424, 660), (466, 632), (500, 668), (540, 630), (578, 664), (620, 636), (632, 676),
               (596, 700), (552, 676), (512, 706), (470, 674), (436, 700)], (18, 44, 42))
    # a spring popping out of the tear
    for i in range(4):
        y = 640 + i * 26
        c.thick_line((520, y), (566, y + 14), 12, (150, 158, 162))
        c.thick_line((566, y + 14), (516, y + 26), 12, (196, 202, 205))
    # a needle stuck in the cushion
    c.thick_line((612, 660), (668, 596), 7, (206, 210, 214))
    c.blob(670, 594, 8, 8, (206, 210, 214), INK, 4, steps=24)
    # a thread trailing from the tear
    c.thick_line((436, 690), (398, 744), 5, INK)
    c.thick_line((398, 744), (430, 786), 5, INK)

    # ---------------------------------------------------------- fluff
    pile = [(560, 700, 92), (500, 726, 74), (620, 736, 84), (676, 706, 78), (730, 740, 70),
            (548, 764, 86), (640, 776, 80), (720, 780, 64), (470, 770, 62)]
    for x, y, r in pile:
        c.blob(x, y, r, r * 0.82, FLUFF, INK, 6, steps=40)
        c.blob(x + r * 0.35, y + r * 0.3, r * 0.45, r * 0.36, FLUFF_SHADE, FLUFF_SHADE, 1, steps=24)
    fountain = [(470, 560, 54), (530, 520, 62), (596, 548, 50), (556, 588, 44), (628, 566, 42),
                (498, 610, 46), (650, 512, 34)]
    for x, y, r in fountain:
        c.blob(x, y, r, r * 0.86, FLUFF, INK, 6, steps=40)
    for x, y, r in [(300, 420, 26), (356, 360, 18), (250, 300, 14), (760, 380, 22),
                    (820, 300, 16), (860, 440, 20), (180, 470, 16), (900, 240, 12)]:
        c.blob(x, y, r, r * 0.8, FLUFF, INK, 5, steps=32)

    # ---------------------------------------------------------- the dog
    dx, dy = 700, 470  # head centre
    c.blob(dx, dy + 190, 132, 128, GOLD, INK, 10)
    c.shape([(dx - 78, dy + 236), (dx - 30, dy + 236), (dx - 34, dy + 330), (dx - 82, dy + 330)], GOLD, INK, 8)
    c.shape([(dx + 30, dy + 236), (dx + 78, dy + 236), (dx + 82, dy + 330), (dx + 34, dy + 330)], GOLD, INK, 8)
    c.blob(dx - 58, dy + 336, 34, 20, CREAM, INK, 7)
    c.blob(dx + 58, dy + 336, 34, 20, CREAM, INK, 7)
    c.shape([(dx - 92, dy + 108), (dx + 92, dy + 108), (dx + 84, dy + 140), (dx - 84, dy + 140)], COLLAR, INK, 7)
    c.blob(dx, dy + 148, 16, 16, GOLD, INK, 5, steps=24)

    # ears behind the head
    c.blob(dx - 104, dy + 26, 46, 78, GOLD_DARK, INK, 9)
    c.blob(dx + 104, dy + 26, 46, 78, GOLD_DARK, INK, 9)
    c.blob(dx, dy, 110, 100, GOLD, INK, 10)
    c.blob(dx, dy + 46, 68, 50, CREAM, INK, 8)
    c.blob(dx, dy + 22, 20, 15, NOSE, INK, 5, steps=32)
    # the smile: a wide, unbothered curve
    c.thick_line((dx - 30, dy + 52), (dx, dy + 66), 7, INK)
    c.thick_line((dx, dy + 66), (dx + 30, dy + 52), 7, INK)
    c.blob(dx, dy + 70, 16, 14, TONGUE, INK, 5, steps=28)
    # eyes: half lidded, unshakeable
    for ex in (-42, 42):
        c.blob(dx + ex, dy - 20, 25, 21, (255, 255, 255), INK, 6, steps=32)
        c.blob(dx + ex + 4, dy - 18, 11, 11, NOSE, NOSE, 1, steps=24)
        c.shape([(dx + ex - 27, dy - 34), (dx + ex + 27, dy - 34), (dx + ex + 27, dy - 14),
                 (dx + ex - 27, dy - 22)], GOLD, INK, 6)
    # brows, raised
    c.thick_line((dx - 64, dy - 62), (dx - 22, dy - 70), 9, INK)
    c.thick_line((dx + 22, dy - 70), (dx + 64, dy - 62), 9, INK)
    # one tuft of evidence on the head
    c.blob(dx - 8, dy - 104, 24, 20, FLUFF, INK, 6, steps=28)
    c.blob(dx + 18, dy - 116, 14, 12, FLUFF, INK, 5, steps=24)
    # and a stray bit of fluff stuck to the nose, ignored with the same calm
    c.blob(dx + 10, dy + 14, 9, 7, FLUFF, INK, 3, steps=20)

    # ---------------------------------------------------------- evidence on the floor
    c.blob(260, 946, 26, 18, SOFA_LIGHT, INK, 7, steps=32)
    for hx, hy in ((262, 922), (262, 946), (262, 970)):
        c.blob(hx, hy, 5, 5, INK, INK, 1, steps=12)
    c.blob(748, 960, 20, 15, FLUFF, INK, 5, steps=28)

    return c.image()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    rgb = draw()
    write_png(os.path.join(out_dir, "entry.png"), 1024, 1024, rgb)


if __name__ == "__main__":
    main()
