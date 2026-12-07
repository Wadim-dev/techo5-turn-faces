#!/usr/bin/env python3
"""Draws the faces added since 0.1.1: every frame of each, 256 by 256, as the add-on ships them.
Each face is a few lines of shapes below, played through one shared set of moves (look, blink, think,
speak, smile, be sorry). Nothing here is traced or generated from another picture.
Usage: more_faces.py OUT_DIR [face ...]   (writes OUT_DIR/<face>; needs Pillow)"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 768; O = 256; U = S / 100; TAU = 2 * math.pi
X = lambda v: v * U
W = (255, 255, 255); INK = (30, 26, 36)


class Cv:
    """A canvas 100 by 100 units, and the moves of the frame being drawn."""

    def __init__(s, p):
        s.im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
        s.p = p; s.only = p.get("only", False)

    def ell(s, cx, cy, rx, ry, fill=None, outline=None, w=0):
        if fill and len(fill) == 4 and fill[3] < 255:  # see-through paint is laid over, not written in
            lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse([X(cx - rx), X(cy - ry), X(cx + rx), X(cy + ry)], fill=fill, outline=outline, width=int(X(w)))
            s.im.alpha_composite(lay); return
        s.d.ellipse([X(cx - rx), X(cy - ry), X(cx + rx), X(cy + ry)], fill=fill, outline=outline, width=int(X(w)))

    def poly(s, pts, fill):
        s.d.polygon([(X(x), X(y)) for x, y in pts], fill=fill)

    def line(s, pts, col, w):
        if len(col) == 4 and col[3] < 255:  # see-through paint is laid over, not written in
            lay = Cv(s.p); lay.line(pts, col[:3], w)
            lay.im.putalpha(lay.im.getchannel("A").point(lambda v: v * col[3] // 255)); s.im.alpha_composite(lay.im); return
        q = [(X(x), X(y)) for x, y in pts]; r = X(w) / 2
        s.d.line(q, fill=col, width=int(X(w)), joint="curve")
        for x, y in (q[0], q[-1]): s.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def arc(s, cx, cy, rx, ry, a0, a1, col, w):
        n = 28
        s.line([(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], col, w)

    def rrect(s, x0, y0, x1, y1, r, fill=None, outline=None, w=0):
        s.d.rounded_rectangle([X(x0), X(y0), X(x1), X(y1)], X(r), fill=fill, outline=outline, width=int(X(w)))

    def rot(s, draw, ang, cx, cy):
        """Draws with draw(layer) and lays it on turned by ang degrees round cx, cy."""
        lay = Cv(s.p); draw(lay)
        s.im.alpha_composite(lay.im.rotate(-ang, resample=Image.BICUBIC, center=(X(cx), X(cy))))

    def rell(s, cx, cy, rx, ry, ang, fill):
        s.rot(lambda l: l.ell(cx, cy, rx, ry, fill=fill), ang, cx, cy)

    def glow(s, r=3, k=.6):
        g = s.im.filter(ImageFilter.GaussianBlur(X(r)))
        g.putalpha(g.getchannel("A").point(lambda v: int(min(255, v * k))))
        s.im = Image.alpha_composite(g, s.im); s.d = ImageDraw.Draw(s.im)

    def m(s):
        """How far the mouth is open, 0 to 1: only the loud frames open it."""
        return s.p["mouth"] if s.only else 0

    def eye(s, cx, cy, rx, ry, white=W, iris=None, pupil=INK, line=None, lw=1.5, ir=.66, pr=.5,
            slit=False, hl=True, happy=None, move=.36):
        p = s.p
        if s.only: return
        if p["happy"]:
            s.arc(cx, cy + ry * .3, rx * .85, ry * .75, 205, 335, happy or line or pupil or white, max(lw, 2.6)); return
        if p["open"] < .3:
            s.arc(cx, cy, rx * .85, ry * .4, 15, 165, happy or line or pupil or white, max(lw, 2.4)); return
        lx, ly = p["look"]; ryo = ry * p["open"]
        lay = Cv(p); lay.ell(cx, cy, rx, ryo, fill=white)
        px = cx + lx * rx * move; py = cy + ly * ry * move; r0 = min(rx, ry)
        if iris:
            lay.ell(px, py, r0 * ir, r0 * ir, fill=iris)
            lay.ell(px, py, r0 * ir * .72, r0 * ir * .72, fill=tuple(min(255, int(v * 1.2)) for v in iris))
        if pupil:
            if slit: lay.ell(px, py, r0 * .16, ry * .8, fill=pupil)
            else: lay.ell(px, py, r0 * ir * pr, r0 * ir * pr, fill=pupil)
            if hl:
                lay.ell(px - r0 * .22, py - r0 * .26, r0 * .17, r0 * .17, fill=W)
                lay.ell(px + r0 * .2, py + r0 * .22, r0 * .08, r0 * .08, fill=(255, 255, 255, 190))
        mask = Image.new("L", (S, S), 0); dm = ImageDraw.Draw(mask)
        box = [X(cx - rx), X(cy - ryo), X(cx + rx), X(cy + ryo)]
        dm.ellipse(box, fill=255); lid = None
        if p["sad"] > 0:  # the lid falls to the outer corner
            k = p["sad"]; yo = cy - ryo + 2 * ryo * .55 * k; yi = cy - ryo + 2 * ryo * .1 * k
            yl, yr = (yo, yi) if cx < 50 else (yi, yo)
            if abs(cx - 50) < 1: yl = yr = (yo + yi) / 2
            dm.polygon([(X(cx - rx - 1), X(cy - ryo - 1)), (X(cx + rx + 1), X(cy - ryo - 1)), (X(cx + rx + 1), X(yr)), (X(cx - rx - 1), X(yl))], fill=0)
            lid = [(cx - rx - 1, yl), (cx + rx + 1, yr)]
        if p["lid"] > 0:
            y = cy - ryo + 2 * ryo * p["lid"]
            dm.rectangle([X(cx - rx - 1), X(cy - ryo - 1), X(cx + rx + 1), X(y)], fill=0)
            lid = [(cx - rx - 1, y), (cx + rx + 1, y)]
        s.im.paste(lay.im, (0, 0), ImageChops.multiply(mask, lay.im.getchannel("A")))
        if line:
            ol = Image.new("L", (S, S), 0); ImageDraw.Draw(ol).ellipse(box, outline=255, width=int(X(lw)))
            ol = ImageChops.multiply(ol, mask.filter(ImageFilter.MaxFilter(9)))
            if lid:
                full = Image.new("L", (S, S), 0); ImageDraw.Draw(full).ellipse(box, fill=255)
                ll = Image.new("L", (S, S), 0)
                ImageDraw.Draw(ll).line([(X(a), X(b)) for a, b in lid], fill=255, width=int(X(lw)))
                ol = ImageChops.lighter(ol, ImageChops.multiply(ll, full))
            s.im.paste(Image.new("RGBA", (S, S), line + (255,)), (0, 0), ol)

    def mouth(s, cx, cy, w, col=INK, inside=(120, 30, 50), lw=2, h=None, tongue=(255, 130, 150), flat=.35):
        """The mouth of the mood, or in a loud frame the mouth open by how loud it is."""
        p = s.p
        if p.get("nomouth"): return
        h = h or w * .62

        def curve(sm):
            n = 16
            s.line([(cx + w / 2 * (2 * i / n - 1), cy + sm * w * .32 * (1 - (2 * i / n - 1) ** 2) - sm * w * .12) for i in range(n + 1)], col, lw)
        if not s.only: return curve(p["smile"])
        m = p["mouth"]
        if m < .08: return curve(flat)
        rx = w * (.34 + .1 * m); ry = h * m * .5
        s.ell(cx, cy + ry * .8, rx, ry, fill=inside, outline=col, w=lw)
        if m > .5 and tongue: s.ell(cx, cy + ry * 1.35, rx * .55, ry * .38, fill=tongue)


def moves():
    """Every frame of a face: the phase, its number, and what the face does in it."""
    base = dict(look=(0, 0), open=1, happy=False, sad=0, lid=0, smile=.5, tilt=0, bob=0, perk=0, droop=0, mouth=None, t=0, i=0)
    def f(**kw): return dict(base, **kw)
    for i in range(8):
        t = i / 8
        yield "listen", i, f(mood="listen", t=t, i=i, look=(.25 * math.sin(TAU * t), -.12), open=.1 if i == 6 else 1,
                             tilt=3 * math.sin(TAU * t), perk=max(0, math.sin(TAU * 2 * t)) ** 2)
    for i in range(8):
        t = i / 8
        yield "think", i, f(mood="think", t=t, i=i, look=(.8 * math.cos(TAU * t), -.5 + .35 * math.sin(TAU * t)), lid=.22, smile=.1, tilt=-3)
    for i in range(6):
        yield "reply", i, f(mood="reply", t=i / 6, i=i, open=.1 if i == 4 else 1, nomouth=True)
    for k in range(8):
        yield "mouth", k, f(mood="reply", only=True, mouth=k / 7, i=k)
    for i in range(5):
        yield "done", i, f(mood="done", t=i / 5, i=i, happy=True, smile=1, perk=1, bob=[-6, -8, -4, -1, 0][i], tilt=3)
    for i in range(5):
        k = (i + 1) / 5
        yield "failed", i, f(mood="failed", t=i / 5, i=i, sad=k, look=(0, .5 * k), smile=-k, droop=k, tilt=-2 * k)


# ---------------------------------------------------------------- animals

def dog(s):
    p = s.p; M = lambda: s.mouth(50, 71, 15, col=(50, 32, 30))
    if s.only: return M()
    for g in (-1, 1):
        s.rell(50 + g * 33, 40 + p["droop"] * 6 - p["perk"] * 4, 11, 25, g * (16 + p["droop"] * 16 - p["perk"] * 12), (122, 74, 42))
    s.ell(50, 52, 33, 32, fill=(216, 164, 104)); s.ell(35, 42, 12, 14, fill=(160, 104, 60))
    s.ell(50, 68, 19, 15, fill=(252, 240, 222))
    for cx in (36, 64): s.eye(cx, 43, 7, 8, iris=(96, 58, 30), happy=(50, 32, 30))
    s.ell(50, 60, 6.5, 4.5, fill=(44, 30, 30)); s.ell(48, 58.5, 2, 1, fill=(120, 100, 100))
    if p["happy"]: s.rrect(45.5, 73, 54.5, 85, 4.5, fill=(255, 120, 140)); s.line([(50, 75), (50, 81)], (220, 80, 105), 1)
    M()


def owl(s):
    p = s.p; m = s.m()
    def beak():
        if p.get("nomouth"): return
        s.poly([(44, 58 + m * 3), (56, 58 + m * 3), (50, 66 + m * 9)], (190, 120, 30))
        if m > .1: s.poly([(45.5, 58), (54.5, 58), (50, 62 + m * 6)], (90, 30, 40))
        s.poly([(43, 54), (57, 54), (50, 64)], (250, 180, 50))
    if s.only: return beak()
    s.poly([(18, 30 + p["droop"] * 6), (34, 26), (30, 44)], (110, 76, 52)); s.poly([(82, 30 + p["droop"] * 6), (66, 26), (70, 44)], (110, 76, 52))
    s.ell(50, 54, 36, 36, fill=(134, 94, 62)); s.ell(50, 70, 22, 18, fill=(226, 200, 160))
    for k in range(5): s.arc(34 + k * 8, 70 + (k % 2) * 5, 3, 2.4, 20, 160, (170, 130, 90), 1.2)
    for cx in (33, 67):
        s.ell(cx, 44, 17, 17, fill=(238, 222, 190))
        s.eye(cx, 44, 12, 12, iris=(255, 170, 30), ir=.92, pr=.55, happy=(70, 44, 30), move=.2)
    s.line([(22, 28 + p["sad"] * 5), (44, 34 - p["sad"] * 3)], (88, 58, 40), 3.4); s.line([(78, 28 + p["sad"] * 5), (56, 34 - p["sad"] * 3)], (88, 58, 40), 3.4)
    beak()


def fox(s):
    p = s.p; M = lambda: s.mouth(50, 74, 10, col=(50, 30, 30), lw=1.8)
    if s.only: return M()
    OR = (236, 122, 44)
    for g in (-1, 1):
        a = g * (p["droop"] * 22 - p["perk"] * 6)
        s.rot(lambda l: (l.poly([(50 + g * 14, 34), (50 + g * 36, 6), (50 + g * 40, 40)], OR), l.poly([(50 + g * 22, 32), (50 + g * 34, 14), (50 + g * 36, 34)], (60, 36, 34))), a, 50 + g * 28, 36)
    s.poly([(12, 40), (50, 22), (88, 40), (74, 64), (50, 88), (26, 64)], OR)
    s.poly([(12, 40), (40, 60), (50, 88), (26, 64)], (252, 244, 232)); s.poly([(88, 40), (60, 60), (50, 88), (74, 64)], (252, 244, 232))
    for cx in (35, 65): s.eye(cx, 48, 7, 6, white=(255, 214, 90), pupil=INK, slit=True, hl=False, line=(60, 36, 34), happy=(60, 36, 34))
    s.ell(50, 82, 5, 4, fill=(44, 30, 34)); M()


def panda(s):
    p = s.p; M = lambda: s.mouth(50, 70, 11, col=INK, lw=1.8)
    if s.only: return M()
    PB = (66, 64, 84)
    for g in (-1, 1): s.ell(50 + g * 27, 24 + p["droop"] * 3, 12, 12, fill=PB)
    s.ell(50, 54, 36, 33, fill=(250, 250, 246))
    for g in (-1, 1):
        s.rell(50 + g * 17, 48, 11, 13.5, g * -22, PB)
        s.eye(50 + g * 16, 48, 5.6, 6.2, iris=(60, 44, 40), ir=.95, pr=.6, happy=W)
    s.ell(50, 63, 5, 3.4, fill=PB)
    if p["happy"]:
        for g in (-1, 1): s.ell(50 + g * 26, 64, 5, 3, fill=(255, 170, 180, 170))
    M()


def frog(s):
    p = s.p; m = s.m(); G = (104, 190, 74)
    def M():
        if p.get("nomouth"): return
        if s.only and m > .08:
            s.ell(50, 66 + m * 4, 24, 3 + m * 13, fill=(110, 28, 44), outline=(40, 80, 34), w=1.8)
            if m > .4: s.ell(50, 72 + m * 9, 12, 5 * m, fill=(255, 120, 140))
        else:
            sm = .4 if s.only else p["smile"]
            s.line([(24 + 52 * i / 16, 66 + sm * 9 * (1 - (2 * i / 16 - 1) ** 2) - sm * 3) for i in range(17)], (40, 80, 34), 2.2)
    if s.only: return M()
    s.ell(50, 60, 40, 28, fill=G); s.ell(50, 70, 30, 16, fill=(196, 232, 150))
    for cx in (29, 71):
        s.ell(cx, 32, 15, 15, fill=G)
        s.eye(cx, 32, 11, 11, white=(255, 250, 220), iris=(240, 180, 40), ir=.8, pr=.6, happy=(40, 80, 34))
    for g in (-1, 1):
        s.ell(50 + g * 4, 54, 1.2, 1.2, fill=(40, 80, 34))
        if p["mood"] in ("listen", "done"): s.ell(50 + g * 30, 62, 5, 3.2, fill=(255, 150, 150, 150))
    M()


def bunny(s):
    p = s.p
    def M():
        s.mouth(50, 68, 9, col=(90, 60, 70), lw=1.6, tongue=None)
        if not p.get("nomouth") and s.m() < .3: s.rrect(47.2, 69.5, 52.8, 75, 1, fill=W, outline=(200, 190, 200), w=.6); s.line([(50, 70), (50, 74.5)], (200, 190, 200), .5)
    if s.only: return M()
    for g in (-1, 1):
        a = g * (8 + p["droop"] * 60 - p["perk"] * 6 * (1 if g > 0 else 0))
        s.rot(lambda l: (l.ell(50 + g * 13, 18, 8, 24, fill=(246, 244, 248)), l.ell(50 + g * 13, 19, 4, 18, fill=(255, 180, 196))), a, 50 + g * 13, 40)
    s.ell(50, 60, 30, 28, fill=(246, 244, 248))
    for cx in (37, 63): s.eye(cx, 54, 5, 6.5, white=(70, 44, 60), pupil=None, happy=(70, 44, 60))
    for cx in (37, 63):
        if not p["happy"] and p["open"] > .5: s.ell(cx - 1.4, 51.5, 1.5, 1.5, fill=W)
    for g in (-1, 1): s.ell(50 + g * 20, 64, 5.5, 3.5, fill=(255, 170, 190, 170))
    s.poly([(46.5, 62), (53.5, 62), (50, 66)], (255, 130, 160)); M()


def penguin(s):
    p = s.p; m = s.m()
    def M():
        if p.get("nomouth"): return
        s.poly([(42, 60 + m * 2), (58, 60 + m * 2), (50, 66 + m * 10)], (220, 120, 20))
        if m > .1: s.poly([(44, 60), (56, 60), (50, 63 + m * 6)], (110, 30, 40))
        s.poly([(41, 58), (59, 58), (50, 65)], (255, 170, 40))
    if s.only: return M()
    s.ell(50, 52, 36, 38, fill=(64, 76, 116)); s.ell(38, 54, 17, 23, fill=(250, 250, 252)); s.ell(62, 54, 17, 23, fill=(250, 250, 252)); s.ell(50, 66, 22, 18, fill=(250, 250, 252))
    for cx in (37, 63): s.eye(cx, 46, 5.2, 6.4, white=INK, pupil=None, happy=INK)
    for cx in (37, 63):
        if not p["happy"] and p["open"] > .5: s.ell(cx - 1.4, 43.6, 1.7, 1.7, fill=W)
    for g in (-1, 1): s.ell(50 + g * 22, 60, 5, 3.2, fill=(255, 160, 170, 180))
    s.rell(40 + 6 * math.sin(TAU * p["t"]), 15, 5, 2.4, -30, (64, 76, 116)); M()


def octopus(s):
    p = s.p; C = (160, 96, 220); D = (118, 62, 176)
    def M():
        if p.get("nomouth"): return
        m = s.m()
        if s.only or p["mood"] != "done": s.ell(50, 60 + m * 2, 3.2 + m * 2, 2.6 + m * 5, fill=(70, 30, 100), outline=D, w=1.2)
        else: s.mouth(50, 60, 10, col=(70, 30, 100))
    if s.only: return M()
    for k in range(6):
        x = 17 + k * 13.2; w = 4 * math.sin(TAU * (p["t"] + k / 6)) * (0 if p["mood"] == "failed" else 1)
        s.line([(x, 62), (x + w * .4, 76), (x + w, 86 + (k % 2) * 3 + p["droop"] * 4)], C if k % 2 else D, 8.5)
    s.ell(50, 44, 35, 31, fill=C); s.ell(36, 28, 12, 7, fill=(196, 140, 244, 150))
    for cx in (37, 63): s.eye(cx, 46, 7.5, 9, iris=(60, 30, 90), ir=.9, pr=.6, happy=(70, 30, 100))
    for g in (-1, 1): s.ell(50 + g * 22, 56, 4.6, 3, fill=(255, 150, 200, 150))
    M()


# ---------------------------------------------------------------- spooky and odd

def ghost(s):
    p = s.p; M = lambda: s.mouth(50, 58, 12, col=(50, 54, 90), inside=(50, 54, 90), tongue=None, lw=2.2)
    if s.only: return M()
    t = p["t"]; pts = [(22, 46)]
    pts += [(50 + 28 * math.cos(math.pi + math.pi * i / 20), 46 - 30 * math.sin(math.pi * i / 20)) for i in range(21)]
    pts += [(78 - 56 * i / 24, 84 + 5 * math.sin(TAU * (3 * i / 24 + t)) + p["droop"] * 3) for i in range(25)]
    lay = Cv(p); lay.poly(pts, (244, 246, 255, 235)); lay.ell(50, 46, 28, 30, fill=(244, 246, 255, 235))
    s.im.alpha_composite(lay.im)
    for g in (-1, 1): s.rell(50 + g * 31, 56 - p["perk"] * 8 + p["droop"] * 6, 6, 9, g * -24, (244, 246, 255, 235))
    for cx in (39, 61): s.eye(cx, 42, 5.5, 8, white=(50, 54, 90), pupil=None, happy=(50, 54, 90))
    for g in (-1, 1): s.ell(50 + g * 19, 52, 4.5, 2.8, fill=(160, 190, 255, 150))
    M(); s.glow(3.5, .5)


def alien(s):
    p = s.p; G = (124, 214, 120); M = lambda: s.mouth(50, 76, 8, col=(36, 80, 50), lw=1.6, inside=(36, 80, 50), tongue=None)
    if s.only: return M()
    for g in (-1, 1):
        a = g * (14 + p["droop"] * 30 + 8 * math.sin(TAU * p["t"]))
        s.rot(lambda l: (l.line([(50 + g * 10, 22), (50 + g * 14, 6)], G, 2), l.ell(50 + g * 14, 6, 3.4, 3.4, fill=(255, 240, 120) if p["mood"] != "failed" else (120, 150, 120))), a, 50 + g * 10, 22)
    s.poly([(50 + 35 * math.sin(a) * (1 - .42 * max(0, -math.cos(a)) ** 1.5), 48 - (28 if math.cos(a) > 0 else 42) * math.cos(a)) for a in [TAU * i / 60 for i in range(60)]], G)
    s.ell(38, 26, 10, 5, fill=(180, 240, 170, 140))
    for g in (-1, 1):
        cx = 50 + g * 16
        def e(l, cx=cx): l.eye(cx, 48, 12, 8.5, white=(16, 20, 30), pupil=None)
        if p["happy"]: e(s)
        else:
            s.rot(e, g * 24, cx, 48)
            s.ell(cx - 3 + p["look"][0] * 4, 45 + p["look"][1] * 3, 2.6, 2.6, fill=(255, 255, 255, 230)) if p["open"] > .5 else None
    for g in (-1, 1): s.ell(50 + g * 1.8, 66, .8, 1.2, fill=(36, 80, 50))
    M()


def skull(s):
    p = s.p; m = s.m(); B = (240, 236, 222); Dk = (40, 34, 46)
    def jaw():
        if p.get("nomouth"): return
        y = 72 + m * 9
        if m > .05: s.rrect(36, 70, 64, y + 2, 2, fill=Dk)
        s.rrect(34, y, 66, y + 12, 5, fill=B)
        for k in range(5): s.line([(38.5 + k * 5.7, y + .5), (38.5 + k * 5.7, y + 5)], Dk, 1)
        s.line([(35, y + .2), (65, y + .2)], Dk, 1)
    if s.only: return jaw()
    s.ell(50, 44, 34, 32, fill=B); s.rrect(33, 56, 67, 74, 5, fill=B)
    for k in range(5): s.line([(38.5 + k * 5.7, 68), (38.5 + k * 5.7, 73)], Dk, 1)
    for cx in (35, 65):
        s.ell(cx, 46, 10.5, 11.5, fill=Dk)
        c = {"think": (190, 130, 255), "failed": (255, 90, 80), "done": (255, 210, 90)}.get(p["mood"], (120, 220, 255))
        s.eye(cx, 46, 5.5, 6, white=c, pupil=None, happy=c, move=.8)
    s.poly([(50, 56), (46.5, 64), (53.5, 64)], Dk); jaw()


def pumpkin(s):
    p = s.p; m = s.m(); Y = (255, 226, 110) if p["mood"] != "failed" else (190, 120, 60)
    def M():
        if p.get("nomouth"): return
        sm = p["smile"] if not s.only else .6
        top = [(26 + 48 * i / 8, 64 + sm * 7 * (1 - (i / 4 - 1) ** 2) - sm * 3 + (2.2 if i % 2 else -2.2)) for i in range(9)]
        bot = [(x, y + 3 + m * 13 + (0 if 0 < i < 8 else -3)) for i, (x, y) in reversed(list(enumerate(top)))]
        s.poly(top + bot, Y)
    if s.only: return M()
    s.rrect(46, 8, 55, 24, 3, fill=(84, 150, 60)); s.arc(58, 16, 7, 6, 180, 320, (84, 150, 60), 1.8)
    for rx, c in ((40, (226, 110, 24)), (28, (240, 130, 34)), (14, (250, 150, 48))): s.ell(50, 56, rx, 34, fill=c)
    for g in (-1, 1):
        cx = 50 + g * 18; d = p["sad"] * 5
        if p["happy"]: s.arc(cx, 46, 8, 7, 205, 335, Y, 3.4)
        elif p["open"] < .5: s.line([(cx - 8, 44), (cx + 8, 44)], Y, 2.6)
        else:
            s.poly([(cx - 9, 50), (cx + 9, 50), (cx + g * (2 - p["look"][0] * 4 * g), 34 + d)], Y)
            s.ell(cx + p["look"][0] * 3, 46 + p["look"][1] * 2, 2.6, 3, fill=(120, 50, 10))
    s.poly([(50, 52), (46.5, 58), (53.5, 58)], Y); M(); s.glow(2.5, .35)


def monster(s):
    p = s.p; C = (120, 88, 220); m = s.m()
    def M():
        if p.get("nomouth"): return
        if s.only and m > .08:
            s.ell(50, 70 + m * 3, 15, 2 + m * 11, fill=(60, 20, 60), outline=(60, 36, 130), w=1.6)
            for x in (41, 47, 53, 59): s.poly([(x - 2.4, 69.5), (x + 2.4, 69.5), (x, 74)], W)
        else:
            s.mouth(50, 70, 26, col=(60, 36, 130), lw=2.2)
            if not s.only and p["smile"] > 0:
                for x in (42, 58): s.poly([(x - 2.2, 72 + p["smile"] * 3), (x + 2.2, 72 + p["smile"] * 3.4), (x, 77 + p["smile"] * 3)], W)
    if s.only: return M()
    for g in (-1, 1): s.poly([(50 + g * 20, 26), (50 + g * 34, 4 + p["droop"] * 8), (50 + g * 30, 30)], (250, 236, 200))
    n = 44; t = p["t"]
    s.poly([(50 + (36 + (4 if i % 2 else 0) + (1.2 * math.sin(TAU * (t + i / 6)) if i % 2 else 0)) * math.cos(TAU * i / n), 54 + (33 + (4 if i % 2 else 0)) * math.sin(TAU * i / n)) for i in range(n)], C)
    for cx, cy, r in ((32, 46, 8), (50, 38, 10.5), (68, 46, 8)): s.eye(cx, cy, r, r, iris=(80, 200, 160), ir=.8, pr=.55, happy=(40, 20, 90))
    for x, y in ((28, 64), (72, 62), (62, 82), (36, 80)): s.ell(x, y, 2.6, 2.6, fill=(150, 120, 240))
    M()


def blob(s):
    p = s.p; M = lambda: s.mouth(50, 66, 13, col=(20, 90, 80), inside=(20, 90, 80), tongue=(140, 240, 200))
    if s.only: return M()
    t = p["t"]; n = 60; wob = 0 if p["mood"] == "failed" else 1
    pts = []
    for i in range(n):
        a = TAU * i / n; sq = max(0, math.sin(a))  # the foot is flat
        r = 33 + wob * (2.2 * math.sin(3 * a + TAU * t) + 1.5 * math.sin(5 * a - TAU * t))
        pts.append((50 + r * 1.1 * math.cos(a), 56 + r * (1 - .28 * sq - .1 * p["droop"]) * math.sin(a) + p["droop"] * 6))
    lay = Cv(p); lay.poly(pts, (64, 214, 170, 225)); s.im.alpha_composite(lay.im)
    s.ell(34, 40, 9, 5, fill=(200, 255, 235, 150)); s.ell(26, 50, 2.4, 2.4, fill=(200, 255, 235, 150))
    for k, x in enumerate((24, 76)): s.ell(x, 84 + 2 * math.sin(TAU * (t + k / 2)), 3, 3.6, fill=(64, 214, 170, 225))
    for cx in (38, 62): s.eye(cx, 52, 7, 8.5, iris=(20, 90, 80), ir=.95, pr=.6, happy=(20, 90, 80))
    M()


def snowman(s):
    p = s.p
    def M():
        if p.get("nomouth"): return
        m = s.m(); sm = p["smile"] if not s.only else .5
        if m > .1: s.ell(50, 70 + m * 2, 6 + m * 2, 2 + m * 7, fill=INK); return
        for i in range(6): s.ell(36 + i * 5.6, 68 + sm * 6 * (1 - (i / 2.5 - 1) ** 2) - sm * 2, 1.7, 1.7, fill=INK)
    if s.only: return M()
    s.ell(50, 58, 34, 33, fill=(248, 250, 255)); s.ell(60, 68, 20, 18, fill=(228, 236, 250)); s.ell(48, 56, 30, 29, fill=(248, 250, 255))
    s.rot(lambda l: (l.rrect(22, 22, 78, 28, 2.5, fill=(40, 40, 54)), l.rrect(33, 2, 67, 24, 3, fill=(40, 40, 54)), l.rrect(33, 17, 67, 22, 0, fill=(220, 60, 60))), -6 + p["droop"] * 10, 50, 26)
    for cx in (38, 62): s.eye(cx, 47, 4.2, 4.8, white=INK, pupil=None, happy=INK)
    s.poly([(50, 55), (50, 61), (70 + p["look"][0] * 3, 60 + p["look"][1] * 2)], (255, 140, 40)); M()
    if p["mood"] in ("listen", "think"):
        random.seed(7)
        for k in range(7):
            x = random.uniform(8, 92); y = (random.uniform(0, 100) + p["t"] * 100) % 100
            s.ell(x, y, 1.3, 1.3, fill=(255, 255, 255, 220))


# ---------------------------------------------------------------- sky and elements

def sun(s):
    p = s.p; M = lambda: s.mouth(50, 60, 14, col=(150, 70, 20), inside=(170, 60, 40))
    if s.only: return M()
    a0 = 360 * p["t"] / 12 * (4 if p["mood"] == "think" else 1)
    for k in range(12):
        ln = (11 if k % 2 else 7) * (1 + .5 * p["perk"]) * (1 - .6 * p["droop"])
        s.rot(lambda l: l.rrect(47.2, 50 - 34 - ln, 52.8, 50 - 31, 2.8, fill=(255, 190, 50)), a0 + k * 30, 50, 50)
    s.ell(50, 50, 28, 28, fill=(255, 214, 70)); s.ell(50, 50, 28, 28, outline=(255, 180, 40), w=1.6)
    for cx in (40, 60): s.eye(cx, 46, 4, 5.5, white=(110, 56, 20), pupil=None, happy=(110, 56, 20))
    for g in (-1, 1): s.ell(50 + g * 17, 56, 5, 3.2, fill=(255, 140, 90, 170))
    M()


def moon(s):
    p = s.p; M = lambda: s.mouth(52, 66, 10, col=(90, 96, 130), inside=(60, 64, 100), tongue=None, lw=1.8)
    if s.only: return M()
    random.seed(3)
    for k in range(7):
        x, y = random.choice([(10, 14), (88, 20), (92, 70), (8, 78), (20, 44), (80, 90), (64, 6)][k:k + 1])
        r = 1.2 + 2.4 * max(0, math.sin(TAU * (p["t"] + k / 7))) * (0 if p["mood"] == "failed" else 1)
        s.poly([(x, y - r * 1.6), (x + r * .4, y - r * .4), (x + r * 1.6, y), (x + r * .4, y + r * .4), (x, y + r * 1.6), (x - r * .4, y + r * .4), (x - r * 1.6, y), (x - r * .4, y - r * .4)], (255, 244, 190))
    s.ell(50, 52, 33, 33, fill=(226, 230, 244)); s.ell(56, 56, 27, 27, fill=(240, 243, 252))
    for x, y, r in ((30, 36, 5), (70, 30, 3.5), (74, 70, 6), (30, 72, 3), (48, 26, 2.4)): s.ell(x, y, r, r, fill=(204, 210, 230))
    for cx in (42, 64): s.eye(cx, 50, 5.5, 6.5, iris=(70, 80, 130), ir=.95, pr=.6, happy=(90, 96, 130), line=(150, 156, 190), lw=1)
    for g in (-1, 1): s.ell(53 + g * 19, 60, 4.6, 2.8, fill=(255, 170, 190, 130))
    M()


def cloud(s):
    p = s.p; M = lambda: s.mouth(50, 60, 11, col=(90, 110, 150), inside=(90, 110, 150), tongue=None)
    if s.only: return M()
    c = (250, 252, 255) if p["mood"] != "failed" else tuple(int(250 - 70 * p["sad"]) for _ in range(3))
    dx = 2 * math.sin(TAU * p["t"]) if p["mood"] == "listen" else 0
    for x, y, r in ((30, 54, 17), (46, 40, 20), (64, 46, 17), (74, 58, 13), (50, 60, 18)): s.ell(x + dx, y, r, r, fill=c)
    s.rrect(18 + dx, 54, 86 + dx, 71, 8.5, fill=c)
    for cx in (41, 59): s.eye(cx + dx, 50, 3.6, 4.6, white=(70, 86, 120), pupil=None, happy=(70, 86, 120))
    for g in (-1, 1): s.ell(50 + g * 17 + dx, 58, 4.4, 2.6, fill=(255, 160, 180, 150))
    if p["mood"] == "failed":
        for k in range(5):
            y = 76 + ((p["i"] * 5 + k * 7) % 18)
            s.line([(26 + k * 12, y), (25 + k * 12, y + 4)], (110, 170, 255), 1.8)
    if p["mood"] == "think":
        for k in range(3): s.ell(40 + k * 10, 82, 2.6, 2.6, fill=(250, 252, 255, 255 if (p["i"] // 2) % 3 == k else 90))
    if p["mood"] == "done":
        for k, c2 in enumerate(((255, 110, 110), (255, 200, 90), (120, 220, 140), (110, 170, 255))): s.arc(50, 92, 30 - k * 3.2, 16 - k * 2.4, 200, 340, c2, 2.4)
    M()


def flame(s):
    p = s.p; M = lambda: s.mouth(50, 70, 10, col=(120, 40, 10), inside=(120, 40, 10), tongue=None)
    if s.only: return M()
    t = p["t"]; low = .75 if p["mood"] == "failed" else 1
    def tongue(sc, col, ph):
        pts = []
        for i in range(41):
            a = math.pi * i / 40; r = 30 * sc
            pts.append((50 + r * math.cos(a), 62 + r * .8 * math.sin(a)))
        tipx = 50 + 7 * math.sin(TAU * (t + ph)); tipy = 62 - 56 * sc * low
        pts += [(50 - 30 * sc + 6 * sc, 46), (tipx - 9 * sc, tipy + 22 * sc), (tipx, tipy), (tipx + 6 * sc, tipy + 20 * sc), (50 + 30 * sc - 4 * sc, 44)]
        s.poly(pts, col)
    c = [(244, 96, 30), (255, 160, 40), (255, 226, 110)] if p["mood"] != "failed" else [(120, 110, 150), (150, 150, 190), (200, 204, 230)]
    tongue(1, c[0], 0); tongue(.74, c[1], .3); tongue(.46, c[2], .6)
    for cx in (40, 60): s.eye(cx, 60, 4, 5.6, white=(90, 30, 10), pupil=None, happy=(90, 30, 10))
    M(); s.glow(3, .45)


def planet(s):
    p = s.p; M = lambda: s.mouth(50, 60, 11, col=(40, 60, 110), inside=(40, 60, 110), tongue=None)
    if s.only: return M()
    a = -18 + 4 * math.sin(TAU * p["t"]); R = (255, 214, 140)
    s.rot(lambda l: l.arc(50, 52, 44, 11, 180, 360, R, 3.4), a, 50, 52)
    s.ell(50, 52, 27, 27, fill=(96, 150, 240)); s.ell(42, 42, 16, 9, fill=(130, 180, 250)); s.ell(58, 66, 14, 6, fill=(72, 120, 214))
    s.rot(lambda l: l.arc(50, 52, 44, 11, 0, 180, R, 3.4), a, 50, 52)
    k = (p["t"] * 360 * (2 if p["mood"] == "think" else 1)) % 360
    s.rot(lambda l: l.ell(50 + 44 * math.cos(math.radians(k)), 52 + 11 * math.sin(math.radians(k)), 4, 4, fill=(240, 240, 250)), a, 50, 52)
    for cx in (41, 59): s.eye(cx, 48, 4, 5.4, white=(24, 40, 90), pupil=None, happy=(24, 40, 90))
    for cx in (41, 59):
        if not p["happy"] and p["open"] > .5: s.ell(cx - 1.2, 46, 1.3, 1.3, fill=W)
    M()


# ---------------------------------------------------------------- machines and light

def visor(s):
    p = s.p; m = s.m(); C = {"think": (190, 130, 255), "failed": (255, 90, 80), "done": (255, 210, 90), "reply": (90, 255, 170)}.get(p["mood"], (80, 210, 255))
    def M():
        if p.get("nomouth"): return
        for k in range(7):
            h = 1 + m * [4, 7, 10, 12, 10, 7, 4][k] * (1 if s.only else 0)
            s.rrect(31.6 + k * 5.6, 73 - h / 2, 34.8 + k * 5.6, 73 + h / 2, 1.4, fill=C)
    if s.only: return M()
    s.rrect(14, 12, 86, 88, 22, fill=(44, 50, 66)); s.rrect(14, 12, 86, 88, 22, outline=(90, 100, 124), w=1.6)
    s.rrect(20, 30, 80, 58, 13, fill=(12, 14, 22))
    lay = Cv(p)
    if p["mood"] == "think":
        x = 50 + 22 * math.sin(TAU * p["t"]); lay.rrect(x - 7, 40, x + 7, 48, 4, fill=C)
    else:
        for g in (-1, 1):
            cx = 50 + g * 14 + p["look"][0] * 3
            if p["happy"]: lay.arc(cx, 47, 7, 6, 205, 335, C, 3)
            elif p["sad"]: lay.line([(cx - g * 6, 41 + 5 * p["sad"]), (cx + g * 6, 41 - 2 * p["sad"] + 5)], C, 3.2)
            else: lay.rrect(cx - 5.5, 44 - 7 * p["open"], cx + 5.5, 44 + 7 * p["open"] + .01, min(4, 7 * p["open"]), fill=C)
    lay.glow(2, 2); s.im.alpha_composite(lay.im); s.d = ImageDraw.Draw(s.im)
    for g in (-1, 1): s.rrect(50 + g * 39 - 3, 40, 50 + g * 39 + 3, 60, 2, fill=(90, 100, 124))
    M()


def tinbot(s):
    p = s.p; m = s.m()
    def M():
        if p.get("nomouth"): return
        s.rrect(30, 64, 70, 78, 3, fill=(50, 56, 66))
        n = round(m * 6) if s.only else {"done": 6, "failed": 0}.get(p["mood"], 2)
        for k in range(6):
            on = abs(k - 2.5) < n / 2
            s.rrect(32.6 + k * 6, 66.5, 37 + k * 6, 75.5, 1, fill=(255, 190, 60) if on else (86, 94, 108))
    if s.only: return M()
    bl = p["mood"] == "think" and p["i"] % 2 == 0 or p["mood"] in ("done", "listen")
    s.line([(50, 20), (50 + p["droop"] * 6, 8)], (150, 158, 170), 2)
    s.ell(50 + p["droop"] * 6, 7, 4.4, 4.4, fill=(255, 90, 80) if bl else (120, 60, 60))
    for g in (-1, 1): s.rrect(50 + g * 39 - 5, 42, 50 + g * 39 + 5, 60, 2, fill=(120, 128, 142))
    s.rrect(16, 20, 84, 86, 8, fill=(176, 184, 196)); s.rrect(16, 20, 84, 86, 8, outline=(120, 128, 142), w=1.6)
    for x, y in ((21, 25), (79, 25), (21, 81), (79, 81)): s.ell(x, y, 1.6, 1.6, fill=(120, 128, 142))
    for cx in (35, 65):
        s.ell(cx, 44, 12, 12, fill=(60, 66, 78))
        s.eye(cx, 44, 9, 9, white=(255, 244, 190), iris=(255, 190, 60), ir=.75, pr=.5, happy=(255, 220, 110))
    M()


def scope(s):
    p = s.p; m = s.m(); G = (90, 255, 150) if p["mood"] != "failed" else (255, 110, 90)
    def M():
        if p.get("nomouth"): return
        amp = (m * 11 if s.only else {"done": 0, "failed": 0}.get(p["mood"], 1.2))
        lay = Cv(p); n = 48
        if not s.only and p["mood"] in ("done", "failed"):
            sm = p["smile"]; pts = [(26 + 48 * i / n, 68 + sm * 9 * (1 - (2 * i / n - 1) ** 2) - sm * 3) for i in range(n + 1)]
        else:
            pts = [(26 + 48 * i / n, 68 + amp * math.sin(TAU * 3 * i / n + p["i"]) * math.sin(math.pi * i / n)) for i in range(n + 1)]
        lay.line(pts, G, 1.8); lay.glow(1.6, 2.2); s.im.alpha_composite(lay.im); s.d = ImageDraw.Draw(s.im)
    if s.only: return M()
    s.rrect(8, 10, 92, 90, 14, fill=(70, 74, 84)); s.rrect(14, 16, 86, 84, 22, fill=(10, 26, 20))
    for k in range(1, 6):
        s.line([(14 + k * 12, 18), (14 + k * 12, 82)], (30, 70, 50), .4); s.line([(16, 16 + k * 11.3), (84, 16 + k * 11.3)], (30, 70, 50), .4)
    lay = Cv(p)
    if p["mood"] == "think":
        t = p["t"]; lay.line([(50 + 22 * math.sin(TAU * (i / 60) * 3 + TAU * t), 44 + 12 * math.sin(TAU * (i / 60) * 2)) for i in range(61)], G, 1.6)
    else:
        for g in (-1, 1):
            cx = 50 + g * 15 + p["look"][0] * 3; cy = 44 + p["look"][1] * 2
            if p["happy"]: lay.arc(cx, cy + 3, 7, 6, 205, 335, G, 1.8)
            elif p["sad"]: lay.line([(cx - g * 7, cy + 2), (cx + g * 6, cy - 3)], G, 1.8); lay.arc(cx, cy + 5, 5, 3, 0, 180, G, 1.8)
            else: lay.arc(cx, cy, 6.5, max(.6, 7.5 * p["open"]), 0, 360, G, 1.8)
    lay.glow(1.6, 2.2); s.im.alpha_composite(lay.im); s.d = ImageDraw.Draw(s.im)
    M()


def tv(s):
    p = s.p; M = lambda: s.mouth(46, 62, 12, col=(30, 60, 70), inside=(30, 60, 70), tongue=None)
    if s.only: return M()
    for g in (-1, 1): s.line([(50, 22), (50 + g * (16 + p["perk"] * 4), 4 + p["droop"] * 8)], (150, 150, 160), 1.6)
    s.rrect(8, 20, 92, 86, 10, fill=(196, 96, 60)); s.rrect(8, 20, 92, 86, 10, outline=(140, 60, 36), w=1.6)
    scr = (150, 226, 220) if p["mood"] != "failed" else (120, 130, 136)
    s.rrect(15, 27, 76, 79, 12, fill=scr)
    if p["mood"] == "failed":
        random.seed(p["i"])
        for k in range(160): x = random.uniform(17, 73); y = random.uniform(30, 77); s.rrect(x, y, x + 1.6, y + .8, 0, fill=random.choice([(230, 230, 230), (60, 60, 70)]))
    else:
        y = 36 + (p["i"] * 7) % 36; s.rrect(17, y, 74, y + 2, 0, fill=(190, 244, 238))
    for x, y in ((84, 36), (84, 48)): s.ell(x, y, 4, 4, fill=(240, 220, 180)); s.line([(84, y), (84 + 3 * math.cos(p["t"] * TAU + y), y + 3 * math.sin(p["t"] * TAU + y))], (140, 60, 36), 1)
    for k in range(4): s.line([(80, 60 + k * 4.4), (88, 60 + k * 4.4)], (140, 60, 36), 1)
    for cx in (34, 58): s.eye(cx, 46, 4.6, 6.2, white=(30, 60, 70), pupil=None, happy=(30, 60, 70))
    M()


def neon(s):
    p = s.p; A = (255, 70, 200); B = (70, 230, 255)
    off = p["mood"] == "failed" and p["i"] in (1, 3)
    if off: A = (110, 50, 96); B = (50, 96, 110)
    def M():
        s.mouth(50, 64, 20, col=A, inside=(60, 10, 50, 120), tongue=None, lw=2.4)
    if s.only: M(); s.glow(2.4, 2.4); return
    s.arc(50, 50, 38, 38, 20 + 360 * p["t"] * (1 if p["mood"] == "think" else 0), 340 + 360 * p["t"] * (1 if p["mood"] == "think" else 0), B, 2.4)
    for g in (-1, 1):
        cx = 50 + g * 15 + p["look"][0] * 3; cy = 42 + p["look"][1] * 3
        if p["happy"]: s.arc(cx, cy + 3, 7, 6, 205, 335, A, 2.4)
        elif p["open"] < .5: s.line([(cx - 6, cy), (cx + 6, cy)], A, 2.4)
        else:
            s.arc(cx, cy, 6, 7, 0, 360, A, 2.4)
            if p["sad"]: s.line([(cx - g * 8, cy - 8 - p["sad"] * 0), (cx + g * 6, cy - 12 - p["sad"] * 0 + 0)], B, 2.2)
    M(); s.glow(2.4, 2.4)


def sketch(s):
    p = s.p; random.seed(p["i"] * 7 + {"listen": 1, "think": 2, "reply": 3, "done": 4, "failed": 5}[p["mood"]] + (50 if s.only else 0))
    C = (245, 242, 232); j = lambda v, a=.9: v + random.uniform(-a, a)
    def wob(pts, w=2): s.line([(j(x), j(y)) for x, y in pts], C, w)
    def M():
        if p.get("nomouth"): return
        m = s.m()
        if s.only and m > .08:
            wob([(50 + (7 + 2 * m) * math.cos(TAU * i / 14), 68 + m * 3 + (1.5 + m * 8) * math.sin(TAU * i / 14)) for i in range(16)])
        else:
            sm = .4 if s.only else p["smile"]
            wob([(38 + 24 * i / 8, 68 + sm * 8 * (1 - (i / 4 - 1) ** 2) - sm * 3) for i in range(9)])
    if s.only: return M()
    for rr in (0, 1.6): wob([(50 + (36 - rr) * math.cos(TAU * i / 26 + rr), 50 + (35 - rr) * math.sin(TAU * i / 26 + rr)) for i in range(28)], 1.6)
    for k in range(5): wob([(34 + k * 8, 17 - (k % 2) * 4), (30 + k * 8 + p["droop"] * 3, 6 + (k % 3) * 2 + p["droop"] * 8)], 1.6)
    for g in (-1, 1):
        cx = 50 + g * 14 + p["look"][0] * 3; cy = 44 + p["look"][1] * 3
        if p["happy"]: wob([(cx - 6, cy + 2), (cx, cy - 4), (cx + 6, cy + 2)])
        elif p["open"] < .5: wob([(cx - 6, cy), (cx + 6, cy)])
        else:
            wob([(cx + 5 * math.cos(TAU * i / 10), cy + 6 * math.sin(TAU * i / 10)) for i in range(12)], 1.6)
            s.ell(j(cx + p["look"][0] * 2, .4), j(cy + p["look"][1] * 2, .4), 2.4, 2.4, fill=C)
        if p["sad"] or p["mood"] == "think": wob([(cx - g * 7, cy - 9 - (4 if p["mood"] == "think" and g > 0 else 0)), (cx + g * 6, cy - 12 + p["sad"] * 5 - (4 if p["mood"] == "think" and g > 0 else 0))], 1.6)
    M()


def cyclops(s):
    """One eye and no mouth: it speaks with rings round the eye."""
    p = s.p; C = {"think": (190, 130, 255), "failed": (255, 110, 90), "done": (255, 210, 90)}.get(p["mood"], (70, 200, 255))
    if s.only:
        m = p["mouth"]
        if m > .08:
            for k in range(3):
                if m > k / 3: s.arc(50, 50, 38 + k * 4.4, 38 + k * 4.4, 0, 360, (90, 255, 170, int(230 * min(1, (m - k / 3) * 3))), 1.6)
        return
    lx, ly = p["look"]; op = p["open"]
    if p["happy"] or op < .3:
        a = (200, 340, 58) if p["happy"] else (20, 160, 44)
        s.arc(50, a[2], 30, 20, a[0], a[1], C if p["happy"] else (200, 206, 226), 4)
        for k in range(5):
            q = math.radians((230 if p["happy"] else 50) + k * 20)
            s.line([(50 + 32 * math.cos(q), a[2] + 22 * math.sin(q)), (50 + 39 * math.cos(q), a[2] + 29 * math.sin(q))], (200, 206, 226), 1.4)
        return
    lay = Cv(p); lay.ell(50, 50, 33, 33 * max(.08, op), fill=(246, 248, 255))
    px = 50 + lx * 11; py = 50 + ly * 11
    lay.ell(px, py, 18, 18, fill=C); lay.ell(px, py, 14, 14, fill=tuple(min(255, int(v * 1.25)) for v in C))
    for k in range(12): lay.line([(px + 8 * math.cos(TAU * k / 12), py + 8 * math.sin(TAU * k / 12)), (px + 16 * math.cos(TAU * k / 12), py + 16 * math.sin(TAU * k / 12))], C, .8)
    pr = 8.5 if p["mood"] == "listen" else 6
    lay.ell(px, py, pr, pr, fill=(14, 14, 24)); lay.ell(px - 5, py - 6, 3.4, 3.4, fill=W); lay.ell(px + 5, py + 5, 1.6, 1.6, fill=(255, 255, 255, 200))
    mask = Image.new("L", (S, S), 0); dm = ImageDraw.Draw(mask); ry = 33 * max(.08, op)
    dm.ellipse([X(17), X(50 - ry), X(83), X(50 + ry)], fill=255)
    cut = p["lid"] * .8 + p["sad"] * .45
    if cut: dm.rectangle([0, 0, S, X(50 - ry + 2 * ry * cut)], fill=0)
    s.im.paste(lay.im, (0, 0), ImageChops.multiply(mask, lay.im.getchannel("A")))
    s.arc(50, 50, 33, ry, 0, 360, (200, 206, 226), 1.6)
    if cut: s.line([(18, 50 - ry + 2 * ry * cut), (82, 50 - ry + 2 * ry * cut)], (200, 206, 226), 2)
    for k in range(5): s.line([(50 + 35 * math.cos(math.radians(230 + k * 20)), 50 + 35 * math.sin(math.radians(230 + k * 20)) * op), (50 + 42 * math.cos(math.radians(230 + k * 20)), 50 + 42 * math.sin(math.radians(230 + k * 20)) * op + p["sad"] * 4)], (200, 206, 226), 1.4)


# ---------------------------------------------------------------- people

def person(s, skin, hair, back=None, front=None, eye=(84, 56, 40), beard=None, extra=None, kid=False, brow=None):
    """A head: back is drawn behind it, beard and front over the skin, extra over everything."""
    p = s.p; M = lambda: s.mouth(50, 70, 11 if kid else 13, col=(150, 60, 70), inside=(110, 30, 45), lw=2)
    if s.only: return M()
    sh = tuple(int(v * .82) for v in skin); brow = brow or tuple(int(v * .7) for v in hair)
    if back: back(s)
    for g in (-1, 1): s.ell(50 + g * 27, 53, 5, 7, fill=sh)
    s.ell(50, 52, 27, 31, fill=skin)
    if beard: beard(s)
    for g in (-1, 1):
        cx = 50 + g * 11.5; r = 6.6 if kid else 5.6
        s.eye(cx, 49, r, r + .3, iris=eye, ir=.9, pr=.55, happy=brow)
        up = 2.5 if p["mood"] == "listen" else (3 if p["mood"] == "think" and g > 0 else 0)
        s.line([(cx - g * 5.5, 40 - up - p["sad"] * 3), (cx + g * 6, 40.5 - up + p["sad"] * 2)], brow, 2)
    s.arc(50, 58, 3, 2.4, 20, 160, sh, 1.5)
    for g in (-1, 1): s.ell(50 + g * 17, 62, 4.6, 3, fill=(255, 110, 110, 80))
    if front: front(s)
    M()
    if extra: extra(s)


def cap(s, col, y=33, ry=16):
    """Hair over the top of the head, down to the forehead."""
    lay = Cv(s.p); lay.ell(50, 52, 28.2, 32.2, fill=col)
    lay.d.rectangle([0, X(y + ry * .45), S, S], fill=(0, 0, 0, 0)); s.im.alpha_composite(lay.im)


def glasses(s, col=(60, 60, 80)):
    for g in (-1, 1): s.ell(50 + g * 11.5, 49, 8.6, 8.6, outline=col, w=1.5); s.line([(50 + g * 20, 48), (50 + g * 27, 46)], col, 1.5)
    s.line([(47, 48), (53, 48)], col, 1.5)


def woman(s):
    H = (120, 66, 40)
    person(s, (240, 200, 170), H, back=lambda s: (s.ell(50, 50, 35, 36, fill=H), s.rrect(15, 50, 85, 92, 14, fill=H)),
           front=lambda s: (cap(s, H, 32, 14), s.rell(36, 34, 16, 9, -28, H), s.rell(66, 33, 14, 8, 24, H)),
           extra=lambda s: [s.ell(50 + g * 27, 62, 2, 2, fill=(255, 214, 110)) for g in (-1, 1)])


def man(s):
    H = (50, 40, 44)
    person(s, (198, 150, 110), H, front=lambda s: cap(s, H, 30, 12),
           beard=lambda s: (s.ell(50, 68, 25, 17, fill=H), s.ell(50, 52, 25.5, 22, fill=(198, 150, 110)), s.ell(50, 70, 10.5, 6.5, fill=(198, 150, 110))))


def girl(s):
    H = (240, 196, 90); p = s.p
    person(s, (250, 214, 190), H, kid=True, eye=(60, 120, 170),
           back=lambda s: [(s.rell(50 + g * 34, 46 + p["droop"] * 6, 9, 17, g * (-18 + 8 * math.sin(TAU * p["t"])), H), s.ell(50 + g * 28, 33, 4.4, 4.4, fill=(255, 90, 130))) for g in (-1, 1)],
           front=lambda s: (cap(s, H, 33, 13), [s.ell(x, 59, .9, .9, fill=(214, 150, 120)) for x in (38, 41, 59, 62)]))


def boy(s):
    H = (40, 30, 30); R = (230, 70, 60)
    person(s, (150, 104, 74), H, kid=True, eye=(50, 34, 26),
           front=lambda s: (cap(s, R, 31, 13), s.rot(lambda l: l.rrect(20, 34, 62, 40, 3, fill=(190, 50, 44)), -8, 40, 37), s.ell(50, 22, 2.4, 2, fill=(190, 50, 44))))


def grandma(s):
    H = (206, 206, 216)
    person(s, (236, 196, 170), H, brow=(150, 150, 160), eye=(90, 110, 130),
           back=lambda s: (s.ell(50, 17, 12, 11, fill=H), s.ell(50, 48, 31, 34, fill=H)),
           front=lambda s: (cap(s, H, 31, 12), [s.arc(50 + g * 19, 55, 3, 5, 60 if g > 0 else 20, 160 if g > 0 else 120, (206, 160, 136), 1) for g in (-1, 1)]),
           extra=lambda s: glasses(s, (150, 80, 110)))


def grandpa(s):
    H = (226, 226, 232); p = s.p
    person(s, (224, 176, 140), H, brow=H, eye=(80, 100, 120),
           back=lambda s: [s.ell(50 + g * 27, 46, 7, 11, fill=H) for g in (-1, 1)],
           front=lambda s: [s.rell(50 + g * 6.5, 65, 8, 3.8, g * (12 - 10 * p["smile"]), H) for g in (-1, 1)],
           extra=lambda s: glasses(s))


def baby(s):
    H = (150, 100, 60); p = s.p
    person(s, (252, 220, 200), H, kid=True, eye=(70, 110, 150),
           front=lambda s: (s.arc(50, 20, 5, 4.4, 60 + 30 * math.sin(TAU * p["t"]), 330, H, 1.8), [s.ell(50 + g * 17, 62, 5.4, 3.6, fill=(255, 130, 140, 110)) for g in (-1, 1)]))


def chef(s):
    H = (60, 44, 40); p = s.p
    def hat(s):
        for x, y, r in ((36, 14, 11), (50, 10, 13), (64, 14, 11)): s.ell(x, y, r, r, fill=(250, 250, 252))
        s.rrect(31, 14, 69, 30, 2, fill=(250, 250, 252)); s.rrect(30, 25, 70, 31, 1.5, fill=(226, 228, 236))
    person(s, (232, 184, 150), H, front=lambda s: (s.rot(hat, -4 + p["droop"] * 10, 50, 30),
           [s.arc(50 + g * 7, 64.5, 7, 3.4, 20 if g > 0 else 200, 160 if g > 0 else 340, H, 2.2) for g in (-1, 1)], [s.ell(50 + g * 14.5, 63 - p["smile"] * 2, 1.6, 1.6, fill=H) for g in (-1, 1)]))


def pirate(s):
    H = (30, 28, 34); R = (210, 50, 50); p = s.p
    def band(s):
        cap(s, R, 29, 12)
        for k in range(4): s.ell(30 + k * 12, 26 + (k % 2) * 4, 1.6, 1.6, fill=W)
        s.ell(77, 33, 4, 4, fill=R)
        for k in (0, 1): s.line([(79, 35), (86 + 3 * math.sin(TAU * p["t"] + k), 44 + k * 6 + p["droop"] * 4)], R, 3.4)
    person(s, (176, 124, 88), H, front=band,
           beard=lambda s: [s.ell(40 + (k * 7) % 21, 72 + (k * 5) % 9, .7, .7, fill=(110, 76, 56)) for k in range(12)],
           extra=lambda s: (s.line([(24, 36), (76, 44)], H, 1.6), s.ell(61.5, 49, 8, 7.4, fill=H), s.ell(23, 63, 2.6, 2.6, outline=(255, 210, 90), w=1)))


def wizard(s):
    H = (240, 240, 246); V = (110, 70, 200); p = s.p
    def hat(s):
        s.poly([(26, 30), (74, 30), (56 + p["droop"] * 14, 0 + p["droop"] * 6)], V); s.ell(50, 30, 34, 6.5, fill=(86, 52, 170))
        for x, y in ((46, 20), (56, 12), (40, 26.5)):
            r = 1.2 + 1.6 * max(0, math.sin(TAU * (p["t"] + x / 9)))
            s.poly([(x, y - r * 1.6), (x + r * .4, y - r * .4), (x + r * 1.6, y), (x + r * .4, y + r * .4), (x, y + r * 1.6), (x - r * .4, y + r * .4), (x - r * 1.6, y), (x - r * .4, y - r * .4)], (255, 226, 110))
    person(s, (238, 206, 184), H, brow=H, eye=(90, 80, 160), front=hat,
           back=lambda s: s.ell(50, 50, 33, 30, fill=H),
           beard=lambda s: (s.poly([(24, 60), (76, 60), (64, 84), (50, 99), (36, 84)], H), s.ell(50, 52, 24.5, 20, fill=(238, 206, 184)), s.ell(50, 70.5, 9.5, 6, fill=(238, 206, 184))))


def astronaut(s):
    p = s.p
    if not s.only:
        s.ell(50, 52, 44, 43, fill=(240, 242, 248)); s.ell(50, 52, 44, 43, outline=(190, 196, 212), w=1.6)
        s.rrect(2, 44, 10, 64, 3, fill=(230, 90, 70)); s.rrect(90, 44, 98, 64, 3, fill=(230, 90, 70))
        s.ell(50, 53, 36, 35, fill=(26, 34, 60))
    person(s, (120, 84, 62), (30, 26, 28), front=lambda s: cap(s, (30, 26, 28), 30, 11), eye=(40, 28, 22),
           extra=lambda s: (s.arc(50, 53, 31, 30, 200, 250, (255, 255, 255, 120), 3), s.arc(50, 53, 31, 30, 258, 268, (255, 255, 255, 120), 3)))


def ninja(s):
    p = s.p; D = (46, 50, 70); R = (220, 60, 60)
    def M():
        if p.get("nomouth"): return
        m = s.m(); s.line([(40, 70 + m * 2), (50, 70 + (3 if s.only else 1) * m * 2.5 + (.8 if not s.only else 0) * p["smile"]), (60, 70 + m * 2)], (80, 86, 112), 1.6)
        if m > .1: s.line([(42, 74 + m * 5), (50, 75 + m * 7), (58, 74 + m * 5)], (80, 86, 112), 1.4)
    if s.only: return M()
    for k in (0, 1): s.line([(76, 38), (88 + 3 * math.sin(TAU * p["t"] + k), 46 + k * 7 + p["droop"] * 5)], R, 3.6)
    s.ell(50, 52, 29, 32, fill=D); s.rrect(24, 41, 76, 57, 7, fill=(230, 190, 160))
    for g in (-1, 1):
        cx = 50 + g * 12
        s.eye(cx, 49, 6, 5.4, iris=(60, 50, 44), ir=.9, pr=.55, happy=D)
        s.line([(cx - g * 6, 44.5 + p["sad"] * -2 + (2 if p["mood"] == "think" else 0)), (cx + g * 7, 42.5 + p["sad"] * 3)], D, 2.4)
    s.rrect(21, 31, 79, 39, 2, fill=R); s.ell(50, 35, 2.6, 2.6, fill=(255, 220, 110)); M()


# ---------------------------------------------------------------- more machines

def MC(p, base=(80, 210, 255)):
    """The color a light takes in each phase."""
    return {"think": (190, 130, 255), "failed": (255, 90, 80), "done": (255, 210, 90), "reply": (90, 255, 170)}.get(p["mood"], base)


def lit(s, draw, r=1.8, k=2):
    """Draws light: the shapes of draw(layer), with a glow round them."""
    lay = Cv(s.p); draw(lay); lay.glow(r, k); s.im.alpha_composite(lay.im); s.d = ImageDraw.Draw(s.im)


def terminal(s):
    p = s.p; m = s.m(); G = MC(p, (90, 255, 150))
    def M():
        if p.get("nomouth"): return
        n = round(1 + m * 8) if s.only else {"done": 7, "failed": 1}.get(p["mood"], 3)
        s.rrect(50 - n * 3, 62, 50 + n * 3, 66 + (m * 6 if s.only else 0), .6, fill=G)
    if s.only: return M()
    s.rrect(8, 12, 92, 88, 7, fill=(22, 26, 34)); s.rrect(8, 12, 92, 88, 7, outline=(70, 78, 96), w=1.4)
    s.rrect(8, 12, 92, 24, 7, fill=(54, 60, 76)); s.d.rectangle([X(8), X(19), X(92), X(24)], fill=(54, 60, 76))
    for k, c in enumerate(((255, 96, 90), (255, 190, 60), (60, 200, 90))): s.ell(15 + k * 6, 18, 1.8, 1.8, fill=c)
    for g in (-1, 1):
        cx = 50 + g * 14 + p["look"][0] * 3
        if p["mood"] == "think":
            a = TAU * p["t"] + g; s.line([(cx - 5 * math.cos(a), 44 - 5 * math.sin(a)), (cx + 5 * math.cos(a), 44 + 5 * math.sin(a))], G, 2.2)
        elif p["happy"]: s.line([(cx - 5, 47), (cx, 40), (cx + 5, 47)], G, 2.2)
        elif p["sad"]: s.line([(cx - 4, 40), (cx + 4, 48)], G, 2.2); s.line([(cx + 4, 40), (cx - 4, 48)], G, 2.2)
        elif p["open"] < .5: s.rrect(cx - 5, 46, cx + 5, 48.4, .5, fill=G)
        else: s.rrect(cx - 4, 38, cx + 4, 50, .8, fill=G)
    s.line([(14, 76), (18, 79), (14, 82)], G, 1.6)
    if p["i"] % 2 == 0: s.rrect(22, 76, 27, 82, .4, fill=G)
    M()


def matrix(s):
    p = s.p; m = s.m(); A = MC(p, (255, 176, 40)); n = 13
    def dots(on, col=A):
        lay = Cv(p)
        for (x, y) in on: lay.ell(50 + (x - 6) * 6, 50 + (y - 6) * 6, 2.3, 2.3, fill=col)
        lay.glow(1.2, 1.6); s.im.alpha_composite(lay.im); s.d = ImageDraw.Draw(s.im)
    def M():
        if p.get("nomouth"): return
        on = set()
        if s.only:
            for k, sv in enumerate((.4, .7, 1, 1, 1, .7, .4)):
                h = round(m * 2 * sv)
                for y in range(9 - h, 9 + h + 1): on.add((3 + k, y))
        else:
            sm = p["smile"]; on = {(3 + k, 9 + round(sm * [-.6, .4, 1, 1, 1, .4, -.6][k])) for k in range(7)}
        dots(on)
    if s.only: return M()
    s.ell(50, 50, 46, 46, fill=(20, 18, 16)); s.ell(50, 50, 46, 46, outline=(70, 60, 50), w=1.4)
    for y in range(n):
        for x in range(n):
            if math.hypot(x - 6, y - 6) < 6.7: s.ell(50 + (x - 6) * 6, 50 + (y - 6) * 6, 1.7, 1.7, fill=(48, 40, 32))
    on = set(); dx = round(p["look"][0] * 1.2); dy = round(p["look"][1] * 1.2)
    for x0 in (3, 8):
        if p["happy"]: on |= {(x0, 5), (x0 + 1, 4), (x0 + 2, 5)}
        elif p["sad"]: on |= {(x0 + (0 if x0 == 3 else 2), 4), (x0 + 1, 5), (x0 + (2 if x0 == 3 else 0), 6)} if p["sad"] > .5 else {(x0, 5), (x0 + 1, 5), (x0 + 2, 5)}
        elif p["open"] < .5: on |= {(x0, 5), (x0 + 1, 5)}
        else: on |= {(x0 + dx + a, 4 + dy + b) for a in (0, 1) for b in (0, 1, 2)}
    dots(on); M()


def computer(s):
    p = s.p; M = lambda: s.mouth(50, 50, 13, col=(230, 240, 255), inside=(230, 240, 255), tongue=None, lw=2.2)
    if s.only: return M()
    B = (226, 216, 196); Dk = (176, 166, 146)
    s.rrect(30, 80, 70, 92, 3, fill=Dk); s.rrect(10, 8, 90, 82, 7, fill=B); s.rrect(10, 8, 90, 82, 7, outline=Dk, w=1.4)
    scr = (40, 70, 160) if p["mood"] != "failed" else (30, 60, 200)
    s.rrect(17, 14, 83, 64, 5, fill=scr)
    s.rrect(54, 70, 82, 73, 1, fill=(90, 84, 74)); s.ell(20, 72, 2, 2, fill=(90, 220, 110) if p["i"] % 2 or p["mood"] != "think" else (60, 110, 70))
    for k in range(3): s.line([(28 + k * 5, 69), (28 + k * 5, 75)], Dk, 1)
    for g in (-1, 1):
        cx = 50 + g * 13 + p["look"][0] * 3; cy = 34 + p["look"][1] * 2; c = (230, 240, 255)
        if p["mood"] == "failed": s.line([(cx - 4, cy - 4), (cx + 4, cy + 4)], c, 2.2); s.line([(cx + 4, cy - 4), (cx - 4, cy + 4)], c, 2.2)
        elif p["happy"]: s.arc(cx, cy + 3, 5, 5, 205, 335, c, 2.4)
        elif p["open"] < .5: s.rrect(cx - 4, cy, cx + 4, cy + 2, .4, fill=c)
        else: s.rrect(cx - 3, cy - 6 + p["lid"] * 6, cx + 3, cy + 6, .6, fill=c)
    if p["mood"] == "think":
        for k in range(3): s.rrect(42 + k * 6, 56, 46 + k * 6, 60, .4, fill=(230, 240, 255) if (p["i"] // 2) % 3 == k else (90, 120, 200))
    M()


def chip(s):
    p = s.p; C = MC(p, (80, 220, 255)); M = lambda: lit(s, lambda l: l.mouth(50, 62, 14, col=C, inside=(10, 30, 40), tongue=None, lw=2), 1.4, 2)
    if s.only: return M()
    for k in range(7):
        on = p["mood"] == "think" and (p["i"] % 7 == k) or p["mood"] == "done"
        c = C if on else (214, 176, 90)
        x = 26 + k * 8
        s.rrect(x - 1.6, 8, x + 1.6, 22, 1, fill=c); s.rrect(x - 1.6, 78, x + 1.6, 92, 1, fill=c)
        s.rrect(8, x - 1.6, 22, x + 1.6, 1, fill=c); s.rrect(78, x - 1.6, 92, x + 1.6, 1, fill=c)
    s.rrect(18, 18, 82, 82, 6, fill=(34, 38, 50)); s.rrect(18, 18, 82, 82, 6, outline=(80, 88, 108), w=1.4); s.ell(25, 25, 2, 2, fill=(80, 88, 108))
    def eyes(l):
        for g in (-1, 1):
            cx = 50 + g * 13 + p["look"][0] * 3; cy = 44 + p["look"][1] * 3
            if p["happy"]: l.arc(cx, cy + 3, 6, 5, 205, 335, C, 2)
            elif p["open"] < .5: l.line([(cx - 5, cy), (cx + 5, cy)], C, 2)
            else:
                l.rrect(cx - 5.5, cy - 5.5, cx + 5.5, cy + 5.5, 2, outline=C, w=1.8); l.rrect(cx - 2, cy - 2, cx + 2, cy + 2, .6, fill=C)
                if p["sad"]: l.line([(cx - g * 7, cy - 6), (cx + g * 6, cy - 10)], C, 1.8)
    lit(s, eyes, 1.4, 2); M()


def lens(s):
    """A camera's eye: the blades open to listen, turn to think, and light swells with the voice."""
    p = s.p; C = MC(p, (80, 200, 255))
    if s.only:
        m = p["mouth"]
        if m > .08: lit(s, lambda l: (l.arc(50, 50, 12 + m * 8, 12 + m * 8, 0, 360, (90, 255, 170), 1.6 + m * 2), l.ell(50, 50, 3 + m * 6, 3 + m * 6, fill=(90, 255, 170, 200))), 2, 2)
        return
    s.ell(50, 50, 45, 45, fill=(40, 44, 56)); s.ell(50, 50, 45, 45, outline=(110, 118, 140), w=2); s.ell(50, 50, 37, 37, fill=(14, 16, 24))
    for k in range(24): a = TAU * k / 24; s.line([(50 + 39 * math.cos(a), 50 + 39 * math.sin(a)), (50 + 43 * math.cos(a), 50 + 43 * math.sin(a))], (110, 118, 140), .8)
    op = {"listen": .62, "think": .3, "reply": .45, "done": .7, "failed": .12}[p["mood"]] * (.3 if p["open"] < .5 else 1)
    rot = TAU * p["t"] * (1 if p["mood"] == "think" else .15); n = 7; R = 35; r = R * op
    for k in range(n):
        a = rot + TAU * k / n
        s.poly([(50 + R * math.cos(a), 50 + R * math.sin(a)), (50 + R * math.cos(a + TAU / n * 1.25), 50 + R * math.sin(a + TAU / n * 1.25)), (50 + r * math.cos(a + TAU / n * 1.9), 50 + r * math.sin(a + TAU / n * 1.9)), (50 + r * math.cos(a + TAU / n * .9), 50 + r * math.sin(a + TAU / n * .9))], (58, 64, 82) if k % 2 else (70, 78, 98))
    s.ell(50, 50, r * .8, r * .8, fill=tuple(int(v * .35) for v in C)); s.ell(50 + p["look"][0] * 5, 50 + p["look"][1] * 5, r * .34, r * .34, fill=C)
    s.ell(42 + p["look"][0] * 3, 42, 3.4, 3.4, fill=(255, 255, 255, 200)); s.arc(50, 50, 37, 37, 205, 250, (255, 255, 255, 70), 2.4)
    s.ell(80, 20, 3, 3, fill=(255, 70, 60) if p["i"] % 2 == 0 else (110, 40, 40))


def radar(s):
    p = s.p; G = MC(p, (90, 255, 150))
    if s.only:
        m = p["mouth"]
        if m > .08: lit(s, lambda l: [l.arc(50, 50, 6 + k * 9 * m + m * 6, 6 + k * 9 * m + m * 6, 0, 360, G + (int(255 * (1 - k / 4)),), 1.6) for k in range(3)], 1.4, 2)
        return
    s.ell(50, 50, 46, 46, fill=(8, 26, 20)); s.ell(50, 50, 46, 46, outline=(60, 90, 80), w=1.6)
    for r in (15, 30, 44): s.ell(50, 50, r, r, outline=(30, 80, 56), w=.5)
    s.line([(50, 6), (50, 94)], (30, 80, 56), .5); s.line([(6, 50), (94, 50)], (30, 80, 56), .5)
    a0 = 360 * p["t"] * (2 if p["mood"] == "think" else 1) - 90
    if p["mood"] != "failed":
        lay = Cv(p)
        for k in range(30): lay.d.pieslice([X(6), X(6), X(94), X(94)], a0 - k * 3 - 3, a0 - k * 3, fill=G + (int(120 * (1 - k / 30)),))
        s.im.alpha_composite(lay.im); s.d = ImageDraw.Draw(s.im)
        s.line([(50, 50), (50 + 44 * math.cos(math.radians(a0)), 50 + 44 * math.sin(math.radians(a0)))], G, 1.2)
    def blips(l):
        for g in (-1, 1):
            cx = 50 + g * 15 + p["look"][0] * 4; cy = 40 + p["look"][1] * 4
            if p["happy"]: l.arc(cx, cy + 3, 6, 5, 205, 335, G, 2)
            elif p["open"] < .5: l.line([(cx - 4, cy), (cx + 4, cy)], G, 2)
            else: l.ell(cx, cy, 4.4, 4.4, fill=G)
        if p["mood"] in ("done", "failed", "listen"):
            sm = p["smile"]
            for k in range(5): l.ell(36 + k * 7, 66 + sm * 7 * (1 - (k / 2 - 1) ** 2) - sm * 2, 1.7, 1.7, fill=G)
    lit(s, blips, 1.6, 2)


def speaker(s):
    p = s.p; m = s.m(); C = MC(p, (80, 210, 255))
    def M():
        if p.get("nomouth"): return
        k = m if s.only else 0
        s.ell(50, 66, 19, 19, fill=(30, 32, 40)); s.ell(50, 66, 19, 19, outline=(96, 100, 116), w=2)
        s.ell(50, 66, 13 + k * 3, 13 + k * 3, fill=(52, 56, 68)); s.ell(50, 66, 5 + k * 5, 5 + k * 5, fill=(22, 24, 30) if k < .1 else C)
        if s.only and k > .1:
            for g in (-1, 1):
                for j in range(1 + (k > .5) + (k > .8)): s.arc(50 + g * 22, 66, 4 + j * 5, 8 + j * 5, -40 if g > 0 else 140, 40 if g > 0 else 220, C, 1.4)
        elif not s.only and p["mood"] in ("done", "failed"):
            sm = p["smile"]; s.arc(50, 66 - sm * 3, 8, 6, 20 if sm > 0 else 200, 160 if sm > 0 else 340, C, 2)
    if s.only: return M()
    s.rrect(16, 4, 84, 96, 8, fill=(74, 52, 40)); s.rrect(16, 4, 84, 96, 8, outline=(46, 32, 26), w=1.6); s.rrect(20, 8, 80, 92, 5, fill=(40, 42, 52))
    for g in (-1, 1):
        cx = 50 + g * 14
        s.ell(cx, 28, 11, 11, fill=(30, 32, 40)); s.ell(cx, 28, 11, 11, outline=(96, 100, 116), w=1.6)
        s.eye(cx, 28, 8, 8, white=(60, 64, 78), iris=C, ir=.8, pr=.45, happy=C)
    s.ell(50, 44, 2, 2, fill=C if p["i"] % 2 or p["mood"] != "think" else (40, 60, 70)); M()


# ---------------------------------------------------------------- lights with no face

def bars(s):
    p = s.p; C = MC(p); n = 9; env = [.35, .6, .8, .95, 1, .95, .8, .6, .35]
    def draw(hs, col):
        lit(s, lambda l: [l.rrect(14 + k * 8.4, 50 - h, 19 + k * 8.4, 50 + h, 2.5, fill=col) for k, h in enumerate(hs)], 1.6, 1.4)
    if s.only:
        m = p["mouth"]
        if m > .05: draw([2.5 + 32 * m * e * (.75 + .25 * math.sin(k * 2.4 + m * 9)) for k, e in enumerate(env)], C)
        return
    t = p["t"]
    if p["mood"] == "listen": hs = [6 + 9 * e * (1 + math.sin(TAU * (t * 2 - k / 6))) / 2 + 3 for k, e in enumerate(env)]
    elif p["mood"] == "think": hs = [4 + 20 * max(0, 1 - abs(((t * n) - k + n / 2) % n - n / 2) / 2) for k in range(n)]
    elif p["mood"] == "reply": hs = [2.5] * n; C = tuple(int(v * .5) for v in C)
    elif p["mood"] == "done": hs = [8 + 20 * e * min(1, (p["i"] + 1) / 3) for e in env]
    else: hs = [max(2.5, 14 * e * (1 - p["sad"])) for e in env]
    draw(hs, C)


def wave(s):
    p = s.p; C = MC(p); n = 60
    def ribbon(l, amp, ph, col, w, f=1.5):
        l.line([(8 + 84 * i / n, 50 + amp * math.sin(TAU * f * i / n + ph) * math.sin(math.pi * i / n)) for i in range(n + 1)], col, w)
    if s.only:
        m = p["mouth"]
        if m > .05: lit(s, lambda l: (ribbon(l, 30 * m, m * 5, C, 2.6, 2), ribbon(l, 20 * m, 2 + m * 7, C + (150,), 1.8, 3)), 2, 1.6)
        return
    t = TAU * p["t"]; amp = {"listen": 9, "think": 14, "reply": 1.5, "done": 0, "failed": 0}[p["mood"]]
    def draw(l):
        if p["mood"] == "done": l.line([(22 + 56 * i / n, 44 + 18 * (1 - (2 * i / n - 1) ** 2) * min(1, (p["i"] + 1) / 3)) for i in range(n + 1)], C, 2.6)
        elif p["mood"] == "failed": l.line([(10 + 80 * i / n, 50 + 6 * (1 - p["sad"]) * math.sin(TAU * 2 * i / n)) for i in range(n + 1)], C, 2.2)
        else:
            f = 3 if p["mood"] == "think" else 1.5
            ribbon(l, amp * .6, t * 2 + 2, (255, 120, 220, 170), 1.8, f); ribbon(l, amp * .8, -t + 1, (120, 140, 255, 190), 1.8, f); ribbon(l, amp, t, C if p["mood"] != "reply" else tuple(int(v * .6) for v in C), 2.6, f)
    lit(s, draw, 2, 1.6)


def ledring(s):
    p = s.p; C = MC(p); n = 24
    def leds(val, col):
        def d(l):
            for k in range(n):
                v = val(k)
                if v > .03: a = TAU * k / n - TAU / 4; l.ell(50 + 36 * math.cos(a), 50 + 36 * math.sin(a), 3.3, 3.3, fill=col + (int(255 * min(1, v)),))
        lit(s, d, 1.6, 1.6)
    if s.only:
        m = p["mouth"]
        if m > .05: leds(lambda k: 1 if min(abs(k - n / 2), n - abs(k - n / 2)) <= m * n / 2 else 0, C)
        return
    for k in range(n): a = TAU * k / n; s.ell(50 + 36 * math.cos(a), 50 + 36 * math.sin(a), 3.3, 3.3, fill=(44, 48, 62))
    t = p["t"]
    if p["mood"] == "listen": leds(lambda k: .45 + .55 * max(0, math.cos(TAU * (k / n - .5 * math.sin(TAU * t) * .1)) ** 9), C)
    elif p["mood"] == "think": leds(lambda k: max(0, 1 - ((t * n - k) % n) / 8), C)
    elif p["mood"] == "reply": leds(lambda k: .22, C)
    elif p["mood"] == "done": leds(lambda k: 1 if p["i"] != 1 else .4, C)
    else: leds(lambda k: (1 - p["sad"] * .75) * (1 if k % 2 == 0 else .3), C)


def scanner(s):
    p = s.p; C = MC(p)
    def beam(l, cx, w, col):
        for k in reversed(range(8)): l.rrect(cx - w - k * 2.4, 44, cx + w + k * 2.4, 56, 3, fill=col + (int(255 * (1 - k / 8) ** 2 * .45),))
        l.rrect(cx - w, 44, cx + w, 56, 3, fill=col)
    if s.only:
        m = p["mouth"]
        if m > .05: lit(s, lambda l: beam(l, 50, 3 + 30 * m, C), 2, 1.3)
        return
    s.rrect(6, 38, 94, 62, 9, fill=(24, 26, 34)); s.rrect(6, 38, 94, 62, 9, outline=(84, 90, 108), w=1.4)
    for k in range(11): s.rrect(11.5 + k * 7.2, 44, 16.5 + k * 7.2, 56, 1.5, fill=(40, 44, 56))
    t = p["t"]
    if p["mood"] == "listen": lit(s, lambda l: beam(l, 50, 6 + 5 * math.sin(TAU * t), C), 2, 1.3)
    elif p["mood"] == "think": lit(s, lambda l: beam(l, 50 + 34 * math.sin(TAU * t), 4, C), 2, 1.3)
    elif p["mood"] == "done": lit(s, lambda l: beam(l, 50, min(38, 12 + p["i"] * 9), C), 2, 1.3)
    elif p["mood"] == "failed": lit(s, lambda l: beam(l, 50, max(1.5, 20 * (1 - p["sad"])), C), 2, 1.3)


def dots(s):
    p = s.p; C = MC(p); t = p["t"]
    def draw(pos, col=C): lit(s, lambda l: [l.ell(x, y, r, r, fill=col) for x, y, r in pos], 2, 1.2)
    if s.only:
        m = p["mouth"]
        if m > .05: draw([(26 + k * 24, 50, 5 + 9 * m * (1 if k == 1 else .7)) for k in range(3)])
        return
    if p["mood"] == "listen": draw([(26 + k * 24, 50, 7 + 1.6 * math.sin(TAU * t)) for k in range(3)])
    elif p["mood"] == "think": draw([(26 + k * 24, 50 - 13 * max(0, math.sin(TAU * (t - k / 6))) ** 2, 7) for k in range(3)])
    elif p["mood"] == "reply": draw([(26 + k * 24, 50, 5) for k in range(3)], tuple(int(v * .5) for v in C))
    elif p["mood"] == "done": draw([(26, 46, 6), (38, 55, 6), (50, 58, 6), (62, 55, 6), (74, 46, 6)][: 1 + p["i"]] if p["i"] < 4 else [(26, 46, 6), (38, 55, 6), (50, 58, 6), (62, 55, 6), (74, 46, 6)])
    else: draw([(26 + k * 24, 50 + 26 * p["sad"] * (1 - k * .2), 7 - 2 * p["sad"]) for k in range(3)])


def aurora(s):
    p = s.p; C = MC(p, (90, 255, 190)); t = p["t"]
    def curtain(l, k, h, col, a):
        x = 16 + k * 11.5 + 4 * math.sin(TAU * (t + k / 7)); top = 50 - h + 5 * math.sin(TAU * (t * 2 + k / 3))
        for j in range(10): l.rrect(x - 4.6, top + (50 + h - top) * j / 10, x + 4.6, top + (50 + h - top) * (j + 1) / 10 + .4, 0, fill=col + (int(a * (1 - j / 10) ** 1.4),))
    def draw(l, h, a, cols):
        for k in range(7): curtain(l, k, h * (.6 + .4 * math.sin(k * 1.9 + 1) ** 2), cols[k % len(cols)], a)
    def blur(l):
        l.im = l.im.filter(ImageFilter.GaussianBlur(X(2.8)))
    if s.only:
        m = p["mouth"]
        if m > .05:
            lay = Cv(p); draw(lay, 12 + 32 * m, 235, [C, (255, 255, 255)]); blur(lay); s.im.alpha_composite(lay.im)
        return
    h, a = {"listen": (24, 200), "think": (30, 200), "reply": (8, 110), "done": (36, 235), "failed": (30 * (1 - p["sad"] * .7), 170)}[p["mood"]]
    lay = Cv(p); draw(lay, h, a, [C, (120, 140, 255), (255, 120, 220)] if p["mood"] in ("listen", "think") else [C]); blur(lay); s.im.alpha_composite(lay.im)


def pulse(s):
    p = s.p; C = MC(p, (255, 90, 120)); n = 80
    def beat(l, amp, shift, col, w=2.4):
        def y(u):
            u = (u - shift) % 1
            for c0, a, wd in ((.30, -.25, .03), (.36, 1, .022), (.41, -.45, .025), (.56, .22, .05)):
                if abs(u - c0) < wd * 2.2: return -amp * a * math.exp(-((u - c0) / wd) ** 2)
            return 0
        l.line([(6 + 88 * i / n, 52 + y(i / n)) for i in range(n + 1)], col, w)
    if s.only:
        m = p["mouth"]
        if m > .05: lit(s, lambda l: beat(l, 6 + 34 * m, .14, C), 1.8, 1.8)
        return
    t = p["t"]
    if p["mood"] == "done":
        hs = [(50 + 16 * math.sin(a) ** 3 * 1.6, 50 - (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * 1.6) for a in [TAU * i / 50 for i in range(51)]]
        k = [1, 1.14, 1, 1.08, 1][p["i"]]; lit(s, lambda l: l.line([(50 + (x - 50) * k, 48 + (y - 48) * k) for x, y in hs], C, 2.6), 1.8, 1.8)
    elif p["mood"] == "failed": lit(s, lambda l: beat(l, 20 * (1 - p["sad"]), .14, C), 1.8, 1.8)
    elif p["mood"] == "reply": lit(s, lambda l: l.line([(6, 52), (94, 52)], tuple(int(v * .55) for v in C), 2), 1.8, 1.4)
    else: lit(s, lambda l: (beat(l, 24, t * (2 if p["mood"] == "think" else 1), C), beat(l, 24, t * (2 if p["mood"] == "think" else 1) + .5, C) if p["mood"] == "think" else None), 1.8, 1.8)


def spiral(s):
    p = s.p; C = MC(p, (150, 170, 255)); t = p["t"]
    if s.only:
        m = p["mouth"]
        if m > .05: lit(s, lambda l: (l.ell(50, 50, 4 + 12 * m, 4 + 12 * m, fill=(255, 255, 255, 230)), l.arc(50, 50, 8 + 16 * m, 8 + 16 * m, 0, 360, C, 1.6)), 2.4, 1.6)
        return
    sp = {"listen": 1, "think": 3, "reply": .5, "done": 1, "failed": 0}[p["mood"]]; sz = {"done": 1.25, "failed": 1 - .5 * p["sad"]}.get(p["mood"], 1)
    def draw(l):
        for arm in range(3):
            for k in range(22):
                a = TAU * arm / 3 + k * .3 + TAU * t * sp / 3 * (3 if p["mood"] != "think" else 1); r = (5 + k * 1.9) * sz
                l.ell(50 + r * math.cos(a), 50 + r * math.sin(a) * .8, 2.6 - k * .08, 2.6 - k * .08, fill=(C if arm else (255, 255, 255)) + (int(255 * (1 - k / 26)),))
        l.ell(50, 50, 4, 4, fill=(255, 255, 255, 230))
    lit(s, draw, 1.6, 1.4)


def fireflies(s):
    p = s.p; C = MC(p, (255, 230, 110)); t = p["t"]; n = 14
    if s.only:
        m = p["mouth"]
        if m > .05: lit(s, lambda l: [l.ell(50 + (10 + 30 * m) * math.cos(TAU * k / 10 + m * 2), 50 + (10 + 30 * m) * math.sin(TAU * k / 10 + m * 2), 1.6 + m * 1.6, 1.6 + m * 1.6, fill=(90, 255, 170)) for k in range(10)], 2, 1.8)
        return
    random.seed(11); home = [(random.uniform(16, 84), random.uniform(18, 82), random.uniform(0, 1)) for _ in range(n)]
    def pos(k):
        x, y, ph = home[k]
        if p["mood"] == "listen": return x + 5 * math.sin(TAU * (t + ph)), y + 4 * math.cos(TAU * (t * 2 + ph)), 2.2 + 1.2 * math.sin(TAU * (t + ph)) ** 2
        if p["mood"] == "think": a = TAU * (t + k / n); return 50 + 30 * math.cos(a), 50 + 30 * math.sin(a), 1.4 + 2.2 * (k / n)
        if p["mood"] == "reply": a = TAU * k / n; return 50 + 8 * math.cos(a), 50 + 8 * math.sin(a), 1.8
        if p["mood"] == "done":
            u = k / (n - 1); f = min(1, (p["i"] + 1) / 3)
            if k < 2: return x + (36 + k * 28 - x) * f, y + (36 - y) * f, 3.4
            u = (k - 2) / (n - 3); return x + (26 + 48 * u - x) * f, y + (56 + 16 * (1 - (2 * u - 1) ** 2) - y) * f, 2.6
        return x, y + (88 - y) * p["sad"], 2.4 - 1.2 * p["sad"]
    lit(s, lambda l: [l.ell(*pos(k)[:2], pos(k)[2], pos(k)[2], fill=C) for k in range(n)], 2, 1.8)


FACES = dict(dog=dog, owl=owl, fox=fox, panda=panda, frog=frog, bunny=bunny, penguin=penguin, octopus=octopus,
             ghost=ghost, alien=alien, skull=skull, pumpkin=pumpkin, monster=monster, blob=blob, snowman=snowman,
             sun=sun, moon=moon, cloud=cloud, flame=flame, planet=planet,
             visor=visor, tinbot=tinbot, scope=scope, tv=tv, neon=neon, sketch=sketch, cyclops=cyclops,
             woman=woman, man=man, girl=girl, boy=boy, grandma=grandma, grandpa=grandpa, baby=baby, chef=chef,
             pirate=pirate, wizard=wizard, astronaut=astronaut, ninja=ninja,
             terminal=terminal, matrix=matrix, computer=computer, chip=chip, lens=lens, radar=radar, speaker=speaker,
             bars=bars, wave=wave, ledring=ledring, scanner=scanner, dots=dots, aurora=aurora, pulse=pulse,
             spiral=spiral, fireflies=fireflies)
STILL = {"visor", "tinbot", "scope", "tv", "neon", "cyclops", "sun", "planet", "moon", "cloud", "astronaut",
         "terminal", "matrix", "computer", "chip", "lens", "radar", "speaker",
         "bars", "wave", "ledring", "scanner", "dots", "aurora", "pulse", "spiral", "fireflies"}  # these do not nod


def render(name, p):
    s = Cv(p); FACES[name](s); im = s.im
    if not s.only and name not in STILL:
        if p["tilt"]: im = im.rotate(p["tilt"], resample=Image.BICUBIC, center=(S / 2, X(56)))
    if not s.only and p["bob"]:
        up = Image.new("RGBA", (S, S), (0, 0, 0, 0)); up.paste(im, (0, int(X(p["bob"])))); im = up
    im = im.resize((O, O), Image.LANCZOS)
    return im.quantize(255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


if __name__ == "__main__":
    out = sys.argv[1]
    for name in sys.argv[2:] or FACES:
        os.makedirs(f"{out}/{name}", exist_ok=True)
        for ph, i, p in moves():
            render(name, p).save(f"{out}/{name}/{ph}_{i}.png", optimize=True)
