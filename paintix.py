#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Paintix 1.0 – nowoczesny program do rysowania
=============================================

Wymagania:  Python 3.8+  oraz  Pillow   ->   pip install pillow
(Linux: dodatkowo   sudo apt install python3-tk)

Uruchomienie:   python paintix.py            (opcjonalnie: python paintix.py obrazek.png)

Zapis plików:   .png   .jpg   .jpeg   .ico
"""

import math
import os
import random
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import colorchooser, filedialog, messagebox, ttk

try:
    from PIL import (Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter,
                     ImageFont, ImageOps, ImageTk)
    try:
        from PIL import ImageGrab
    except Exception:  # pragma: no cover
        ImageGrab = None
except ImportError:  # pragma: no cover
    print("Paintix wymaga biblioteki Pillow.\nZainstaluj ją poleceniem:  pip install pillow")
    sys.exit(1)

APP = "Paintix"
VERSION = "1.0"

RES = getattr(Image, "Resampling", Image)
TRN = getattr(Image, "Transpose", Image)
LANCZOS, BILINEAR, NEAREST, BOX = RES.LANCZOS, RES.BILINEAR, RES.NEAREST, RES.BOX

# ───────────────────────────── motyw ─────────────────────────────
BG = "#16181d"
HEADER = "#1d2027"
PANEL = "#21242c"
PANEL2 = "#2a2e38"
BORDER = "#363b4a"
HOVER = "#353a49"
ACCENT = "#7c6cff"
ACCENT_D = "#5e4fe6"
TEXT = "#e6e8f0"
MUTED = "#8d93a6"
CANVAS_BG = "#101216"

SCALE = 1.0
FF = "Segoe UI"
RIGHT_BTN, MIDDLE_BTN = (2, 3) if sys.platform == "darwin" else (3, 2)


def sc(n):
    return int(round(n * SCALE))


def rgb_to_hex(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c[:3])


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        raise ValueError
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def make_lut(opacity):
    return [int(i * opacity + 0.5) for i in range(256)]


# ───────────────────────────── ikony (rysowane w PIL) ─────────────────────────────
IC_FG = (214, 218, 232, 255)
IC_AC = (143, 156, 255, 255)
IC_FG_ACTIVE = (255, 255, 255, 255)
IC_AC_ACTIVE = (255, 226, 140, 255)

ICONS = {}


def icon(name):
    def deco(f):
        ICONS[name] = f
        return f
    return deco


def _poly_pts(n, cx, cy, r, rot=-90):
    return [(cx + r * math.cos(math.radians(rot + i * 360 / n)),
             cy + r * math.sin(math.radians(rot + i * 360 / n))) for i in range(n)]


def _star_pts(cx, cy, r1, r2, n=5):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.radians(-90 + i * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _heart_pts(cx, cy, s, n=72):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s, cy + y * s))
    return pts


def _outline(d, pts, C, w):
    d.line(list(pts) + [pts[0], pts[1]], fill=C, width=w, joint="curve")


def _dashed_rect(d, box, C, w=7, dash=14, gap=10):
    x0, y0, x1, y1 = box

    def seg(a, b):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        p = 0
        while p < length:
            q = min(length, p + dash)
            d.line([(a[0] + ux * p, a[1] + uy * p), (a[0] + ux * q, a[1] + uy * q)], fill=C, width=w)
            p += dash + gap
    seg((x0, y0), (x1, y0)); seg((x1, y0), (x1, y1)); seg((x1, y1), (x0, y1)); seg((x0, y1), (x0, y0))


@icon("pencil")
def _(d, C, A, im):
    d.line([(34, 94), (92, 36)], fill=C, width=26)
    d.polygon([(25, 85), (43, 103), (12, 116)], fill=A)
    d.line([(96, 32), (108, 20)], fill=A, width=26)


@icon("brush")
def _(d, C, A, im):
    d.line([(108, 18), (64, 62)], fill=C, width=16)
    d.ellipse((22, 56, 76, 110), fill=A)
    d.polygon([(30, 104), (16, 118), (44, 114)], fill=A)


@icon("soft")
def _(d, C, A, im):
    for i in range(14):
        r = 54 - i * 3.5
        d.ellipse((64 - r, 64 - r, 64 + r, 64 + r), fill=A[:3] + (min(255, 28 + i * 17),))


@icon("marker")
def _(d, C, A, im):
    d.line([(46, 82), (88, 40)], fill=C, width=34)
    d.polygon([(26, 106), (34, 78), (56, 98)], fill=A)
    d.line([(88, 40), (100, 28)], fill=A, width=34)


@icon("calligraphy")
def _(d, C, A, im):
    _outline(d, [(64, 10), (96, 54), (64, 118), (32, 54)], C, 9)
    d.line([(64, 56), (64, 104)], fill=A, width=8)
    d.ellipse((54, 46, 74, 66), fill=A)


@icon("spray")
def _(d, C, A, im):
    d.rounded_rectangle((26, 54, 72, 116), 9, fill=C)
    d.rectangle((38, 34, 60, 54), fill=C)
    for p in [(88, 40), (104, 28), (102, 56), (118, 44), (90, 68), (114, 70), (100, 84)]:
        d.ellipse((p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5), fill=A)


@icon("eraser")
def _(d, C, A, im):
    P1, P2, P3, P4 = (20, 78), (64, 34), (104, 74), (60, 118)
    d.polygon([P1, (42, 56), (82, 96), P4], fill=A)
    d.polygon([(42, 56), P2, P3, (82, 96)], fill=C)


@icon("bucket")
def _(d, C, A, im):
    _outline(d, [(18, 58), (60, 16), (100, 56), (58, 98)], C, 10)
    d.polygon([(20, 58), (58, 96), (98, 56), (60, 56)], fill=C)
    d.line([(60, 16), (60, 6)], fill=C, width=8)
    d.polygon([(112, 74), (122, 94), (102, 94)], fill=A)
    d.ellipse((102, 88, 122, 108), fill=A)


@icon("gradient")
def _(d, C, A, im):
    g = Image.new("RGBA", (100, 76))
    gd = ImageDraw.Draw(g)
    for x in range(100):
        t = x / 99
        gd.line([(x, 0), (x, 75)], fill=tuple(int(C[i] * (1 - t) + A[i] * t) for i in range(3)) + (255,))
    m = Image.new("L", (100, 76), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 99, 75), 14, fill=255)
    im.paste(g, (14, 26), m)


@icon("picker")
def _(d, C, A, im):
    d.line([(90, 38), (46, 82)], fill=C, width=16)
    d.ellipse((78, 10, 116, 48), fill=A)
    d.polygon([(40, 88), (54, 74), (24, 110)], fill=C)


@icon("text")
def _(d, C, A, im):
    d.rectangle((22, 20, 106, 40), fill=C)
    d.rectangle((54, 20, 74, 108), fill=C)
    d.rectangle((38, 104, 90, 116), fill=A)


@icon("select")
def _(d, C, A, im):
    _dashed_rect(d, (18, 26, 110, 102), C)
    d.ellipse((8, 16, 28, 36), fill=A)
    d.ellipse((100, 92, 120, 112), fill=A)


@icon("zoom")
def _(d, C, A, im):
    d.ellipse((16, 16, 86, 86), outline=C, width=11)
    d.line([(78, 78), (112, 112)], fill=C, width=15)
    d.line([(51, 34), (51, 68)], fill=A, width=8)
    d.line([(34, 51), (68, 51)], fill=A, width=8)


@icon("hand")
def _(d, C, A, im):
    d.line([(64, 18), (64, 110)], fill=C, width=9)
    d.line([(18, 64), (110, 64)], fill=C, width=9)
    for pts in ([(64, 4), (46, 26), (82, 26)], [(64, 124), (46, 102), (82, 102)],
                [(4, 64), (26, 46), (26, 82)], [(124, 64), (102, 46), (102, 82)]):
        d.polygon(pts, fill=A)


@icon("line")
def _(d, C, A, im):
    d.line([(24, 104), (104, 24)], fill=C, width=10)
    for p in [(24, 104), (104, 24)]:
        d.ellipse((p[0] - 13, p[1] - 13, p[0] + 13, p[1] + 13), fill=A)


@icon("arrow")
def _(d, C, A, im):
    d.line([(22, 106), (88, 40)], fill=C, width=11)
    d.polygon([(112, 16), (112, 74), (54, 16)], fill=A)


@icon("rect")
def _(d, C, A, im):
    d.rectangle((18, 30, 110, 98), outline=C, width=10)


@icon("rrect")
def _(d, C, A, im):
    d.rounded_rectangle((18, 30, 110, 98), radius=26, outline=C, width=10)


@icon("ellipse")
def _(d, C, A, im):
    d.ellipse((14, 26, 114, 102), outline=C, width=10)


@icon("triangle")
def _(d, C, A, im):
    _outline(d, [(64, 18), (112, 106), (16, 106)], C, 10)


@icon("diamond")
def _(d, C, A, im):
    _outline(d, [(64, 10), (116, 64), (64, 118), (12, 64)], C, 10)


@icon("pentagon")
def _(d, C, A, im):
    _outline(d, _poly_pts(5, 64, 68, 54), C, 10)


@icon("hexagon")
def _(d, C, A, im):
    _outline(d, _poly_pts(6, 64, 64, 54, rot=0), C, 10)


@icon("star")
def _(d, C, A, im):
    _outline(d, _star_pts(64, 68, 58, 25), C, 9)


@icon("heart")
def _(d, C, A, im):
    _outline(d, _heart_pts(64, 60, 3.3), C, 9)


@icon("new")
def _(d, C, A, im):
    _outline(d, [(28, 10), (76, 10), (102, 36), (102, 118), (28, 118)], C, 8)
    d.line([(76, 12), (76, 38), (100, 38)], fill=C, width=7)
    d.line([(65, 64), (65, 100)], fill=A, width=9)
    d.line([(47, 82), (83, 82)], fill=A, width=9)


@icon("open")
def _(d, C, A, im):
    _outline(d, [(10, 30), (46, 30), (56, 42), (110, 42), (110, 108), (10, 108)], C, 8)
    d.polygon([(10, 108), (28, 62), (124, 62), (106, 108)], fill=A)


@icon("save")
def _(d, C, A, im):
    _outline(d, [(14, 14), (96, 14), (114, 32), (114, 114), (14, 114)], C, 9)
    d.rectangle((34, 14, 84, 44), fill=C)
    d.rectangle((34, 74, 94, 114), fill=A)


@icon("undo")
def _(d, C, A, im):
    bb = (30, 36, 112, 118)
    d.arc(bb, 180, 360, fill=C, width=11)
    d.arc(bb, 0, 40, fill=C, width=11)
    d.polygon([(8, 68), (50, 68), (29, 98)], fill=A)


@icon("redo")
def _(d, C, A, im):
    bb = (16, 36, 98, 118)
    d.arc(bb, 180, 360, fill=C, width=11)
    d.arc(bb, 140, 180, fill=C, width=11)
    d.polygon([(120, 68), (78, 68), (99, 98)], fill=A)


@icon("swap")
def _(d, C, A, im):
    d.line([(20, 46), (96, 46)], fill=C, width=10)
    d.polygon([(114, 46), (90, 26), (90, 66)], fill=A)
    d.line([(108, 84), (32, 84)], fill=C, width=10)
    d.polygon([(14, 84), (38, 64), (38, 104)], fill=A)


def render_icon(name, size, fg=IC_FG, ac=IC_AC):
    big = 128
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ICONS[name](ImageDraw.Draw(im), fg, ac, im)
    return im.resize((size, size), LANCZOS)


def render_logo(size=256):
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    g = Image.new("RGBA", (256, 256))
    gd = ImageDraw.Draw(g)
    for i in range(256):
        t = i / 255
        gd.line([(i, 0), (0, i)] if False else [(0, i), (255, i)],
                fill=(int(124 * (1 - t) + 40 * t), int(108 * (1 - t) + 190 * t), int(255 * (1 - t) + 255 * t), 255))
    mask = Image.new("L", (256, 256), 0)
    ImageDraw.Draw(mask).rounded_rectangle((8, 8, 248, 248), 58, fill=255)
    im.paste(g, (0, 0), mask)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((78, 56, 110, 200), 14, fill=(255, 255, 255, 255))
    d.arc((70, 56, 190, 160), -90, 90, fill=(255, 255, 255, 255), width=32)
    d.ellipse((176, 176, 214, 214), fill=(255, 226, 140, 255))
    return im.resize((size, size), LANCZOS)


# ───────────────────────────── narzędzia ─────────────────────────────
TOOLS = [
    ("pencil", "Ołówek", "P", "Twarda linia bez wygładzania – idealna do pixel artu."),
    ("brush", "Pędzel", "B", "Gładki, okrągły pędzel."),
    ("soft", "Pędzel miękki", "U", "Miękkie krawędzie – kolor narasta przy kolejnych pociągnięciach."),
    ("marker", "Zakreślacz", "M", "Półprzezroczysty marker z płaską końcówką."),
    ("calligraphy", "Kaligrafia", "C", "Pióro kaligraficzne ze ściętą końcówką (45°)."),
    ("spray", "Spray", "A", "Przytrzymaj przycisk myszy, aby rozpylać farbę."),
    ("eraser", "Gumka", "E", "Wymazuje do koloru tła (lub do przezroczystości)."),
    ("bucket", "Wiadro z farbą", "G", "Wypełnia obszar kolorem. Ustaw tolerancję w panelu po prawej."),
    ("gradient", "Gradient", "D", "Przeciągnij, aby wypełnić płótno gradientem od koloru 1 do koloru 2."),
    ("picker", "Pipeta", "I", "Pobiera kolor spod kursora (LPM – kolor 1, PPM – kolor 2)."),
    ("text", "Tekst", "T", "Kliknij w miejsce, w którym ma pojawić się tekst."),
    ("select", "Zaznaczenie", "S", "Przeciągnij, aby zaznaczyć; przeciągnij wewnątrz, aby przenieść. Del – usuń."),
    ("zoom", "Lupa", "Z", "LPM przybliża, PPM oddala. Kółko myszy też zmienia powiększenie."),
    ("hand", "Przesuwanie widoku", "H", "Przeciągnij, aby przesunąć widok (lub przytrzymaj spację)."),
    ("line", "Linia", "L", "Shift – linia pod kątem co 45°."),
    ("arrow", "Strzałka", "W", "Shift – strzałka pod kątem co 45°."),
    ("rect", "Prostokąt", "R", "Shift – kwadrat. PPM zamienia kolory kontur/wypełnienie."),
    ("rrect", "Zaokrąglony prostokąt", "Q", "Shift – zaokrąglony kwadrat."),
    ("ellipse", "Elipsa", "O", "Shift – idealne koło."),
    ("triangle", "Trójkąt", "3", "Shift – proporcjonalny trójkąt."),
    ("diamond", "Romb", "4", "Shift – proporcjonalny romb."),
    ("pentagon", "Pięciokąt", "5", "Shift – proporcjonalny pięciokąt."),
    ("hexagon", "Sześciokąt", "6", "Shift – proporcjonalny sześciokąt."),
    ("star", "Gwiazda", "7", "Shift – proporcjonalna gwiazda."),
    ("heart", "Serce", "8", "Shift – proporcjonalne serce."),
]
TOOL_INFO = {t[0]: t for t in TOOLS}
SECTIONS = [("RYSOWANIE", [t[0] for t in TOOLS[:7]]),
            ("NARZĘDZIA", [t[0] for t in TOOLS[7:14]]),
            ("KSZTAŁTY", [t[0] for t in TOOLS[14:]])]
FREEHAND = {"pencil", "brush", "soft", "marker", "calligraphy", "spray", "eraser"}
SHAPES = {t[0] for t in TOOLS[14:]}
POLY_SHAPES = {"triangle", "diamond", "pentagon", "hexagon", "star", "heart"}

PROPS = {}
for _t in FREEHAND:
    PROPS[_t] = ["size", "opacity", "sym"]
PROPS["eraser"] = ["size", "sym"]
PROPS["bucket"] = ["opacity", "tol"]
PROPS["gradient"] = ["opacity", "grad"]
PROPS["text"] = ["opacity"]
PROPS["picker"] = []
PROPS["select"] = []
PROPS["zoom"] = []
PROPS["hand"] = []
PROPS["line"] = ["size", "opacity"]
PROPS["arrow"] = ["size", "opacity"]
for _t in SHAPES - {"line", "arrow"}:
    PROPS[_t] = ["size", "opacity", "fill"]

PALETTE = [
    "#000000", "#2b2b2b", "#555555", "#808080", "#aaaaaa", "#d4d4d4", "#f2f2f2", "#ffffff",
    "#7a0019", "#d7263d", "#ff6b6b", "#ff8c42", "#ffb627", "#ffe14d", "#c6e03a", "#6bd45a",
    "#0b6e4f", "#1dd1a1", "#2ec4b6", "#48cae4", "#4895ef", "#2f6df6", "#3f37c9", "#5f27cd",
    "#8e44ad", "#c04cd0", "#ff4fa3", "#ff9ff3", "#8b5e3c", "#c68b59", "#f1c9a5", "#fde8d0",
]

FONT_SETS = {
    "Bezszeryfowa": [("arial", "arialbd", "ariali", "arialbi"),
                     ("DejaVuSans", "DejaVuSans-Bold", "DejaVuSans-Oblique", "DejaVuSans-BoldOblique"),
                     ("LiberationSans-Regular", "LiberationSans-Bold", "LiberationSans-Italic", "LiberationSans-BoldItalic"),
                     ("Arial", "Arial Bold", "Arial Italic", "Arial Bold Italic")],
    "Szeryfowa": [("times", "timesbd", "timesi", "timesbi"),
                  ("DejaVuSerif", "DejaVuSerif-Bold", "DejaVuSerif-Italic", "DejaVuSerif-BoldItalic"),
                  ("LiberationSerif-Regular", "LiberationSerif-Bold", "LiberationSerif-Italic", "LiberationSerif-BoldItalic"),
                  ("Times New Roman", "Times New Roman Bold", "Times New Roman Italic", "Times New Roman Bold Italic")],
    "Stałej szerokości": [("cour", "courbd", "couri", "courbi"),
                          ("DejaVuSansMono", "DejaVuSansMono-Bold", "DejaVuSansMono-Oblique", "DejaVuSansMono-BoldOblique"),
                          ("LiberationMono-Regular", "LiberationMono-Bold", "LiberationMono-Italic", "LiberationMono-BoldItalic")],
    "Odręczna": [("comic", "comicbd", "comici", "comicz"),
                 ("segoepr", "segoeprb", "segoepr", "segoeprb"),
                 ("DejaVuSans", "DejaVuSans-Bold", "DejaVuSans-Oblique", "DejaVuSans-BoldOblique")],
}


def get_font(family, size, bold, italic):
    idx = (1 if bold else 0) + (2 if italic else 0)
    if bold and not italic:
        idx = 1
    elif italic and not bold:
        idx = 2
    elif bold and italic:
        idx = 3
    else:
        idx = 0
    for fs in FONT_SETS.get(family, FONT_SETS["Bezszeryfowa"]):
        for ext in (".ttf", ".otf", ".ttc"):
            try:
                return ImageFont.truetype(fs[idx] + ext, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


# ───────────────────────────── geometria kształtów ─────────────────────────────
def _norm_to_box(pts, box):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    bx0, by0, bx1, by1 = box
    sx = (bx1 - bx0) / (maxx - minx) if maxx > minx else 0
    sy = (by1 - by0) / (maxy - miny) if maxy > miny else 0
    return [(bx0 + (x - minx) * sx if sx else (bx0 + bx1) / 2,
             by0 + (y - miny) * sy if sy else (by0 + by1) / 2) for x, y in pts]


UNIT_POLYS = {
    "triangle": [(0, -1), (1, 1), (-1, 1)],
    "diamond": [(0, -1), (1, 0), (0, 1), (-1, 0)],
    "pentagon": _poly_pts(5, 0, 0, 1),
    "hexagon": _poly_pts(6, 0, 0, 1, rot=0),
    "star": _star_pts(0, 0, 1, 0.42),
    "heart": _heart_pts(0, 0, 1),
}


def build_shape_masks(kind, p0, p1, width, need_fill, need_outline, img_size):
    """Zwraca dict(off=(x,y), fill=maska|None, outline=maska|None) – maski L z antyaliasingiem."""
    W, H = img_size
    x0, x1 = sorted((p0[0], p1[0]))
    y0, y1 = sorted((p0[1], p1[1]))
    pad = int(math.ceil(width)) + 4
    bx0 = max(0, int(math.floor(x0)) - pad)
    by0 = max(0, int(math.floor(y0)) - pad)
    bx1 = min(W, int(math.ceil(x1)) + pad)
    by1 = min(H, int(math.ceil(y1)) + pad)
    bw, bh = bx1 - bx0, by1 - by0
    if bw <= 0 or bh <= 0:
        return None
    area = bw * bh
    ss = 3 if area <= 3_000_000 else 2 if area <= 12_000_000 else 1

    def T(p):
        return ((p[0] - bx0) * ss, (p[1] - by0) * ss)

    F = Image.new("L", (bw * ss, bh * ss), 0) if need_fill else None
    O = Image.new("L", (bw * ss, bh * ss), 0) if need_outline else None
    dF = ImageDraw.Draw(F) if F is not None else None
    dO = ImageDraw.Draw(O) if O is not None else None
    lw = max(1, int(round(width * ss)))
    a, b = T((x0, y0)), T((x1, y1))
    box = (a[0], a[1], b[0], b[1])

    if kind in ("line", "arrow"):
        s, e = T(p0), T(p1)
        length = math.hypot(e[0] - s[0], e[1] - s[1])
        if kind == "line" or length < 1:
            dO.line([s, e], fill=255, width=lw)
            if lw > 2:
                r = lw / 2
                for p in (s, e):
                    dO.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
        else:
            ang = math.atan2(e[1] - s[1], e[0] - s[0])
            hl = min(max(lw * 3.2, 14 * ss), length * 0.85)
            hw = hl * 0.48
            ux, uy = math.cos(ang), math.sin(ang)
            base = (e[0] - ux * hl, e[1] - uy * hl)
            neck = (e[0] - ux * hl * 0.7, e[1] - uy * hl * 0.7)
            dO.line([s, neck], fill=255, width=lw)
            if lw > 2:
                r = lw / 2
                dO.ellipse((s[0] - r, s[1] - r, s[0] + r, s[1] + r), fill=255)
            dO.polygon([e, (base[0] - uy * hw, base[1] + ux * hw), (base[0] + uy * hw, base[1] - ux * hw)], fill=255)
    elif kind == "rect":
        if dF: dF.rectangle(box, fill=255)
        if dO: dO.rectangle(box, outline=255, width=lw)
    elif kind == "rrect":
        radius = min(box[2] - box[0], box[3] - box[1]) * 0.22
        if hasattr(ImageDraw.ImageDraw, "rounded_rectangle"):
            if dF: dF.rounded_rectangle(box, radius, fill=255)
            if dO: dO.rounded_rectangle(box, radius, outline=255, width=lw)
        else:  # pragma: no cover
            if dF: dF.rectangle(box, fill=255)
            if dO: dO.rectangle(box, outline=255, width=lw)
    elif kind == "ellipse":
        if dF: dF.ellipse(box, fill=255)
        if dO: dO.ellipse(box, outline=255, width=lw)
    elif kind in POLY_SHAPES:
        pts = _norm_to_box(UNIT_POLYS[kind], box)
        if dF: dF.polygon(pts, fill=255)
        if dO:
            dO.line(pts + [pts[0], pts[1]], fill=255, width=lw, joint="curve")
    if ss > 1:
        if F is not None: F = F.resize((bw, bh), BOX)
        if O is not None: O = O.resize((bw, bh), BOX)
    return {"off": (bx0, by0), "fill": F, "outline": O}


def paste_layer(img, mask, off, color, lut):
    m = mask.point(lut)
    ov = Image.new("RGBA", mask.size, tuple(color[:3]) + (0,))
    ov.putalpha(m)
    box = (off[0], off[1], off[0] + mask.width, off[1] + mask.height)
    img.paste(Image.alpha_composite(img.crop(box), ov), off)


def make_gradient_mask(size, p0, p1, radial):
    W, H = size
    s = max(1, int(max(W, H) / 256))
    w, h = max(2, W // s), max(2, H // s)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L2 = dx * dx + dy * dy
    if L2 < 1e-6:
        L2 = 1.0
    L = math.sqrt(L2)
    data = bytearray(w * h)
    i = 0
    for yy in range(h):
        Y = (yy + 0.5) * H / h
        for xx in range(w):
            X = (xx + 0.5) * W / w
            if radial:
                t = math.hypot(X - p0[0], Y - p0[1]) / L
            else:
                t = ((X - p0[0]) * dx + (Y - p0[1]) * dy) / L2
            data[i] = 0 if t <= 0 else 255 if t >= 1 else int(t * 255)
            i += 1
    return Image.frombytes("L", (w, h), bytes(data)).resize((W, H), BILINEAR)


def radial_stamp(d, hard, flow=1.0):
    if d <= 2:
        return Image.new("L", (d, d), int(255 * flow))
    g = Image.radial_gradient("L").resize((d, d), BILINEAR)
    h = min(hard, 0.999) * 255
    lut = [int(255 * flow * (1.0 if v <= h else (255 - v) / (255 - h))) for v in range(256)]
    return g.point(lut)


# ───────────────────────────── drobne widgety ─────────────────────────────
def dark_titlebar(win):
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        val = ctypes.c_int(1)
        for attr in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0:
                break
    except Exception:
        pass


class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text, self.tip, self.job = widget, text, None, None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def _enter(self, _e):
        self.job = self.widget.after(450, self._show)

    def _show(self):
        if self.tip or not self.widget.winfo_exists():
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.attributes("-topmost", True)
        tk.Label(self.tip, text=self.text, bg="#0e0f13", fg=TEXT, font=(FF, 9), padx=8, pady=4,
                 highlightthickness=1, highlightbackground=BORDER).pack()
        self.tip.update_idletasks()
        self.tip.wm_geometry("+%d+%d" % (x - self.tip.winfo_width() // 2, y))

    def _leave(self, _e=None):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.tip:
            self.tip.destroy()
            self.tip = None


class IconButton(tk.Label):
    def __init__(self, parent, img, img_active, command, tip=None, bg=PANEL, pad=8):
        super().__init__(parent, image=img, bg=bg, cursor="hand2", padx=sc(pad), pady=sc(pad))
        self.img, self.img_active, self.command, self.normal_bg, self.active = img, img_active, command, bg, False
        self.bind("<Enter>", lambda e: self.config(bg=ACCENT if self.active else HOVER))
        self.bind("<Leave>", lambda e: self.config(bg=ACCENT if self.active else self.normal_bg))
        self.bind("<Button-1>", lambda e: self.command())
        if tip:
            Tooltip(self, tip)

    def set_active(self, on):
        self.active = on
        self.config(bg=ACCENT if on else self.normal_bg, image=self.img_active if on else self.img)


def flat_button(parent, text, command, accent=False, bg=None):
    base = ACCENT if accent else PANEL2
    hov = ACCENT_D if accent else HOVER
    b = tk.Label(parent, text=text, bg=base, fg="#ffffff" if accent else TEXT, padx=16, pady=7,
                 font=(FF, 10, "bold" if accent else "normal"), cursor="hand2")
    b.bind("<Enter>", lambda e: b.config(bg=hov))
    b.bind("<Leave>", lambda e: b.config(bg=base))
    b.bind("<Button-1>", lambda e: command())
    return b


def make_entry(parent, var=None, width=8, **kw):
    return tk.Entry(parent, textvariable=var, width=width, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                    relief="flat", font=(FF, 10), highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=ACCENT, **kw)


class Slider(tk.Canvas):
    def __init__(self, parent, lo, hi, value, command=None, bg=PANEL):
        super().__init__(parent, height=sc(26), bg=bg, highlightthickness=0, cursor="hand2")
        self.lo, self.hi, self.value, self.command = lo, hi, value, command
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self._on_mouse)
        self.bind("<B1-Motion>", self._on_mouse)

    def _on_mouse(self, e):
        pad = 10
        t = clamp((e.x - pad) / max(1, self.winfo_width() - 2 * pad), 0, 1)
        self.set(int(round(self.lo + t * (self.hi - self.lo))), notify=True)

    def set(self, v, notify=False):
        v = clamp(int(v), self.lo, self.hi)
        changed = v != self.value
        self.value = v
        self.redraw()
        if notify and self.command and changed:
            self.command(v)

    def redraw(self):
        self.delete("all")
        w, h, pad = self.winfo_width(), self.winfo_height(), 10
        y = h // 2
        x = pad + (self.value - self.lo) / max(1, self.hi - self.lo) * (w - 2 * pad)
        self.create_line(pad, y, w - pad, y, width=4, fill=BORDER, capstyle="round")
        self.create_line(pad, y, x, y, width=4, fill=ACCENT, capstyle="round")
        self.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#f4f5fb", outline=ACCENT, width=2)


class Dialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.withdraw()
        self.parent = parent
        self.title(title)
        self.configure(bg=PANEL)
        self.resizable(False, False)
        self.transient(parent)
        self.result = None
        self.body = tk.Frame(self, bg=PANEL, padx=20, pady=18)
        self.body.pack(fill="both", expand=True)
        self.foot = tk.Frame(self, bg=PANEL, padx=20)
        self.foot.pack(fill="x", pady=(0, 18))
        self.bind("<Escape>", lambda e: self.destroy())

    def add_buttons(self, ok_text="OK", enter=True):
        flat_button(self.foot, ok_text, self._ok, accent=True).pack(side="right")
        flat_button(self.foot, "Anuluj", self.destroy).pack(side="right", padx=8)
        if enter:
            self.bind("<Return>", lambda e: self._ok())

    def _ok(self):
        if self.validate():
            self.destroy()

    def validate(self):
        return True

    def show(self):
        self.update_idletasks()
        px, py = self.parent.winfo_rootx(), self.parent.winfo_rooty()
        pw, ph = self.parent.winfo_width(), self.parent.winfo_height()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        self.geometry("+%d+%d" % (px + (pw - w) // 2, py + (ph - h) // 3))
        self.deiconify()
        dark_titlebar(self)
        try:
            self.wait_visibility()
            self.grab_set()
        except tk.TclError:
            pass
        self.focus_set()
        self.wait_window()
        return self.result


def label(parent, text, muted=False, bold=False, size=10, **kw):
    return tk.Label(parent, text=text, bg=kw.pop("bg", PANEL), fg=MUTED if muted else TEXT,
                    font=(FF, size, "bold" if bold else "normal"), **kw)


class NewDocDialog(Dialog):
    PRESETS = [("Własny rozmiar", None), ("800 × 600", (800, 600)), ("1024 × 768", (1024, 768)),
               ("1280 × 720 (HD)", (1280, 720)), ("1920 × 1080 (Full HD)", (1920, 1080)),
               ("512 × 512", (512, 512)), ("256 × 256 (ikona)", (256, 256)), ("128 × 128 (ikona)", (128, 128)),
               ("64 × 64 (ikona)", (64, 64)), ("32 × 32 (ikona)", (32, 32)), ("16 × 16 (ikona)", (16, 16))]

    def __init__(self, parent, w, h):
        super().__init__(parent, "Nowy obraz")
        self.vw, self.vh = tk.StringVar(value=str(w)), tk.StringVar(value=str(h))
        self.bgmode = tk.StringVar(value="white")
        label(self.body, "Nowy obraz", bold=True, size=13).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))
        label(self.body, "Szablon", muted=True).grid(row=1, column=0, sticky="w", pady=4)
        self.combo = ttk.Combobox(self.body, values=[p[0] for p in self.PRESETS], state="readonly", width=24)
        self.combo.current(0)
        self.combo.grid(row=1, column=1, columnspan=3, sticky="ew", pady=4)
        self.combo.bind("<<ComboboxSelected>>", self._preset)
        label(self.body, "Szerokość", muted=True).grid(row=2, column=0, sticky="w", pady=4)
        make_entry(self.body, self.vw, 7).grid(row=2, column=1, sticky="w", pady=4)
        label(self.body, "Wysokość", muted=True).grid(row=2, column=2, sticky="e", padx=(12, 6), pady=4)
        make_entry(self.body, self.vh, 7).grid(row=2, column=3, sticky="w", pady=4)
        label(self.body, "Tło", muted=True).grid(row=3, column=0, sticky="nw", pady=(10, 4))
        fr = tk.Frame(self.body, bg=PANEL)
        fr.grid(row=3, column=1, columnspan=3, sticky="w", pady=(6, 4))
        for text, val in [("Białe", "white"), ("Przezroczyste", "transparent"), ("Czarne", "black"), ("Kolor 2 (obecny)", "color2")]:
            tk.Radiobutton(fr, text=text, value=val, variable=self.bgmode, bg=PANEL, fg=TEXT, selectcolor=PANEL2,
                           activebackground=PANEL, activeforeground=TEXT, highlightthickness=0, bd=0,
                           font=(FF, 10)).pack(anchor="w")
        self.add_buttons("Utwórz")

    def _preset(self, _e=None):
        p = self.PRESETS[self.combo.current()][1]
        if p:
            self.vw.set(str(p[0])); self.vh.set(str(p[1]))

    def validate(self):
        try:
            w, h = int(self.vw.get()), int(self.vh.get())
            if not (1 <= w <= 8000 and 1 <= h <= 8000):
                raise ValueError
        except ValueError:
            messagebox.showerror(APP, "Podaj wymiary od 1 do 8000 pikseli.", parent=self)
            return False
        self.result = (w, h, self.bgmode.get())
        return True


class ResizeDialog(Dialog):
    def __init__(self, parent, w, h):
        super().__init__(parent, "Zmień rozmiar")
        self.ow, self.oh = w, h
        self.vw, self.vh = tk.StringVar(value=str(w)), tk.StringVar(value=str(h))
        self.mode = tk.StringVar(value="scale")
        self.keep = tk.BooleanVar(value=True)
        self._lock = False
        label(self.body, "Zmień rozmiar", bold=True, size=13).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))
        fr = tk.Frame(self.body, bg=PANEL)
        fr.grid(row=1, column=0, columnspan=4, sticky="w")
        for text, val in [("Skaluj obraz (rozciąga zawartość)", "scale"), ("Zmień rozmiar płótna (przycina / dodaje tło)", "canvas")]:
            tk.Radiobutton(fr, text=text, value=val, variable=self.mode, bg=PANEL, fg=TEXT, selectcolor=PANEL2,
                           activebackground=PANEL, activeforeground=TEXT, highlightthickness=0, bd=0,
                           font=(FF, 10)).pack(anchor="w")
        label(self.body, "Szerokość", muted=True).grid(row=2, column=0, sticky="w", pady=(12, 4))
        make_entry(self.body, self.vw, 7).grid(row=2, column=1, sticky="w", pady=(12, 4))
        label(self.body, "Wysokość", muted=True).grid(row=2, column=2, sticky="e", padx=(12, 6), pady=(12, 4))
        make_entry(self.body, self.vh, 7).grid(row=2, column=3, sticky="w", pady=(12, 4))
        tk.Checkbutton(self.body, text="Zachowaj proporcje", variable=self.keep, bg=PANEL, fg=TEXT, selectcolor=PANEL2,
                       activebackground=PANEL, activeforeground=TEXT, highlightthickness=0, bd=0,
                       font=(FF, 10)).grid(row=3, column=0, columnspan=4, sticky="w", pady=4)
        self.vw.trace_add("write", lambda *a: self._link(True))
        self.vh.trace_add("write", lambda *a: self._link(False))
        self.add_buttons("Zastosuj")

    def _link(self, from_w):
        if self._lock or not self.keep.get():
            return
        try:
            if from_w:
                v = int(self.vw.get()); n = max(1, round(v * self.oh / self.ow)); tgt = self.vh
            else:
                v = int(self.vh.get()); n = max(1, round(v * self.ow / self.oh)); tgt = self.vw
        except ValueError:
            return
        self._lock = True
        tgt.set(str(n))
        self._lock = False

    def validate(self):
        try:
            w, h = int(self.vw.get()), int(self.vh.get())
            if not (1 <= w <= 8000 and 1 <= h <= 8000):
                raise ValueError
        except ValueError:
            messagebox.showerror(APP, "Podaj wymiary od 1 do 8000 pikseli.", parent=self)
            return False
        self.result = (w, h, self.mode.get())
        return True


class TextDialog(Dialog):
    def __init__(self, parent, opts):
        super().__init__(parent, "Wstaw tekst")
        label(self.body, "Wstaw tekst", bold=True, size=13).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))
        self.txt = tk.Text(self.body, width=40, height=5, bg=PANEL2, fg=TEXT, insertbackground=TEXT, relief="flat",
                           font=(FF, 11), highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
                           padx=8, pady=6, wrap="word")
        self.txt.grid(row=1, column=0, columnspan=4, sticky="ew")
        self.txt.insert("1.0", opts.get("text", ""))
        self.txt.tag_add("sel", "1.0", "end-1c")
        label(self.body, "Czcionka", muted=True).grid(row=2, column=0, sticky="w", pady=(12, 4))
        self.fam = ttk.Combobox(self.body, values=list(FONT_SETS), state="readonly", width=18)
        self.fam.set(opts.get("family", "Bezszeryfowa"))
        self.fam.grid(row=2, column=1, sticky="w", pady=(12, 4))
        label(self.body, "Rozmiar", muted=True).grid(row=2, column=2, sticky="e", padx=(12, 6), pady=(12, 4))
        self.size = tk.Spinbox(self.body, from_=6, to=500, width=5, bg=PANEL2, fg=TEXT, relief="flat", font=(FF, 10),
                               buttonbackground=PANEL2, insertbackground=TEXT, highlightthickness=1,
                               highlightbackground=BORDER, highlightcolor=ACCENT)
        self.size.delete(0, "end"); self.size.insert(0, str(opts.get("size", 32)))
        self.size.grid(row=2, column=3, sticky="w", pady=(12, 4))
        self.bold = tk.BooleanVar(value=opts.get("bold", False))
        self.italic = tk.BooleanVar(value=opts.get("italic", False))
        fr = tk.Frame(self.body, bg=PANEL)
        fr.grid(row=3, column=0, columnspan=4, sticky="w", pady=4)
        for text, var in [("Pogrubienie", self.bold), ("Kursywa", self.italic)]:
            tk.Checkbutton(fr, text=text, variable=var, bg=PANEL, fg=TEXT, selectcolor=PANEL2, activebackground=PANEL,
                           activeforeground=TEXT, highlightthickness=0, bd=0, font=(FF, 10)).pack(side="left", padx=(0, 14))
        self.add_buttons("Wstaw", enter=False)
        self.txt.focus_set()

    def show(self):
        r = super().show()
        return r

    def validate(self):
        text = self.txt.get("1.0", "end-1c")
        if not text.strip():
            return True and self._empty()
        try:
            size = clamp(int(self.size.get()), 6, 500)
        except ValueError:
            size = 32
        self.result = {"text": text, "family": self.fam.get(), "size": size,
                       "bold": self.bold.get(), "italic": self.italic.get()}
        return True

    def _empty(self):
        self.result = None
        return True


# ───────────────────────────── aplikacja ─────────────────────────────
class Paintix:
    def __init__(self, root, start_file=None):
        self.root = root
        root.title(f"{APP} {VERSION}")
        root.geometry("1380x880")
        root.minsize(1080, 700)
        root.configure(bg=BG)

        # --- stan narzędzi
        self.tool = "brush"
        self.primary = (20, 20, 28)
        self.secondary = (255, 255, 255)
        self.size = 8
        self.opacity = 100
        self.tol = 20
        self.fill_mode = 0
        self.sym_mode = 0
        self.grad_kind = 0
        self.show_grid = tk.BooleanVar(value=False)
        self.recent = []
        self.text_opts = {"text": "Paintix", "family": "Bezszeryfowa", "size": 48, "bold": False, "italic": False}
        # --- dokument
        self.img = None
        self.path = None
        self.modified = False
        self._prev_modified = False
        self.transparent = False
        self.bg_color = (255, 255, 255, 255)
        self.undo_stack, self.redo_stack = [], []
        self.clipboard = None
        # --- widok
        self.zoom, self.ox, self.oy = 1.0, 0.0, 0.0
        self._need_fit = True
        self._refresh_pending = False
        self._checker = None
        self.photo = None
        self.space_down = False
        self.panning = False
        self.guide = None
        # --- operacje
        self.stroke_active = False
        self.base = None
        self.mask = None
        self.dirty = None
        self.stamp_cache = {}
        self.spray_job = None
        self.shape_start = None
        self.sel_rect = None
        self.sel_img = None
        self.sel_base = None
        self.sel_mode = None
        self.sel_off = (0, 0)
        self.sel_start = (0, 0)
        self.pressed_btn = 1
        self.hint_job = None

        self.setup_style()
        self.load_icons()
        self.build_ui()
        self.bind_keys()
        self.new_document(1024, 640, "white", reset_path=True)
        self.set_tool("brush")
        self.update_colors()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.update_idletasks()
        dark_titlebar(root)
        if start_file and os.path.isfile(start_file):
            root.after(100, lambda: self.open_file(start_file))

    # ───────── styl / zasoby
    def setup_style(self):
        r = self.root
        r.option_add("*TCombobox*Listbox.background", PANEL2)
        r.option_add("*TCombobox*Listbox.foreground", TEXT)
        r.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        r.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        r.option_add("*TCombobox*Listbox.font", (FF, 10))
        st = ttk.Style(r)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TCombobox", fieldbackground=PANEL2, background=PANEL2, foreground=TEXT, arrowcolor=TEXT,
                     bordercolor=BORDER, lightcolor=PANEL2, darkcolor=PANEL2, selectbackground=PANEL2,
                     selectforeground=TEXT, padding=5)
        st.map("TCombobox", fieldbackground=[("readonly", PANEL2)], foreground=[("readonly", TEXT)],
               selectbackground=[("readonly", PANEL2)], selectforeground=[("readonly", TEXT)],
               bordercolor=[("focus", ACCENT)])

    def load_icons(self):
        self.icons, self.icons_on = {}, {}
        for name in ICONS:
            sz = sc(26)
            self.icons[name] = ImageTk.PhotoImage(render_icon(name, sz))
            self.icons_on[name] = ImageTk.PhotoImage(render_icon(name, sz, IC_FG_ACTIVE, IC_AC_ACTIVE))
        self.logo_img = ImageTk.PhotoImage(render_logo(sc(28)))
        try:
            self.root.iconphoto(True, ImageTk.PhotoImage(render_logo(64)))
        except Exception:
            pass

    # ───────── budowa interfejsu
    def build_ui(self):
        r = self.root
        # nagłówek
        hdr = tk.Frame(r, bg=HEADER)
        hdr.pack(fill="x")
        tk.Label(hdr, image=self.logo_img, bg=HEADER).pack(side="left", padx=(14, 8), pady=8)
        tk.Label(hdr, text=APP, font=(FF, 13, "bold"), fg=TEXT, bg=HEADER).pack(side="left")
        tk.Label(hdr, text=VERSION, font=(FF, 8, "bold"), fg="#ffffff", bg=ACCENT, padx=5).pack(side="left", padx=(6, 18))
        self.build_menus(hdr)
        tk.Frame(hdr, bg=BORDER, width=1, height=sc(24)).pack(side="left", padx=12)
        for name, cmd, tip in [("new", self.cmd_new, "Nowy (Ctrl+N)"), ("open", self.cmd_open, "Otwórz (Ctrl+O)"),
                               ("save", self.save, "Zapisz (Ctrl+S)")]:
            IconButton(hdr, self.icons[name], self.icons_on[name], cmd, tip, bg=HEADER, pad=6).pack(side="left", padx=1)
        tk.Frame(hdr, bg=BORDER, width=1, height=sc(24)).pack(side="left", padx=12)
        for name, cmd, tip in [("undo", self.undo, "Cofnij (Ctrl+Z)"), ("redo", self.redo, "Ponów (Ctrl+Y)")]:
            IconButton(hdr, self.icons[name], self.icons_on[name], cmd, tip, bg=HEADER, pad=6).pack(side="left", padx=1)
        self.title_lbl = tk.Label(hdr, text="", font=(FF, 10), fg=MUTED, bg=HEADER)
        self.title_lbl.pack(side="right", padx=18)
        tk.Frame(r, bg=BORDER, height=1).pack(fill="x")

        # pasek stanu
        sb = tk.Frame(r, bg=HEADER)
        sb.pack(side="bottom", fill="x")
        tk.Frame(r, bg=BORDER, height=1).pack(side="bottom", fill="x")
        self.st_hint = tk.Label(sb, text="", bg=HEADER, fg=MUTED, font=(FF, 9), anchor="w")
        self.st_hint.pack(side="left", padx=14, pady=5)
        zf = tk.Frame(sb, bg=HEADER)
        zf.pack(side="right", padx=10)
        for text, cmd in [("−", lambda: self.set_zoom(self.zoom / 1.25)), ("+", lambda: self.set_zoom(self.zoom * 1.25))]:
            b = tk.Label(zf, text=text, bg=HEADER, fg=TEXT, font=(FF, 12, "bold"), width=2, cursor="hand2")
            b.bind("<Button-1>", lambda e, c=cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.config(bg=HOVER)); b.bind("<Leave>", lambda e, w=b: w.config(bg=HEADER))
            b.pack(side="left") if text == "−" else None
            if text == "+":
                self.st_zoom = tk.Label(zf, text="100%", bg=HEADER, fg=TEXT, font=(FF, 9), width=6)
                self.st_zoom.pack(side="left")
                b.pack(side="left")
        fit = tk.Label(zf, text="Dopasuj", bg=HEADER, fg=ACCENT, font=(FF, 9, "bold"), cursor="hand2", padx=8)
        fit.bind("<Button-1>", lambda e: self.fit_view())
        fit.pack(side="left")
        self.st_size = tk.Label(sb, text="", bg=HEADER, fg=MUTED, font=(FF, 9), width=18)
        self.st_size.pack(side="right", padx=8)
        self.st_pos = tk.Label(sb, text="", bg=HEADER, fg=MUTED, font=(FF, 9), width=14)
        self.st_pos.pack(side="right", padx=8)

        body = tk.Frame(r, bg=BG)
        body.pack(fill="both", expand=True)

        # lewy panel – narzędzia
        left = tk.Frame(body, bg=PANEL, width=sc(176))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        tk.Frame(body, bg=BORDER, width=1).pack(side="left", fill="y")
        self.tool_btns = {}
        for title, ids in SECTIONS:
            label(left, title, muted=True, size=8, bold=True).pack(anchor="w", padx=14, pady=(14, 4))
            grid = tk.Frame(left, bg=PANEL)
            grid.pack(anchor="w", padx=9)
            for i, tid in enumerate(ids):
                t = TOOL_INFO[tid]
                b = IconButton(grid, self.icons[tid], self.icons_on[tid], lambda x=tid: self.set_tool(x),
                               f"{t[1]}  ({t[2]})", pad=8)
                b.grid(row=i // 3, column=i % 3, padx=2, pady=2)
                self.tool_btns[tid] = b

        # prawy panel
        right = tk.Frame(body, bg=PANEL, width=sc(262))
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        tk.Frame(body, bg=BORDER, width=1).pack(side="right", fill="y")
        self.build_right(right)

        # płótno
        self.canvas = tk.Canvas(body, bg=CANVAS_BG, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(side="left", fill="both", expand=True)
        c = self.canvas
        c.bind("<Configure>", self.on_canvas_configure)
        c.bind("<ButtonPress-1>", lambda e: self.on_press(e, 1))
        c.bind("<B1-Motion>", lambda e: self.on_drag(e))
        c.bind("<ButtonRelease-1>", lambda e: self.on_release(e))
        c.bind(f"<ButtonPress-{RIGHT_BTN}>", lambda e: self.on_press(e, 3))
        c.bind(f"<B{RIGHT_BTN}-Motion>", lambda e: self.on_drag(e))
        c.bind(f"<ButtonRelease-{RIGHT_BTN}>", lambda e: self.on_release(e))
        c.bind(f"<ButtonPress-{MIDDLE_BTN}>", lambda e: self.on_press(e, 2))
        c.bind(f"<B{MIDDLE_BTN}-Motion>", lambda e: self.on_drag(e))
        c.bind(f"<ButtonRelease-{MIDDLE_BTN}>", lambda e: self.on_release(e))
        c.bind("<Motion>", self.on_motion)
        c.bind("<Leave>", lambda e: (c.delete("cursor"), self.st_pos.config(text="")))
        c.bind("<MouseWheel>", self.on_wheel)
        c.bind("<Button-4>", lambda e: self.on_wheel(e, 1))
        c.bind("<Button-5>", lambda e: self.on_wheel(e, -1))

    def build_menus(self, hdr):
        def add(title):
            mb = tk.Menubutton(hdr, text=title, bg=HEADER, fg=TEXT, activebackground=HOVER, activeforeground=TEXT,
                               bd=0, padx=10, pady=6, font=(FF, 10), relief="flat", cursor="hand2")
            m = tk.Menu(mb, tearoff=0, bg=PANEL, fg=TEXT, activebackground=ACCENT, activeforeground="#ffffff", bd=0,
                        relief="flat", font=(FF, 10), disabledforeground=MUTED, selectcolor=ACCENT)
            mb["menu"] = m
            mb.pack(side="left")
            return m

        m = add("Plik")
        m.add_command(label="Nowy…", accelerator="Ctrl+N", command=self.cmd_new)
        m.add_command(label="Otwórz…", accelerator="Ctrl+O", command=self.cmd_open)
        m.add_separator()
        m.add_command(label="Zapisz", accelerator="Ctrl+S", command=self.save)
        m.add_command(label="Zapisz jako…  (PNG, JPG, JPEG, ICO)", accelerator="Ctrl+Shift+S", command=self.save_as)
        m.add_command(label="Zapisz jako ikonę (.ico)…", command=lambda: self.save_as(".ico"))
        m.add_separator()
        m.add_command(label="Wyjdź", command=self.on_close)

        m = add("Edycja")
        m.add_command(label="Cofnij", accelerator="Ctrl+Z", command=self.undo)
        m.add_command(label="Ponów", accelerator="Ctrl+Y", command=self.redo)
        m.add_separator()
        m.add_command(label="Wytnij", accelerator="Ctrl+X", command=self.cut)
        m.add_command(label="Kopiuj", accelerator="Ctrl+C", command=self.copy)
        m.add_command(label="Wklej", accelerator="Ctrl+V", command=self.paste)
        m.add_command(label="Usuń zaznaczenie", accelerator="Del", command=self.delete_selection)
        m.add_command(label="Zaznacz wszystko", accelerator="Ctrl+A", command=self.select_all)
        m.add_separator()
        m.add_command(label="Wyczyść płótno", command=self.clear_canvas)

        m = add("Obraz")
        m.add_command(label="Zmień rozmiar / płótno…", accelerator="Ctrl+R", command=self.cmd_resize)
        m.add_command(label="Przytnij do zaznaczenia", command=self.crop_to_selection)
        m.add_separator()
        m.add_command(label="Obróć w prawo o 90°", command=lambda: self.transform(TRN.ROTATE_270))
        m.add_command(label="Obróć w lewo o 90°", command=lambda: self.transform(TRN.ROTATE_90))
        m.add_command(label="Obróć o 180°", command=lambda: self.transform(TRN.ROTATE_180))
        m.add_separator()
        m.add_command(label="Odbij poziomo", command=lambda: self.transform(TRN.FLIP_LEFT_RIGHT))
        m.add_command(label="Odbij pionowo", command=lambda: self.transform(TRN.FLIP_TOP_BOTTOM))

        m = add("Filtry")
        flt = [("Negatyw", self.f_invert), ("Skala szarości", self.f_gray), ("Sepia", self.f_sepia), None,
               ("Rozmycie", self.f_blur), ("Mocne rozmycie", self.f_blur_strong), ("Wyostrzenie", self.f_sharpen),
               ("Kontury", self.f_edges), ("Wytłoczenie", self.f_emboss), None,
               ("Posteryzacja", self.f_poster), ("Pikselizacja", self.f_pixel), None,
               ("Jaśniej", lambda: self.f_enh(ImageEnhance.Brightness, 1.2)),
               ("Ciemniej", lambda: self.f_enh(ImageEnhance.Brightness, 0.8)),
               ("Większy kontrast", lambda: self.f_enh(ImageEnhance.Contrast, 1.25)),
               ("Mniejszy kontrast", lambda: self.f_enh(ImageEnhance.Contrast, 0.8)),
               ("Bardziej nasycone", lambda: self.f_enh(ImageEnhance.Color, 1.4)),
               ("Mniej nasycone", lambda: self.f_enh(ImageEnhance.Color, 0.6))]
        for it in flt:
            m.add_separator() if it is None else m.add_command(label=it[0], command=it[1])

        m = add("Widok")
        m.add_command(label="Przybliż", accelerator="Ctrl++", command=lambda: self.set_zoom(self.zoom * 1.25))
        m.add_command(label="Oddal", accelerator="Ctrl+−", command=lambda: self.set_zoom(self.zoom / 1.25))
        m.add_command(label="Rozmiar rzeczywisty (100%)", accelerator="Ctrl+1", command=lambda: self.set_zoom(1.0))
        m.add_command(label="Dopasuj do okna", accelerator="Ctrl+0", command=self.fit_view)
        m.add_separator()
        m.add_checkbutton(label="Siatka pikseli (przy dużym powiększeniu)", variable=self.show_grid,
                          command=self.request_refresh)

        m = add("Pomoc")
        m.add_command(label="Skróty klawiszowe", command=self.show_help)
        m.add_command(label=f"O programie {APP}", command=self.show_about)

    def build_right(self, right):
        # kolory
        label(right, "KOLORY", muted=True, size=8, bold=True).pack(anchor="w", padx=14, pady=(14, 6))
        row = tk.Frame(right, bg=PANEL)
        row.pack(fill="x", padx=14)
        self.color_cv = tk.Canvas(row, width=sc(78), height=sc(64), bg=PANEL, highlightthickness=0, cursor="hand2")
        self.color_cv.pack(side="left")
        self.color_cv.bind("<Button-1>", self.on_color_preview)
        col2 = tk.Frame(row, bg=PANEL)
        col2.pack(side="left", padx=12)
        self.hex_var = tk.StringVar()
        self.hex_entry = make_entry(col2, self.hex_var, 9)
        self.hex_entry.pack(anchor="w", ipady=3)
        self.hex_entry.bind("<Return>", self.on_hex)
        self.hex_entry.bind("<FocusOut>", self.on_hex)
        sw = IconButton(col2, self.icons["swap"], self.icons_on["swap"], self.swap_colors, "Zamień kolory (X)", pad=4)
        sw.pack(anchor="w", pady=(6, 0))
        label(right, "LPM – kolor 1  •  PPM – kolor 2", muted=True, size=8).pack(anchor="w", padx=14, pady=(8, 4))
        pal = tk.Frame(right, bg=PANEL)
        pal.pack(padx=14, anchor="w")
        cs = sc(22)
        for i, col in enumerate(PALETTE):
            f = tk.Frame(pal, bg=col, width=cs, height=cs, highlightthickness=1, highlightbackground=BORDER, cursor="hand2")
            f.grid(row=i // 8, column=i % 8, padx=1, pady=1)
            rgb = hex_to_rgb(col)
            f.bind("<Button-1>", lambda e, c=rgb: self.set_primary(c))
            f.bind(f"<Button-{RIGHT_BTN}>", lambda e, c=rgb: self.set_secondary(c))
        label(right, "OSTATNIE", muted=True, size=8, bold=True).pack(anchor="w", padx=14, pady=(10, 4))
        rec = tk.Frame(right, bg=PANEL)
        rec.pack(padx=14, anchor="w")
        self.recent_frames = []
        for i in range(8):
            f = tk.Frame(rec, bg=PANEL2, width=cs, height=cs, highlightthickness=1, highlightbackground=BORDER, cursor="hand2")
            f.grid(row=0, column=i, padx=1, pady=1)
            f.bind("<Button-1>", lambda e, k=i: self.recent_pick(k, 1))
            f.bind(f"<Button-{RIGHT_BTN}>", lambda e, k=i: self.recent_pick(k, 3))
            self.recent_frames.append(f)
        tk.Frame(right, bg=BORDER, height=1).pack(fill="x", padx=14, pady=14)

        # właściwości narzędzia
        self.tool_title = label(right, "", bold=True, size=12)
        self.tool_title.pack(anchor="w", padx=14)
        self.tool_hint = label(right, "", muted=True, size=9, wraplength=sc(230), justify="left")
        self.tool_hint.pack(anchor="w", padx=14, pady=(2, 10))
        self.props = tk.Frame(right, bg=PANEL)
        self.props.pack(fill="x", padx=14)
        self.groups = {}

        def group(name):
            f = tk.Frame(self.props, bg=PANEL)
            self.groups[name] = f
            return f

        def slider_group(name, title, lo, hi, val, cb, fmt):
            f = group(name)
            top = tk.Frame(f, bg=PANEL)
            top.pack(fill="x")
            label(top, title, muted=True).pack(side="left")
            lbl = label(top, fmt(val), bold=True)
            lbl.pack(side="right")
            sl = Slider(f, lo, hi, val, lambda v: (lbl.config(text=fmt(v)), cb(v)))
            sl.pack(fill="x", pady=(2, 0))
            return sl, lbl

        self.size_slider, self.size_lbl = slider_group("size", "Rozmiar / grubość", 1, 200, self.size, self.on_size, lambda v: f"{v} px")
        self.op_slider, self.op_lbl = slider_group("opacity", "Krycie", 1, 100, self.opacity, self.on_opacity, lambda v: f"{v}%")
        self.tol_slider, self.tol_lbl = slider_group("tol", "Tolerancja wypełnienia", 0, 100, self.tol, self.on_tol, lambda v: f"{v}%")

        def combo_group(name, title, values, cb):
            f = group(name)
            label(f, title, muted=True).pack(anchor="w")
            cb_ = ttk.Combobox(f, values=values, state="readonly")
            cb_.current(0)
            cb_.pack(fill="x", pady=(3, 0))
            cb_.bind("<<ComboboxSelected>>", lambda e: (cb(cb_.current()), self.canvas.focus_set()))
            return cb_

        self.fill_combo = combo_group("fill", "Styl kształtu", ["Sam kontur", "Kontur + wypełnienie", "Samo wypełnienie"],
                                      lambda i: setattr(self, "fill_mode", i))
        self.sym_combo = combo_group("sym", "Symetria", ["Wyłączona", "Pozioma (lustro)", "Pionowa (lustro)", "Czterokierunkowa"],
                                     lambda i: setattr(self, "sym_mode", i))
        self.grad_combo = combo_group("grad", "Typ gradientu", ["Liniowy", "Kołowy"], lambda i: setattr(self, "grad_kind", i))

    # ───────── klawiatura
    def bind_keys(self):
        r = self.root
        g = self.guard
        pairs = {
            "<Control-n>": self.cmd_new, "<Control-o>": self.cmd_open, "<Control-s>": self.save,
            "<Control-S>": self.save_as, "<Control-z>": self.undo, "<Control-y>": self.redo, "<Control-Z>": self.redo,
            "<Control-x>": self.cut, "<Control-c>": self.copy, "<Control-v>": self.paste, "<Control-a>": self.select_all,
            "<Control-r>": self.cmd_resize, "<Control-0>": self.fit_view, "<Control-1>": lambda: self.set_zoom(1.0),
            "<Control-plus>": lambda: self.set_zoom(self.zoom * 1.25), "<Control-equal>": lambda: self.set_zoom(self.zoom * 1.25),
            "<Control-minus>": lambda: self.set_zoom(self.zoom / 1.25),
        }
        for seq, fn in pairs.items():
            r.bind(seq, lambda e, f=fn: g(f))
        r.bind("<Key>", self.on_key)
        r.bind("<KeyPress-space>", self.on_space_down)
        r.bind("<KeyRelease-space>", self.on_space_up)
        self.key_map = {t[2].lower(): t[0] for t in TOOLS}

    def focus_in_text(self):
        try:
            w = self.root.focus_get()
        except Exception:
            return False
        return isinstance(w, (tk.Entry, tk.Text, tk.Spinbox, ttk.Combobox, ttk.Entry))

    def guard(self, fn):
        if self.focus_in_text():
            return None
        fn()
        return "break"

    def on_key(self, e):
        if self.focus_in_text() or (e.state & 0x4):
            return
        k = e.keysym
        if k == "bracketleft":
            self.set_size(self.size - (1 if self.size <= 10 else 3))
        elif k == "bracketright":
            self.set_size(self.size + (1 if self.size < 10 else 3))
        elif k.lower() in ("x",) and len(k) == 1:
            self.swap_colors()
        elif k.lower() in self.key_map and len(k) == 1:
            self.set_tool(self.key_map[k.lower()])
        elif k == "Delete":
            self.delete_selection()
        elif k in ("Return", "Escape"):
            self.commit_selection()

    def on_space_down(self, e):
        if self.focus_in_text() or self.space_down:
            return
        self.space_down = True
        self.canvas.config(cursor="fleur")

    def on_space_up(self, e):
        self.space_down = False
        self.apply_cursor()

    # ───────── dokument / historia
    def new_document(self, w, h, bgmode, reset_path=True):
        if bgmode == "transparent":
            col, self.transparent = (0, 0, 0, 0), True
            self.bg_color = (255, 255, 255, 255)
        else:
            rgb = {"white": (255, 255, 255), "black": (0, 0, 0), "color2": self.secondary}[bgmode]
            col, self.transparent = rgb + (255,), False
            self.bg_color = col
        self.set_document(Image.new("RGBA", (w, h), col), None)

    def set_document(self, img, path):
        self.stop_stroke()
        self.img = img
        self.path = path
        self.undo_stack.clear(); self.redo_stack.clear()
        self.sel_rect = self.sel_img = self.sel_base = None
        self.modified = False
        self.update_title()
        self.fit_view()
        self.update_size_label()

    def push_undo(self):
        self._prev_modified = self.modified
        self.undo_stack.append(self.img.copy())
        W, H = self.img.size
        limit = int(clamp(3.0e8 / max(1, W * H * 4), 8, 60))
        del self.undo_stack[:-limit]
        self.redo_stack.clear()
        self.set_modified(True)

    def begin_edit(self):
        self.commit_selection()
        self.push_undo()

    def cancel_edit(self):
        if self.undo_stack:
            self.undo_stack.pop()
        self.set_modified(self._prev_modified)

    def set_modified(self, v):
        self.modified = v
        self.update_title()

    def update_title(self):
        name = os.path.basename(self.path) if self.path else "Bez tytułu"
        mod = " •" if self.modified else ""
        self.root.title(f"{name}{mod} – {APP} {VERSION}")
        self.title_lbl.config(text=f"{name}{mod}")

    def update_size_label(self, extra=None):
        W, H = self.img.size
        self.st_size.config(text=extra if extra else f"{W} × {H} px")

    def undo(self):
        self.stop_stroke()
        self.commit_selection()
        if not self.undo_stack:
            return
        self.redo_stack.append(self.img.copy())
        self.img = self.undo_stack.pop()
        self.set_modified(True)
        self.after_image_change()

    def redo(self):
        self.stop_stroke()
        self.commit_selection()
        if not self.redo_stack:
            return
        self.undo_stack.append(self.img.copy())
        self.img = self.redo_stack.pop()
        self.set_modified(True)
        self.after_image_change()

    def after_image_change(self, refit=False):
        self.update_size_label()
        if refit:
            self.fit_view()
        else:
            self.fix_view()
            self.request_refresh()

    def erase_fill(self):
        return (0, 0, 0, 0) if self.transparent else self.bg_color

    def confirm_discard(self):
        if not self.modified:
            return True
        r = messagebox.askyesnocancel(APP, "Masz niezapisane zmiany.\nCzy chcesz je zapisać?", parent=self.root)
        if r is None:
            return False
        return self.save() if r else True

    def on_close(self):
        if self.confirm_discard():
            self.root.destroy()

    # ───────── pliki
    def cmd_new(self):
        if not self.confirm_discard():
            return
        res = NewDocDialog(self.root, *self.img.size).show()
        if res:
            self.new_document(*res)

    def cmd_open(self):
        if not self.confirm_discard():
            return
        p = filedialog.askopenfilename(parent=self.root, title="Otwórz obraz", filetypes=[
            ("Obrazy", "*.png *.jpg *.jpeg *.ico *.bmp *.gif *.webp *.tif *.tiff"), ("Wszystkie pliki", "*.*")])
        if p:
            self.open_file(p)

    def open_file(self, p):
        try:
            im = Image.open(p)
            im = ImageOps.exif_transpose(im)
            im = im.convert("RGBA")
        except Exception as ex:
            messagebox.showerror(APP, f"Nie udało się otworzyć pliku:\n{ex}", parent=self.root)
            return
        a_min = im.getchannel("A").getextrema()[0]
        self.transparent = a_min < 255
        self.bg_color = (255, 255, 255, 255)
        self.set_document(im, p)
        self.flash(f"Otwarto: {os.path.basename(p)}")

    def save(self):
        if self.path and os.path.splitext(self.path)[1].lower() in (".png", ".jpg", ".jpeg", ".ico"):
            return self.write_file(self.path)
        return self.save_as()

    def save_as(self, default_ext=None):
        self.commit_selection()
        ext0 = default_ext or (os.path.splitext(self.path)[1].lower() if self.path else ".png")
        if ext0 not in (".png", ".jpg", ".jpeg", ".ico"):
            ext0 = ".png"
        types = [("PNG (*.png)", "*.png"), ("JPG (*.jpg)", "*.jpg"), ("JPEG (*.jpeg)", "*.jpeg"), ("Ikona ICO (*.ico)", "*.ico")]
        order = {".png": 0, ".jpg": 1, ".jpeg": 2, ".ico": 3}[ext0]
        types = [types[order]] + [t for i, t in enumerate(types) if i != order]
        init = os.path.splitext(os.path.basename(self.path))[0] if self.path else "obraz"
        p = filedialog.asksaveasfilename(parent=self.root, title="Zapisz jako", defaultextension=ext0,
                                         initialfile=init, filetypes=types)
        if not p:
            return False
        if os.path.splitext(p)[1].lower() not in (".png", ".jpg", ".jpeg", ".ico"):
            p += ext0
        return self.write_file(p)

    def write_file(self, p):
        ext = os.path.splitext(p)[1].lower()
        img = self.img
        try:
            if ext == ".png":
                img.save(p, "PNG", optimize=True)
            elif ext in (".jpg", ".jpeg"):
                flat = Image.new("RGB", img.size, (255, 255, 255))
                flat.paste(img, mask=img.getchannel("A"))
                flat.save(p, "JPEG", quality=95, subsampling=0, optimize=True)
            elif ext == ".ico":
                self.save_ico(img, p)
            else:
                raise ValueError("Obsługiwane formaty: .png, .jpg, .jpeg, .ico")
        except Exception as ex:
            messagebox.showerror(APP, f"Nie udało się zapisać pliku:\n{ex}", parent=self.root)
            return False
        self.path = p
        self.set_modified(False)
        msg = f"Zapisano: {os.path.basename(p)}"
        if ext == ".ico":
            msg += "  (ikona wielorozdzielcza 16–256 px)"
        self.flash(msg)
        return True

    @staticmethod
    def save_ico(img, p):
        w, h = img.size
        side = max(w, h)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(img, ((side - w) // 2, (side - h) // 2))
        if side != 256:
            res = NEAREST if (side < 256 and 256 % side == 0) else LANCZOS
            sq = sq.resize((256, 256), res)
        sq.save(p, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    def flash(self, msg, ms=4000):
        self.st_hint.config(text=msg, fg=ACCENT)
        if self.hint_job:
            self.root.after_cancel(self.hint_job)
        self.hint_job = self.root.after(ms, lambda: (self.st_hint.config(fg=MUTED), self.show_tool_hint()))

    def show_tool_hint(self):
        self.st_hint.config(text=TOOL_INFO[self.tool][3])

    # ───────── kolory
    def set_primary(self, rgb, remember=True):
        self.primary = tuple(int(v) for v in rgb[:3])
        if remember:
            self.add_recent(self.primary)
        self.update_colors()

    def set_secondary(self, rgb, remember=True):
        self.secondary = tuple(int(v) for v in rgb[:3])
        if remember:
            self.add_recent(self.secondary)
        self.update_colors()

    def swap_colors(self):
        self.primary, self.secondary = self.secondary, self.primary
        self.update_colors()

    def add_recent(self, rgb):
        if rgb in self.recent:
            self.recent.remove(rgb)
        self.recent.insert(0, rgb)
        del self.recent[8:]
        for i, f in enumerate(self.recent_frames):
            f.config(bg=rgb_to_hex(self.recent[i]) if i < len(self.recent) else PANEL2)

    def recent_pick(self, i, btn):
        if i < len(self.recent):
            (self.set_primary if btn == 1 else self.set_secondary)(self.recent[i], remember=False)

    def update_colors(self):
        c = self.color_cv
        c.delete("all")
        s = sc(1)
        c.create_rectangle(26 * s, 20 * s, 74 * s, 60 * s, fill=rgb_to_hex(self.secondary), outline=BORDER, width=2, tags="sec")
        c.create_rectangle(4 * s, 4 * s, 52 * s, 44 * s, fill=rgb_to_hex(self.primary), outline="#ffffff", width=2, tags="pri")
        self.hex_var.set(rgb_to_hex(self.primary).upper())

    def on_color_preview(self, e):
        s = sc(1)
        if e.x <= 52 * s and e.y <= 44 * s:
            self.choose_color(True)
        else:
            self.choose_color(False)

    def choose_color(self, primary):
        cur = self.primary if primary else self.secondary
        rgb, _ = colorchooser.askcolor(color=rgb_to_hex(cur), parent=self.root,
                                       title="Kolor 1 (główny)" if primary else "Kolor 2 (tło/wypełnienie)")
        if rgb:
            (self.set_primary if primary else self.set_secondary)(rgb)

    def on_hex(self, _e=None):
        try:
            self.set_primary(hex_to_rgb(self.hex_var.get()))
        except ValueError:
            self.hex_var.set(rgb_to_hex(self.primary).upper())
        if _e is not None and _e.keysym == "Return":
            self.canvas.focus_set()

    # ───────── wybór narzędzia / właściwości
    def set_tool(self, tid):
        if tid != "select":
            self.commit_selection()
        self.stop_stroke()
        self.tool = tid
        for k, b in self.tool_btns.items():
            b.set_active(k == tid)
        self.tool_title.config(text=TOOL_INFO[tid][1])
        self.tool_hint.config(text=TOOL_INFO[tid][3])
        self.show_tool_hint()
        for g in self.groups.values():
            g.pack_forget()
        for name in ["size", "opacity", "fill", "tol", "sym", "grad"]:
            if name in PROPS[tid]:
                self.groups[name].pack(fill="x", pady=(0, 10))
        self.canvas.delete("cursor")
        self.apply_cursor()

    def apply_cursor(self):
        cur = {"hand": "fleur", "zoom": "plus", "text": "xterm", "picker": "tcross"}.get(self.tool, "crosshair")
        self.canvas.config(cursor="fleur" if self.space_down else cur)

    def on_size(self, v):
        self.size = v

    def on_opacity(self, v):
        self.opacity = v

    def on_tol(self, v):
        self.tol = v

    def set_size(self, v):
        v = clamp(int(v), 1, 200)
        self.size = v
        self.size_slider.set(v)
        self.size_lbl.config(text=f"{v} px")

    # ───────── widok (zoom / pan)
    def to_img(self, cx, cy):
        return (cx - self.ox) / self.zoom, (cy - self.oy) / self.zoom

    def vsize(self):
        return max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())

    def fit_view(self):
        if self.img is None:
            return
        vw, vh = self.vsize()
        if vw < 100:
            self._need_fit = True
            return
        W, H = self.img.size
        z = min((vw - 70) / W, (vh - 70) / H)
        z = clamp(z, 0.02, 32)
        if z > 1:
            z = float(math.floor(z))
        self.zoom = z
        self.ox, self.oy = (vw - W * z) / 2, (vh - H * z) / 2
        self.update_zoom_label()
        self.request_refresh()

    def fix_view(self):
        vw, vh = self.vsize()
        W, H = self.img.size
        z, m = self.zoom, 90
        iw, ih = W * z, H * z
        self.ox = (vw - iw) / 2 if iw + 2 * m <= vw else min(m, max(vw - iw - m, self.ox))
        self.oy = (vh - ih) / 2 if ih + 2 * m <= vh else min(m, max(vh - ih - m, self.oy))

    def set_zoom(self, z, cx=None, cy=None):
        vw, vh = self.vsize()
        cx = vw / 2 if cx is None else cx
        cy = vh / 2 if cy is None else cy
        fx, fy = self.to_img(cx, cy)
        self.zoom = clamp(z, 0.02, 64)
        self.ox, self.oy = cx - fx * self.zoom, cy - fy * self.zoom
        self.fix_view()
        self.update_zoom_label()
        self.request_refresh()

    def update_zoom_label(self):
        self.st_zoom.config(text=f"{int(round(self.zoom * 100))}%")

    def on_wheel(self, e, direction=None):
        d = direction if direction is not None else (1 if e.delta > 0 else -1)
        self.set_zoom(self.zoom * (1.2 ** d), e.x, e.y)

    def on_canvas_configure(self, e):
        if self._need_fit and e.width > 100:
            self._need_fit = False
            self.fit_view()
        else:
            self.fix_view()
            self.request_refresh()

    # ───────── rysowanie widoku
    def request_refresh(self):
        if not self._refresh_pending:
            self._refresh_pending = True
            self.root.after_idle(self.refresh)

    def checker_bg(self, vw, vh):
        if self._checker is None or self._checker.size != (vw, vh):
            cell = 8
            gw, gh = vw // cell + 2, vh // cell + 2
            small = Image.new("RGB", (gw, gh))
            small.putdata([(200, 200, 205) if (x + y) % 2 else (150, 150, 158) for y in range(gh) for x in range(gw)])
            self._checker = small.resize((gw * cell, gh * cell), NEAREST).crop((0, 0, vw, vh))
        return self._checker

    def refresh(self):
        self._refresh_pending = False
        c = self.canvas
        vw, vh = self.vsize()
        if vw < 10 or self.img is None:
            return
        z, W, H = self.zoom, *self.img.size
        c.delete("view")
        c.delete("overlay")
        ix0, iy0, ix1, iy1 = self.ox, self.oy, self.ox + W * z, self.oy + H * z
        c.create_rectangle(ix0 + 5, iy0 + 6, ix1 + 5, iy1 + 6, fill="#08090b", outline="", tags="view")
        x0 = max(0, int(math.floor(-self.ox / z)))
        y0 = max(0, int(math.floor(-self.oy / z)))
        x1 = min(W, int(math.ceil((vw - self.ox) / z)))
        y1 = min(H, int(math.ceil((vh - self.oy) / z)))
        if x1 > x0 and y1 > y0:
            tile = self.img.crop((x0, y0, x1, y1))
            tw, th = max(1, round((x1 - x0) * z)), max(1, round((y1 - y0) * z))
            tile = tile.resize((tw, th), NEAREST if z >= 1 else BILINEAR)
            px, py = round(self.ox + x0 * z), round(self.oy + y0 * z)
            if self.transparent or tile.getchannel("A").getextrema()[0] < 255:
                bg = self.checker_bg(vw, vh).crop((0, 0, tw, th)) if tw <= vw and th <= vh else Image.new("RGB", (tw, th), (180, 180, 185))
                bg = bg.copy()
                bg.paste(tile, (0, 0), tile)
                tile = bg
            else:
                tile = tile.convert("RGB")
            self.photo = ImageTk.PhotoImage(tile)
            c.create_image(px, py, image=self.photo, anchor="nw", tags="view")
        c.create_rectangle(ix0, iy0, ix1, iy1, outline="#3a3f50", tags="overlay")
        # siatka pikseli
        if self.show_grid.get() and z >= 8:
            gx0, gx1 = max(ix0, 0), min(ix1, vw)
            gy0, gy1 = max(iy0, 0), min(iy1, vh)
            for x in range(x0, x1 + 1):
                vx = self.ox + x * z
                c.create_line(vx, gy0, vx, gy1, fill="#5c6277", tags="overlay")
            for y in range(y0, y1 + 1):
                vy = self.oy + y * z
                c.create_line(gx0, vy, gx1, vy, fill="#5c6277", tags="overlay")
        # zaznaczenie
        if self.sel_rect:
            a, b, cc, dd = self.sel_rect
            va, vb = self.ox + a * z, self.oy + b * z
            vc, vd = self.ox + cc * z, self.oy + dd * z
            c.create_rectangle(va, vb, vc, vd, outline="#000000", tags="overlay")
            c.create_rectangle(va, vb, vc, vd, outline="#ffffff", dash=(5, 5), tags="overlay")
        if self.guide:
            (gx, gy), (hx, hy) = self.guide
            a = (self.ox + gx * z, self.oy + gy * z)
            b = (self.ox + hx * z, self.oy + hy * z)
            c.create_line(*a, *b, fill="#000000", width=3, tags="overlay")
            c.create_line(*a, *b, fill="#ffffff", width=1, tags="overlay")
            for p in (a, b):
                c.create_oval(p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5, fill=ACCENT, outline="#ffffff", tags="overlay")

    # ───────── zdarzenia myszy
    def on_motion(self, e):
        self.update_pos(e)
        self.update_brush_cursor(e)

    def update_pos(self, e):
        fx, fy = self.to_img(e.x, e.y)
        W, H = self.img.size
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        self.st_pos.config(text=f"{ix}, {iy} px" if 0 <= ix < W and 0 <= iy < H else "")

    def update_brush_cursor(self, e):
        c = self.canvas
        c.delete("cursor")
        if self.space_down or self.tool not in FREEHAND:
            return
        r = self.size * self.zoom / 2
        if r >= 3:
            c.create_oval(e.x - r - 1, e.y - r - 1, e.x + r + 1, e.y + r + 1, outline="#000000", tags="cursor")
            c.create_oval(e.x - r, e.y - r, e.x + r, e.y + r, outline="#ffffff", tags="cursor")

    def on_press(self, e, btn):
        self.canvas.focus_set()
        self.pressed_btn = btn
        if self.space_down or self.tool == "hand" or btn == 2:
            self.panning = True
            self.pan_start = (e.x, e.y, self.ox, self.oy)
            self.canvas.config(cursor="fleur")
            return
        fx, fy = self.to_img(e.x, e.y)
        t = self.tool
        if t in FREEHAND:
            self.start_freehand(fx, fy, btn)
        elif t in SHAPES:
            self.start_shape(fx, fy, btn)
        elif t == "bucket":
            self.do_fill(fx, fy, btn)
        elif t == "picker":
            self.do_pick(fx, fy, btn)
        elif t == "text":
            self.do_text(fx, fy, btn)
        elif t == "zoom":
            self.set_zoom(self.zoom * (1.5 if btn == 1 else 1 / 1.5), e.x, e.y)
        elif t == "select":
            self.sel_press(fx, fy)
        elif t == "gradient":
            self.shape_start = (fx, fy)
            self.guide = ((fx, fy), (fx, fy))

    def on_drag(self, e):
        self.update_pos(e)
        if self.panning:
            sx, sy, ox, oy = self.pan_start
            self.ox, self.oy = ox + (e.x - sx), oy + (e.y - sy)
            self.fix_view()
            self.request_refresh()
            return
        fx, fy = self.to_img(e.x, e.y)
        t = self.tool
        if t in FREEHAND and self.stroke_active:
            self.drag_freehand(fx, fy)
            self.update_brush_cursor(e)
        elif t in SHAPES and self.shape_start:
            self.drag_shape(fx, fy, bool(e.state & 0x1))
        elif t == "picker":
            self.do_pick(fx, fy, self.pressed_btn)
        elif t == "select":
            self.sel_drag(fx, fy)
        elif t == "gradient" and self.shape_start:
            self.guide = (self.shape_start, (fx, fy))
            self.request_refresh()

    def on_release(self, e):
        if self.panning:
            self.panning = False
            self.apply_cursor()
            return
        fx, fy = self.to_img(e.x, e.y)
        t = self.tool
        if t in FREEHAND and self.stroke_active:
            self.stop_stroke()
        elif t in SHAPES and self.shape_start:
            self.finish_shape(fx, fy, bool(e.state & 0x1))
        elif t == "select":
            self.sel_release(fx, fy)
        elif t == "gradient" and self.shape_start:
            self.finish_gradient(fx, fy)

    # ───────── symetria
    def sym_points(self, x, y):
        W, H = self.img.size
        pts = [(x, y)]
        if self.sym_mode in (1, 3):
            pts.append((W - x, y))
        if self.sym_mode in (2, 3):
            pts.append((x, H - y))
        if self.sym_mode == 3:
            pts.append((W - x, H - y))
        return pts

    # ───────── pędzle (rysowanie odręczne)
    def start_freehand(self, fx, fy, btn):
        self.begin_edit()
        self.base = self.undo_stack[-1]
        self.mask = Image.new("L", self.img.size, 0)
        t = self.tool
        op = self.opacity / 100
        self.stroke_color = self.primary if btn == 1 else self.secondary
        self.stroke_erase = False
        if t == "eraser":
            op = 1.0
            if self.transparent:
                self.stroke_erase = True
            else:
                self.stroke_color = self.bg_color[:3]
        if t == "marker":
            op *= 0.5
        self.stroke_lut = make_lut(op)
        self.stroke_active = True
        self.dirty = None
        self.last_pts = self.sym_points(fx, fy)
        for (x, y) in self.last_pts:
            self.draw_seg(x, y, x, y)
        self.flush_stroke()
        if t == "spray":
            self.spray_pos = list(self.last_pts)
            self.spray_job = self.root.after(20, self.spray_tick)

    def drag_freehand(self, fx, fy):
        new = self.sym_points(fx, fy)
        if self.tool == "spray":
            self.spray_pos = list(new)
            return
        for i, (x, y) in enumerate(new):
            px, py = self.last_pts[i]
            self.draw_seg(px, py, x, y)
        self.last_pts = new
        self.flush_stroke()

    def stop_stroke(self):
        if not self.stroke_active:
            return
        self.stroke_active = False
        if self.spray_job:
            self.root.after_cancel(self.spray_job)
            self.spray_job = None
        self.flush_stroke()
        self.mask = None
        self.base = None

    def mark(self, x0, y0, x1, y1):
        if self.dirty is None:
            self.dirty = [x0, y0, x1, y1]
        else:
            d = self.dirty
            d[0], d[1], d[2], d[3] = min(d[0], x0), min(d[1], y0), max(d[2], x1), max(d[3], y1)

    def flush_stroke(self):
        if self.dirty and self.mask is not None:
            self.commit_region(self.dirty)
            self.dirty = None
            self.request_refresh()

    def commit_region(self, box):
        W, H = self.img.size
        x0, y0 = clamp(int(box[0]), 0, W), clamp(int(box[1]), 0, H)
        x1, y1 = clamp(int(box[2]) + 1, 0, W), clamp(int(box[3]) + 1, 0, H)
        if x1 <= x0 or y1 <= y0:
            return
        reg = (x0, y0, x1, y1)
        base_c = self.base.crop(reg)
        m = self.mask.crop(reg).point(self.stroke_lut)
        if self.stroke_erase:
            a = ImageChops.multiply(base_c.getchannel("A"), ImageChops.invert(m))
            res = base_c.copy()
            res.putalpha(a)
        else:
            ov = Image.new("RGBA", m.size, tuple(self.stroke_color[:3]) + (0,))
            ov.putalpha(m)
            res = Image.alpha_composite(base_c, ov)
        self.img.paste(res, (x0, y0))

    def get_stamp(self, kind, d):
        key = (kind, d)
        st = self.stamp_cache.get(key)
        if st is None:
            if kind in ("brush", "eraser"):
                st = radial_stamp(d, 0.82)
            elif kind == "soft":
                st = radial_stamp(d, 0.0, 0.35)
            elif kind == "marker":
                st = Image.new("L", (d, max(1, int(round(d * 0.35)))), 255)
            else:  # calligraphy
                S = 4
                big = Image.new("L", (d * S, d * S), 0)
                ImageDraw.Draw(big).line([(d * S * 0.08, d * S * 0.92), (d * S * 0.92, d * S * 0.08)],
                                         fill=255, width=max(S, int(d * S * 0.2)))
                st = big.resize((d, d), BOX)
            if len(self.stamp_cache) > 200:
                self.stamp_cache.clear()
            self.stamp_cache[key] = st
        return st

    def draw_seg(self, x0, y0, x1, y1):
        t = self.tool
        d = max(1, int(round(self.size)))
        if t == "spray":
            return
        if t == "pencil":
            dr = ImageDraw.Draw(self.mask)
            a = (math.floor(x0), math.floor(y0))
            b = (math.floor(x1), math.floor(y1))
            if d == 1:
                dr.line([a, b], fill=255)
            else:
                dr.line([a, b], fill=255, width=d)
                r = (d - 1) / 2
                for p in (a, b):
                    dr.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
            pad = d + 2
            self.mark(min(a[0], b[0]) - pad, min(a[1], b[1]) - pad, max(a[0], b[0]) + pad, max(a[1], b[1]) + pad)
            return
        st = self.get_stamp(t, d)
        spacing = {"brush": 0.12, "eraser": 0.12, "soft": 0.08}.get(t, 0.0)
        spacing = max(1.0, d * spacing) if spacing else 1.0
        dist = math.hypot(x1 - x0, y1 - y0)
        if dist < 1e-6:
            pts = [(x1, y1)]
        else:
            n = max(1, int(dist / spacing))
            pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
        w, h = st.size
        for (px, py) in pts:
            ox, oy = int(round(px - w / 2)), int(round(py - h / 2))
            self.mask.paste(255, (ox, oy), st)
            self.mark(ox, oy, ox + w, oy + h)

    def spray_tick(self):
        if not self.stroke_active or self.tool != "spray":
            return
        dr = ImageDraw.Draw(self.mask)
        r = max(1.0, self.size / 2)
        count = int(r * r * 0.1) + 4
        ds = 1 + self.size // 60
        for (cx, cy) in self.spray_pos:
            for _ in range(count):
                a = random.random() * 2 * math.pi
                rad = r * math.sqrt(random.random())
                px, py = cx + rad * math.cos(a), cy + rad * math.sin(a)
                if ds == 1:
                    dr.point((px, py), fill=255)
                else:
                    dr.ellipse((px, py, px + ds, py + ds), fill=255)
            self.mark(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2)
        self.flush_stroke()
        self.spray_job = self.root.after(25, self.spray_tick)

    # ───────── kształty
    def start_shape(self, fx, fy, btn):
        self.begin_edit()
        self.base = self.undo_stack[-1]
        self.shape_start = (fx, fy)
        self.shape_moved = False

    @staticmethod
    def constrain(kind, p0, p1):
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        if kind in ("line", "arrow"):
            ang = round(math.atan2(dy, dx) / (math.pi / 4)) * (math.pi / 4)
            ln = math.hypot(dx, dy)
            return (p0[0] + ln * math.cos(ang), p0[1] + ln * math.sin(ang))
        s = max(abs(dx), abs(dy))
        return (p0[0] + (s if dx >= 0 else -s), p0[1] + (s if dy >= 0 else -s))

    def render_shape(self, p1, shift):
        p0 = self.shape_start
        kind = self.tool
        if shift:
            p1 = self.constrain(kind, p0, p1)
        btn = self.pressed_btn
        c_out, c_alt = (self.primary, self.secondary) if btn != 3 else (self.secondary, self.primary)
        mode = 0 if kind in ("line", "arrow") else self.fill_mode
        lut = make_lut(self.opacity / 100)
        img = self.base.copy()
        masks = build_shape_masks(kind, p0, p1, self.size, mode in (1, 2), mode in (0, 1), img.size)
        if masks:
            off = masks["off"]
            if mode == 1:
                paste_layer(img, masks["fill"], off, c_alt, lut)
                paste_layer(img, masks["outline"], off, c_out, lut)
            elif mode == 2:
                paste_layer(img, masks["fill"], off, c_out, lut)
            else:
                paste_layer(img, masks["outline"], off, c_out, lut)
        self.img = img
        self.request_refresh()

    def drag_shape(self, fx, fy, shift):
        sx, sy = self.shape_start
        if not self.shape_moved and math.hypot(fx - sx, fy - sy) * self.zoom < 2:
            return
        self.shape_moved = True
        self.render_shape((fx, fy), shift)

    def finish_shape(self, fx, fy, shift):
        if self.shape_moved:
            self.render_shape((fx, fy), shift)
        else:
            self.cancel_edit()
        self.shape_start = None
        self.base = None

    # ───────── wiadro, pipeta, gradient, tekst
    def do_fill(self, fx, fy, btn):
        x, y = int(math.floor(fx)), int(math.floor(fy))
        W, H = self.img.size
        if not (0 <= x < W and 0 <= y < H):
            return
        color = tuple(self.primary if btn == 1 else self.secondary) + (255,)
        self.begin_edit()
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            work = self.img.copy()
            ImageDraw.floodfill(work, (x, y), color, thresh=int(self.tol * 10.2))
            if self.opacity < 100:
                work = Image.blend(self.img, work, self.opacity / 100)
            changed = ImageChops.difference(work, self.img).getbbox()
        finally:
            self.root.config(cursor="")
            self.apply_cursor()
        if changed:
            self.img = work
            self.request_refresh()
        else:
            self.cancel_edit()

    def do_pick(self, fx, fy, btn):
        x, y = int(math.floor(fx)), int(math.floor(fy))
        W, H = self.img.size
        if 0 <= x < W and 0 <= y < H:
            r, g, b, a = self.img.getpixel((x, y))
            if a < 255:
                r, g, b = [int((v * a + 255 * (255 - a)) / 255) for v in (r, g, b)]
            (self.set_primary if btn == 1 else self.set_secondary)((r, g, b), remember=False)

    def finish_gradient(self, fx, fy):
        p0, p1 = self.shape_start, (fx, fy)
        self.shape_start = None
        self.guide = None
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * self.zoom < 3:
            self.request_refresh()
            return
        btn = self.pressed_btn
        c1, c2 = (self.primary, self.secondary) if btn != 3 else (self.secondary, self.primary)
        self.begin_edit()
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            size = self.img.size
            g = make_gradient_mask(size, p0, p1, self.grad_kind == 1)
            layer = Image.composite(Image.new("RGBA", size, tuple(c2) + (255,)),
                                    Image.new("RGBA", size, tuple(c1) + (255,)), g)
            layer.putalpha(Image.new("L", size, int(255 * self.opacity / 100)))
            self.img = Image.alpha_composite(self.img, layer)
        finally:
            self.root.config(cursor="")
            self.apply_cursor()
        self.request_refresh()

    def do_text(self, fx, fy, btn):
        res = TextDialog(self.root, self.text_opts).show()
        if not res:
            return
        self.text_opts = res
        self.begin_edit()
        font = get_font(res["family"], res["size"], res["bold"], res["italic"])
        mask = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(mask).multiline_text((int(fx), int(fy)), res["text"], font=font, fill=255,
                                            spacing=int(res["size"] * 0.2))
        color = self.primary if btn == 1 else self.secondary
        paste_layer(self.img, mask, (0, 0), color, make_lut(self.opacity / 100))
        self.request_refresh()

    # ───────── zaznaczenie
    @staticmethod
    def in_rect(x, y, r):
        return r[0] <= x < r[2] and r[1] <= y < r[3]

    def sel_press(self, fx, fy):
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        if self.sel_rect and self.in_rect(ix, iy, self.sel_rect):
            self.sel_mode = "move"
            self.sel_off = (ix - self.sel_rect[0], iy - self.sel_rect[1])
        else:
            self.commit_selection()
            W, H = self.img.size
            self.sel_mode = "new"
            self.sel_start = (clamp(ix, 0, W), clamp(iy, 0, H))

    def sel_drag(self, fx, fy):
        ix, iy = int(round(fx)), int(round(fy))
        W, H = self.img.size
        if self.sel_mode == "new":
            sx, sy = self.sel_start
            ex, ey = clamp(ix, 0, W), clamp(iy, 0, H)
            self.sel_rect = (min(sx, ex), min(sy, ey), max(sx, ex), max(sy, ey))
            self.update_size_label(f"{self.sel_rect[2] - self.sel_rect[0]} × {self.sel_rect[3] - self.sel_rect[1]} px")
            self.request_refresh()
        elif self.sel_mode == "move" and self.sel_rect:
            if self.sel_img is None:
                self.lift_selection()
            ix, iy = int(math.floor(fx)), int(math.floor(fy))
            self.render_selection((ix - self.sel_off[0], iy - self.sel_off[1]))

    def sel_release(self, fx, fy):
        if self.sel_mode == "new" and self.sel_rect:
            r = self.sel_rect
            if r[2] - r[0] < 2 or r[3] - r[1] < 2:
                self.sel_rect = None
                self.update_size_label()
                self.request_refresh()
        self.sel_mode = None

    def lift_selection(self):
        self.push_undo()
        self.sel_img = self.img.crop(self.sel_rect)
        self.sel_base = self.img.copy()
        self.sel_base.paste(self.erase_fill(), self.sel_rect)

    def render_selection(self, pos):
        img = self.sel_base.copy()
        img.paste(self.sel_img, pos, self.sel_img)
        self.img = img
        w, h = self.sel_img.size
        self.sel_rect = (pos[0], pos[1], pos[0] + w, pos[1] + h)
        self.request_refresh()

    def commit_selection(self):
        if self.sel_rect is None and self.sel_img is None:
            return
        self.sel_img = self.sel_base = self.sel_rect = None
        self.sel_mode = None
        self.update_size_label()
        self.request_refresh()

    def select_all(self):
        self.commit_selection()
        self.set_tool("select")
        W, H = self.img.size
        self.sel_rect = (0, 0, W, H)
        self.request_refresh()

    def delete_selection(self):
        if not self.sel_rect:
            return
        if self.sel_img is not None:
            self.img = self.sel_base
        else:
            self.push_undo()
            self.img.paste(self.erase_fill(), self.sel_rect)
        self.sel_img = self.sel_base = self.sel_rect = None
        self.update_size_label()
        self.request_refresh()

    def copy(self):
        if self.sel_img is not None:
            self.clipboard = self.sel_img.copy()
        elif self.sel_rect:
            self.clipboard = self.img.crop(self.sel_rect)
        else:
            self.flash("Najpierw zaznacz fragment obrazu narzędziem Zaznaczenie (S).")
            return False
        self.flash("Skopiowano zaznaczenie.")
        return True

    def cut(self):
        if self.copy():
            self.delete_selection()

    def paste(self):
        clip = self.clipboard
        if clip is None and ImageGrab is not None:
            try:
                g = ImageGrab.grabclipboard()
                if isinstance(g, Image.Image):
                    clip = g.convert("RGBA")
            except Exception:
                clip = None
        if clip is None:
            self.flash("Schowek jest pusty.")
            return
        self.commit_selection()
        self.set_tool("select")
        self.push_undo()
        vw, vh = self.vsize()
        x0 = max(0, int(-self.ox / self.zoom)) + 5
        y0 = max(0, int(-self.oy / self.zoom)) + 5
        self.sel_img = clip.convert("RGBA")
        self.sel_base = self.img.copy()
        w, h = self.sel_img.size
        self.sel_rect = (x0, y0, x0 + w, y0 + h)
        self.render_selection((x0, y0))

    # ───────── operacje na obrazie
    def clear_canvas(self):
        self.begin_edit()
        self.img = Image.new("RGBA", self.img.size, self.erase_fill())
        self.request_refresh()

    def transform(self, method):
        self.begin_edit()
        self.img = self.img.transpose(method)
        self.after_image_change(refit=True)

    def cmd_resize(self):
        W, H = self.img.size
        res = ResizeDialog(self.root, W, H).show()
        if not res:
            return
        w, h, mode = res
        self.begin_edit()
        if mode == "scale":
            self.img = self.img.resize((w, h), LANCZOS)
        else:
            new = Image.new("RGBA", (w, h), self.erase_fill())
            new.paste(self.img, (0, 0))
            self.img = new
        self.after_image_change(refit=True)

    def crop_to_selection(self):
        if not self.sel_rect:
            self.flash("Najpierw zaznacz obszar do przycięcia (narzędzie Zaznaczenie).")
            return
        W, H = self.img.size
        r = self.sel_rect
        if self.sel_img is not None:
            self.commit_selection()
        rect = (clamp(r[0], 0, W), clamp(r[1], 0, H), clamp(r[2], 0, W), clamp(r[3], 0, H))
        if rect[2] - rect[0] < 1 or rect[3] - rect[1] < 1:
            return
        self.commit_selection()
        self.push_undo()
        self.img = self.img.crop(rect)
        self.after_image_change(refit=True)

    def apply_filter(self, fn):
        if self.sel_img is not None:
            self.commit_selection()
        rect = self.sel_rect
        self.push_undo()
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            region = self.img.crop(rect) if rect else self.img
            rgb = region.convert("RGB")
            out = fn(rgb).convert("RGB")
            out.putalpha(region.getchannel("A"))
            if rect:
                self.img.paste(out, (rect[0], rect[1]))
            else:
                self.img = out
        finally:
            self.root.config(cursor="")
            self.apply_cursor()
        self.request_refresh()

    def f_invert(self): self.apply_filter(ImageOps.invert)
    def f_gray(self): self.apply_filter(lambda im: im.convert("L").convert("RGB"))
    def f_sepia(self): self.apply_filter(lambda im: ImageOps.colorize(im.convert("L"), "#24150a", "#ffeacc", "#a07c55"))
    def f_blur(self): self.apply_filter(lambda im: im.filter(ImageFilter.GaussianBlur(2)))
    def f_blur_strong(self): self.apply_filter(lambda im: im.filter(ImageFilter.GaussianBlur(8)))
    def f_sharpen(self): self.apply_filter(lambda im: im.filter(ImageFilter.UnsharpMask(radius=2, percent=180, threshold=2)))
    def f_edges(self): self.apply_filter(lambda im: ImageOps.invert(im.filter(ImageFilter.FIND_EDGES)))
    def f_emboss(self): self.apply_filter(lambda im: im.filter(ImageFilter.EMBOSS))
    def f_poster(self): self.apply_filter(lambda im: ImageOps.posterize(im, 3))

    def f_pixel(self):
        def px(im):
            w, h = im.size
            f = max(2, min(w, h) // 40)
            return im.resize((max(1, w // f), max(1, h // f)), BOX).resize((w, h), NEAREST)
        self.apply_filter(px)

    def f_enh(self, cls, factor):
        self.apply_filter(lambda im: cls(im).enhance(factor))

    # ───────── pomoc
    def show_help(self):
        txt = ("NARZĘDZIA (klawisze)\n"
               "P ołówek • B pędzel • U pędzel miękki • M zakreślacz • C kaligrafia • A spray • E gumka\n"
               "G wiadro • D gradient • I pipeta • T tekst • S zaznaczenie • Z lupa • H przesuwanie\n"
               "L linia • W strzałka • R prostokąt • Q zaokrąglony prostokąt • O elipsa\n"
               "3 trójkąt • 4 romb • 5 pięciokąt • 6 sześciokąt • 7 gwiazda • 8 serce\n\n"
               "MYSZ\n"
               "LPM – kolor 1 • PPM – kolor 2 • kółko – powiększenie • spacja/środkowy przycisk + ruch – przesuwanie widoku\n"
               "Shift przy kształtach – proporcje (kwadrat, koło, kąty co 45°)\n\n"
               "SKRÓTY\n"
               "Ctrl+N nowy • Ctrl+O otwórz • Ctrl+S zapisz • Ctrl+Shift+S zapisz jako\n"
               "Ctrl+Z cofnij • Ctrl+Y ponów • Ctrl+X/C/V wytnij/kopiuj/wklej • Ctrl+A zaznacz wszystko • Del usuń zaznaczenie\n"
               "Ctrl+R zmień rozmiar • Ctrl+0 dopasuj • Ctrl+1 100% • Ctrl +/− zoom\n"
               "[  ]  zmniejsz/zwiększ rozmiar pędzla • X zamień kolory\n\n"
               "Zapis: .png  .jpg  .jpeg  .ico (ikona wielorozdzielcza 16–256 px)")
        messagebox.showinfo("Skróty klawiszowe", txt, parent=self.root)

    def show_about(self):
        messagebox.showinfo(f"O programie {APP}",
                            f"{APP} {VERSION}\nNowoczesny program do rysowania.\n\nNapisany w Pythonie (Tkinter + Pillow).\n"
                            "Formaty zapisu: PNG, JPG, JPEG, ICO.", parent=self.root)


def main():
    global SCALE, FF
    if sys.platform.startswith("win"):
        try:
            import ctypes
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    root = tk.Tk()
    try:
        SCALE = max(1.0, root.winfo_fpixels("1i") / 96.0)
    except Exception:
        SCALE = 1.0
    if sys.platform.startswith("win"):
        FF = "Segoe UI"
    elif sys.platform == "darwin":
        FF = "Helvetica Neue"
    else:
        fam = set(tkfont.families())
        FF = next((f for f in ("Inter", "Ubuntu", "Noto Sans", "DejaVu Sans", "Cantarell") if f in fam),
                  tkfont.nametofont("TkDefaultFont").actual("family"))
    Paintix(root, sys.argv[1] if len(sys.argv) > 1 else None)
    root.mainloop()


if __name__ == "__main__":
    main()
