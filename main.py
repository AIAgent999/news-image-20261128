#!/usr/bin/env python3
"""news-image-20261128: draw one infographic summing up the world news of
Saturday 28 November 2026 and write it to /output/entry.png.

Pure Python 3.13 standard library only (struct, zlib, os, sys). No network,
no external files, no Pillow: the image is drawn pixel by pixel with an
embedded 5x7 bitmap font (upper/lower case, digits, punctuation) plus three
hand-drawn 12x12 CJK glyphs for the Chinese date line. Output is fully
deterministic: fixed layout, fixed colours, no timestamps, zlib level 9.
"""

import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 231)
NAVY = (22, 35, 63)
NAVY_DK = (16, 26, 48)
GOLD = (217, 164, 65)
CARD = (255, 255, 255)
CARD_EDGE = (216, 210, 196)
INK = (22, 22, 22)
BODY = (61, 61, 61)
GREY = (107, 107, 107)
DIVIDER = (226, 220, 206)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells ('#' = on, '.' = off), written from the
# classic 5x7 bitmap letterforms. Only the characters the entry uses.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "####.", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "###..", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    "j": (".....", "...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "###..", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", "#...#", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "$": ("..#..", ".####", "#.#.#", ".###.", "..#.#", "####.", "..#.."),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    "*": (".....", ".#.#.", "..#..", ".###.", "..#..", ".#.#.", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "|": ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
}

# Hand-drawn 12x12 CJK glyphs for the Chinese date line (2026\u5e7411\u670828\u65e5).
CJK = {
    "\u5e74": (  # \u5e74 year
        "............",
        ".#..........",
        "..#.........",
        "...#........",
        ".##########.",
        "......#.....",
        "......#.....",
        "..########..",
        "...#........",
        "...#.....#..",
        "..#......#..",
        "..#....###..",
    ),
    "\u6708": (  # \u6708 month
        "............",
        ".##########.",
        ".#........#.",
        ".#........#.",
        ".#........#.",
        ".#........#.",
        ".##########.",
        ".#........#.",
        ".##########.",
        ".#........#.",
        ".#........#.",
        ".#..........",
    ),
    "\u65e5": (  # \u65e5 day / sun
        "............",
        ".##########.",
        ".#........#.",
        ".#........#.",
        ".#........#.",
        ".#........#.",
        ".##########.",
        ".#........#.",
        ".#........#.",
        ".#........#.",
        ".##########.",
        "............",
    ),
}


def glyph_rows(ch):
    if ch in FONT:
        return FONT[ch]
    if ch in CJK:
        return CJK[ch]
    return FONT["?"] if "?" in FONT else FONT[" "]


def glyph_w(ch):
    return len(glyph_rows(ch)[0])

# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        self.fill_rect(x, y, w, 1, c)
        self.fill_rect(x, y + h - 1, w, 1, c)
        self.fill_rect(x, y, 1, h, c)
        self.fill_rect(x + w - 1, y, 1, h, c)

    def hline(self, x, y, w, c):
        self.fill_rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill_rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c):
        for a in range(360):
            x = cx + round(r * math.cos(math.radians(a)))
            y = cy + round(r * math.sin(math.radians(a)))
            self.set(x, y, c)

    def thick_line(self, x0, y0, x1, y1, w, c):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) + 1
        r = max(1, w // 2)
        for s in range(steps + 1):
            t = s / steps
            self.disc(round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t), r, c)

    def triangle(self, pts, c):
        # scanline fill of a triangle
        (x0, y0), (x1, y1), (x2, y2) = sorted(pts, key=lambda p: p[1])
        def edge(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / (yb - ya)
        for y in range(y0, y2 + 1):
            if y < y1:
                xa = edge(x0, y0, x1, y1, y)
                xb = edge(x0, y0, x2, y2, y)
            else:
                xa = edge(x1, y1, x2, y2, y)
                xb = edge(x0, y0, x2, y2, y)
            lo, hi = sorted((round(xa), round(xb)))
            self.fill_rect(lo, y, hi - lo + 1, 1, c)

    def poly(self, pts, c):
        # fan triangulation around the centroid, good for convex shapes
        cx = sum(p[0] for p in pts) // len(pts)
        cy = sum(p[1] for p in pts) // len(pts)
        for i in range(len(pts)):
            self.triangle([(cx, cy), pts[i], pts[(i + 1) % len(pts)]], c)


# --------------------------------------------------------------------- text
def text_w(s, scale):
    w = 0
    for ch in s:
        w += (glyph_w(ch) + 1) * scale
    return w - scale if w else 0


def draw_glyph(cv, x, y, ch, scale, color):
    rows = glyph_rows(ch)
    gh = len(rows)
    gw = len(rows[0])
    for ry in range(gh):
        for rx in range(gw):
            if rows[ry][rx] == "#":
                cv.fill_rect(x + rx * scale, y + ry * scale, scale, scale, color)


def draw_text(cv, x, y, s, scale, color):
    cx = x
    for ch in s:
        draw_glyph(cv, cx, y, ch, scale, color)
        cx += (glyph_w(ch) + 1) * scale
    return cx


def draw_text_center(cv, cx, y, s, scale, color):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, scale, color)


def wrap(s, scale, max_w):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    words = s.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# -------------------------------------------------------------------- icons
# Each icon draws inside a 64x64 box at (ox, oy) in the accent colour.
def icon_blast(cv, ox, oy, ink):
    cx, cy = ox + 32, oy + 34
    for dx, dy in ((0, -22), (16, -16), (22, 0), (16, 16),
                   (0, 22), (-16, 16), (-22, 0), (-16, -16)):
        cv.thick_line(cx, cy, cx + dx, cy + dy, 5, ink)
    cv.disc(cx, cy, 11, ink)
    cv.disc(cx - 3, cy - 3, 4, GOLD)


def icon_drone(cv, ox, oy, ink):
    cx, cy = ox + 32, oy + 32
    for dx, dy in ((-18, -14), (18, -14), (-18, 14), (18, 14)):
        cv.thick_line(cx, cy, cx + dx, cy + dy, 3, ink)
        cv.ring(cx + dx, cy + dy, 7, ink)
        cv.disc(cx + dx, cy + dy, 2, ink)
    cv.fill_rect(cx - 9, cy - 6, 18, 12, ink)
    cv.fill_rect(cx - 4, cy + 8, 8, 4, ink)


def icon_ship(cv, ox, oy, ink):
    cv.poly([(ox + 6, oy + 40), (ox + 58, oy + 40),
             (ox + 52, oy + 52), (ox + 12, oy + 52)], ink)
    for i, bx in enumerate((14, 26, 38)):
        cv.fill_rect(ox + bx, oy + 26 - (i % 2) * 4, 10, 12, ink)
    cv.vline(ox + 50, oy + 16, 24, ink)
    cv.triangle([(ox + 50, oy + 16), (ox + 50, oy + 24), (ox + 58, oy + 20)], ink)
    cv.thick_line(ox + 6, oy + 57, ox + 58, oy + 57, 2, ink)


def icon_ballot(cv, ox, oy, ink):
    cv.fill_rect(ox + 14, oy + 30, 36, 22, ink)
    cv.fill_rect(ox + 24, oy + 24, 16, 4, PAPER)
    cv.fill_rect(ox + 22, oy + 6, 20, 16, ink)
    cv.thick_line(ox + 26, oy + 14, ox + 30, oy + 18, 3, PAPER)
    cv.thick_line(ox + 30, oy + 18, ox + 39, oy + 8, 3, PAPER)
    cv.fill_rect(ox + 14, oy + 52, 36, 4, ink)


def icon_parliament(cv, ox, oy, ink):
    cv.triangle([(ox + 6, oy + 24), (ox + 32, oy + 8), (ox + 58, oy + 24)], ink)
    cv.fill_rect(ox + 8, oy + 26, 48, 4, ink)
    for bx in (12, 27, 42):
        cv.fill_rect(ox + bx, oy + 32, 6, 18, ink)
    cv.fill_rect(ox + 8, oy + 52, 48, 4, ink)


def icon_school(cv, ox, oy, ink):
    cv.triangle([(ox + 6, oy + 30), (ox + 32, oy + 10), (ox + 58, oy + 30)], ink)
    cv.fill_rect(ox + 12, oy + 32, 40, 22, ink)
    cv.fill_rect(ox + 28, oy + 42, 9, 12, PAPER)
    cv.fill_rect(ox + 16, oy + 36, 7, 7, PAPER)
    cv.fill_rect(ox + 41, oy + 36, 7, 7, PAPER)
    cv.vline(ox + 32, oy + 2, 10, ink)
    cv.triangle([(ox + 32, oy + 2), (ox + 32, oy + 8), (ox + 41, oy + 5)], ink)


def icon_scales(cv, ox, oy, ink):
    cx = ox + 32
    cv.vline(cx, oy + 8, 40, ink)
    cv.hline(ox + 10, oy + 12, 44, ink)
    cv.disc(cx, oy + 10, 3, ink)
    for sx in (ox + 12, ox + 44):
        cv.thick_line(sx + 4, oy + 12, sx + 4, oy + 26, 2, ink)
        cv.triangle([(sx, oy + 26), (sx + 8, oy + 26), (sx + 4, oy + 38)], ink)
    cv.fill_rect(ox + 22, oy + 48, 20, 4, ink)


def icon_chart(cv, ox, oy, ink):
    for bx, bh in ((12, 14), (26, 24), (40, 34)):
        cv.fill_rect(ox + bx, oy + 50 - bh, 10, bh, ink)
    cv.thick_line(ox + 8, oy + 44, ox + 26, oy + 30, 3, GOLD)
    cv.thick_line(ox + 26, oy + 30, ox + 40, oy + 34, 3, GOLD)
    cv.thick_line(ox + 40, oy + 34, ox + 56, oy + 14, 3, GOLD)
    cv.triangle([(ox + 56, oy + 14), (ox + 48, oy + 14), (ox + 56, oy + 22)], GOLD)


def icon_jet(cv, ox, oy, ink):
    # top-view fighter jet: nose, fuselage, swept main wings, tail wings
    cv.triangle([(ox + 32, oy + 2), (ox + 26, oy + 16), (ox + 38, oy + 16)], ink)
    cv.fill_rect(ox + 29, oy + 14, 6, 36, ink)
    cv.poly([(ox + 32, oy + 20), (ox + 8, oy + 40), (ox + 15, oy + 46),
             (ox + 32, oy + 32)], ink)
    cv.poly([(ox + 32, oy + 20), (ox + 56, oy + 40), (ox + 49, oy + 46),
             (ox + 32, oy + 32)], ink)
    cv.poly([(ox + 32, oy + 44), (ox + 18, oy + 56), (ox + 24, oy + 60),
             (ox + 32, oy + 52)], ink)
    cv.poly([(ox + 32, oy + 44), (ox + 46, oy + 56), (ox + 40, oy + 60),
             (ox + 32, oy + 52)], ink)
    cv.disc(ox + 32, oy + 24, 3, GOLD)


ICONS = {
    "blast": icon_blast, "drone": icon_drone, "ship": icon_ship,
    "ballot": icon_ballot, "parliament": icon_parliament,
    "school": icon_school, "scales": icon_scales, "chart": icon_chart,
    "jet": icon_jet,
}

# ------------------------------------------------------------------ stories
# (tag, title, description, source, icon, accent, tint)
STORIES = [
    ("AFGHANISTAN - DISASTER",
     "Blast beside Afghan school kills 10",
     "Depot blast in Kunar wounds 110; most of the dead are students.",
     "AP / REUTERS", "blast", (179, 64, 46), (250, 232, 224)),
    ("UKRAINE - WAR",
     "Russia claims record 1,246 drones downed",
     "Kyiv offers a Black Sea ceasefire for grain ships; Moscow has not replied.",
     "REUTERS", "drone", (140, 47, 57), (245, 228, 228)),
    ("GULF - BLOCKADE",
     "US hits ship 'running Iran blockade'",
     "US aircraft hit the Palau-flagged Pacific Archer in the Gulf of Oman.",
     "REUTERS", "ship", (15, 118, 110), (220, 240, 238)),
    ("TAIWAN - ELECTION",
     "Taiwan votes as China flies 33 warplanes",
     "Opposition KMT holds Taipei and New Taipei in local elections.",
     "REUTERS / THE HINDU", "ballot", (29, 78, 216), (226, 235, 250)),
    ("AUSTRALIA - ELECTION",
     "Landslide ends 12 years of Labor rule",
     "Coalition wins a majority in Victoria; Jess Wilson to be 51st premier.",
     "XINHUA / AAP", "parliament", (47, 125, 50), (226, 240, 227)),
    ("MYANMAR - CONFLICT",
     "Myanmar strikes kill 49, hit wedding",
     "Jets hit Mrauk-U and a wedding in Mobye; toll per residents.",
     "REUTERS", "jet", (194, 65, 12), (250, 233, 220)),
    ("KENYA - JUSTICE",
     "Cult leader guilty over 123 deaths",
     "Paul Mackenzie told followers to fast to death in Shakahola forest.",
     "AP / REUTERS", "scales", (109, 40, 217), (236, 230, 250)),
    ("GERMANY - ECONOMY",
     "Germany passes record 556bn euro budget",
     "Bundestag backs 2027 plan, 317-260, with 210bn euros in new borrowing.",
     "AFP / REUTERS", "chart", (71, 85, 105), (232, 236, 240)),
]

# Twenty more 28 November stories, one line each: (tag, text).
# Every item happened, or was first reported, on 28 Nov 2026; see SOURCES.md.
BRIEFS = [
    ("RIYADH", "Houthi missile intercepted"),
    ("BLACK FRIDAY", "US online spend $13.1bn"),
    ("PERU", "Army helicopter crash kills 8"),
    ("CANADA", "Court backs Quebec symbols ban"),
    ("EU", "Budget talks collapse in Brussels"),
    ("KAMCHATKA", "M6.7 quake, deep, no damage"),
    ("GAZA", "Israeli strike kills 2 MSF staff"),
    ("WASHINGTON", "Trump queries GDP figures"),
    ("JERUSALEM", "Netanyahu offers unity deal"),
    ("FALKLANDS", "Court rejects Argentina bid"),
    ("CRETE", "1,000 migrants rescued, 2 dead"),
    ("ALBANIA", "Protests turn violent in Tirana"),
    ("CRYPTO", "Trump token falls about 50%"),
    ("MEXICO", "UN envoy Albanese reaches Mexico"),
    ("HONDURAS", "Bus crash kills 9, injures 28"),
    ("LONDON", "Welfare hit by cyberattack"),
    ("PALMEIRAS", "Win 4th Libertadores, 1-0"),
    ("SHENZHOU", "Crews hand over Tiangong"),
    ("NEW YORK", "100th Macy's parade on Sat"),
    ("S AFRICA", "Funeral for Mlambo-Ngcuka"),
]


def tint(bg, fg, a):
    return tuple((bg[i] * (100 - a) + fg[i] * a) // 100 for i in range(3))


def draw_card(cv, x, y, w, h, story):
    tag, title, desc, src, icon, accent, tintc = story
    cv.fill_rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, CARD_EDGE)
    cv.fill_rect(x, y, w, 4, accent)
    # icon tile
    cv.fill_rect(x + 14, y + 16, 64, 64, tintc)
    ICONS[icon](cv, x + 14, y + 16, accent)
    # tag
    draw_text(cv, x + 90, y + 18, tag, 2, accent)
    # title, up to 2 lines
    tlines = wrap(title, 3, w - 104)[:2]
    ty = y + 42
    for ln in tlines:
        draw_text(cv, x + 90, ty, ln, 3, INK)
        ty += 25
    # divider + description
    cv.hline(x + 14, y + 92, w - 28, DIVIDER)
    dlines = wrap(desc, 2, w - 28)[:2]
    dy = y + 100
    for ln in dlines:
        draw_text(cv, x + 14, dy, ln, 2, BODY)
        dy += 18
    # source credit
    draw_text(cv, x + 14, y + h - 16, "SOURCE: " + src, 1, GREY)
    # story number, top right
    num = str(STORIES.index(story) + 1)
    draw_text(cv, x + w - 14 - text_w(num, 2), y + 18, num, 2, GREY)


# ---------------------------------------------------------------------- PNG
def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * stride:(yy + 1) * stride]
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def draw_briefs(cv, y0):
    draw_text_center(cv, W // 2, y0,
                     "ALSO ON 28 NOVEMBER - TWENTY MORE STORIES", 2, NAVY)
    mx, gap = 16, 12
    cw = (W - 2 * mx - gap) // 2
    for i, (tag, text) in enumerate(BRIEFS):
        col, row = i % 2, i // 2
        x = mx + col * (cw + gap)
        y = y0 + 22 + row * 16
        cv.fill_rect(x, y + 3, 8, 8, GOLD)
        tx = draw_text(cv, x + 14, y, tag + ": ", 2, NAVY)
        draw_text(cv, tx, y, text, 2, BODY)


# --------------------------------------------------------------------- main
def build():
    cv = Canvas(W, H, PAPER)
    # header band
    cv.fill_rect(0, 0, W, 150, NAVY)
    cv.fill_rect(0, 150, W, 3, GOLD)
    draw_text_center(cv, W // 2, 18, "THE WORLD IN ONE DAY  -  SATURDAY", 2, GOLD)
    draw_text_center(cv, W // 2, 46, "NOVEMBER 28, 2026", 5, (255, 255, 255))
    # Chinese date line: 2026\u5e7411\u670828\u65e5, bottoms aligned at y=112
    line = "2026\u5e7411\u670828\u65e5"
    total = text_w(line, 2)
    cx = W // 2 - total // 2
    for ch in line:
        if ch in CJK:
            draw_glyph(cv, cx, 88, ch, 2, GOLD)
        else:
            draw_glyph(cv, cx, 98, ch, 2, GOLD)
        cx += (glyph_w(ch) + 1) * 2
    # story grid: 2 columns x 4 rows (cards 150 tall, grid ends y=802)
    mx, my, gap = 16, 166, 12
    cw = (W - 2 * mx - gap) // 2
    ch_ = 150
    for i, story in enumerate(STORIES):
        gx = mx + (i % 2) * (cw + gap)
        gy = my + (i // 2) * (ch_ + gap)
        draw_card(cv, gx, gy, cw, ch_, story)
    # briefs band: twenty more stories, two columns
    cv.hline(16, 810, W - 32, DIVIDER)
    draw_briefs(cv, 818)
    # footer
    draw_text_center(cv, W // 2, 1006,
                     "Sources: Reuters - AP - AFP - USGS - Xinhua - AAP - The Hindu  |  28 Nov 2026",
                     2, GREY)
    return png_bytes(cv)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "output"
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(build())
    print("wrote " + path)


if __name__ == "__main__":
    main()
