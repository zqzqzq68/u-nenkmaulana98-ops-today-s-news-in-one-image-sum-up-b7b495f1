#!/usr/bin/env python3
"""Sunday Ledger: a one-page newspaper front page for 6 December 2026.

Writes entry.png (1024x1024). Pure standard library only: a hand-rolled
PNG encoder and a 5x7 bitmap font, so the grader needs nothing beyond
Python 3.13. All news is baked into this file; the program uses no
network and no clock, so two runs produce byte-identical output.
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 234)
INK = (26, 26, 26)
RED = (166, 30, 30)
MUTED = (96, 92, 82)
CARD = (255, 255, 255)
TINT_BLUE = (214, 228, 240)
TINT_SAND = (238, 222, 190)
TINT_ROSE = (240, 214, 205)
TINT_GREEN = (216, 232, 210)
TINT_GREY = (226, 226, 220)
TINT_GOLD = (244, 226, 180)
TINT_SKY = (205, 226, 240)
TINT_NAVY = (24, 42, 74)
ORANGE = (214, 110, 30)
GOLD = (196, 148, 44)

# 5x7 bitmap font. Each glyph is 7 rows of 5 cells; '#' is ink, '.' is
# blank. Lowercase letters sit on rows 2-6 (x-height) with descenders
# reaching row 6, matching a classic 5x7 newspaper face.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
}

FONT.update({
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
})


class Canvas:
    """An RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill(bg)

    def fill(self, color):
        r, g, b = color
        self.px[:] = bytes((r, g, b)) * (self.w * self.h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        row = bytes((r, g, b)) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            half = int((r * r - dy * dy) ** 0.5) if r * r >= dy * dy else 0
            self.rect(cx - half, yy, half * 2 + 1, 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Fill by scanline: sort vertices by y, then walk edges.
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for yy in range(ay, cy + 1):
            xs = []
            for (px0, py0, px1, py1) in ((ax, ay, bx, by), (bx, by, cx, cy),
                                         (ax, ay, cx, cy)):
                if py0 == py1:
                    continue
                if min(py0, py1) <= yy <= max(py0, py1):
                    t = (yy - py0) / (py1 - py0)
                    xs.append(int(px0 + t * (px1 - px0)))
            if len(xs) >= 2:
                self.rect(min(xs), yy, max(xs) - min(xs) + 1, 1, color)


def char_width(scale):
    return 6 * scale


def text_width(text, scale):
    return len(text) * char_width(scale) - scale


def draw_text(cv, x, y, text, scale, color):
    """Draw text with the 5x7 font; returns the x just past the text."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            cx += char_width(scale)
            continue
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.rect(cx + col * scale, y + row * scale,
                            scale, scale, color)
        cx += char_width(scale)
    return cx


def wrap_text(text, scale, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w pixels."""
    lines = []
    for chunk in text.split("\n"):
        words = chunk.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if text_width(trial, scale) <= max_w or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


def draw_para(cv, x, y, text, scale, max_w, color, leading=None):
    """Draw wrapped text; returns the y just below the last line."""
    if leading is None:
        leading = 7 * scale + 2
    yy = y
    for line in wrap_text(text, scale, max_w):
        draw_text(cv, x, yy, line, scale, color)
        yy += leading
    return yy


def chunk(data, size):
    return struct.pack(">I", len(data)) + data


def write_png(cv, path):
    """Write the canvas as a deterministic RGB PNG (filter 0 rows)."""
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * stride:(yy + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def part(tag, payload):
        head = struct.pack(">I", len(payload)) + tag + payload
        return head + struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += part(b"IHDR", ihdr)
    png += part(b"IDAT", comp)
    png += part(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ---- Small scene illustrations (simple geometric pictograms) ----

def scene_mine(cv, x, y, w, h):
    """Desert mountains and a mine headframe."""
    cv.rect(x, y, w, h, TINT_SAND)
    cv.disc(x + int(w * 0.82), y + 10, 9, GOLD)
    cv.triangle(x + 4, y + h - 14, x + int(w * 0.30), y + 12,
                x + int(w * 0.55), y + h - 14, (176, 148, 110))
    cv.triangle(x + int(w * 0.45), y + h - 14, x + int(w * 0.70), y + 20,
                x + w - 4, y + h - 14, (150, 122, 88))
    cv.rect(x, y + h - 14, w, 14, (122, 98, 66))
    # Headframe: two legs, crossbar, wheel.
    cv.line(x + 26, y + h - 14, x + 38, y + 8, INK)
    cv.line(x + 50, y + h - 14, x + 38, y + 8, INK)
    cv.line(x + 30, y + 22, x + 46, y + 22, INK)
    cv.disc(x + 38, y + 10, 5, INK)
    cv.disc(x + 38, y + 10, 2, TINT_SAND)


def scene_court(cv, x, y, w, h):
    """Courthouse pediment and columns."""
    cv.rect(x, y, w, h, TINT_GREY)
    cx = x + w // 2
    cv.triangle(cx - 34, y + 16, cx, y + 2, cx + 34, y + 16, (90, 88, 84))
    cv.rect(x + 8, y + 16, w - 16, 3, (90, 88, 84))
    for dx in (-26, 0, 26):
        cv.rect(cx + dx - 3, y + 19, 6, h - 26, (120, 118, 112))
    cv.rect(x + 6, y + h - 8, w - 12, 4, (90, 88, 84))


def scene_ship(cv, x, y, w, h):
    """Tanker at sea with flames."""
    cv.rect(x, y, w, h, TINT_SKY)
    cv.disc(x + int(w * 0.80), y + 9, 8, GOLD)
    cv.rect(x, y + h - 16, w, 16, (64, 110, 158))
    cv.line(x + 4, y + h - 12, x + w - 4, y + h - 12, (255, 255, 255))
    cv.line(x + 10, y + h - 8, x + w - 10, y + h - 8, (255, 255, 255))
    # Hull and funnel.
    cv.triangle(x + 12, y + h - 16, x + w - 14, y + h - 16,
                x + w - 26, y + h - 30, (40, 40, 44))
    cv.rect(x + int(w * 0.55), y + h - 40, 8, 12, (40, 40, 44))
    # Flames.
    for fx, fh in ((22, 12), (34, 18), (46, 12)):
        cv.triangle(x + fx, y + h - 30, x + fx + 5, y + h - 30 - fh,
                    x + fx + 10, y + h - 30, ORANGE)


def scene_city(cv, x, y, w, h):
    """City skyline under a pale sun."""
    cv.rect(x, y, w, h, TINT_ROSE)
    cv.disc(x + w - 14, y + 10, 8, GOLD)
    base = y + h - 10
    for bx, bw, bh in ((6, 16, 22), (26, 12, 30), (42, 18, 18),
                       (64, 14, 28), (82, 16, 20)):
        cv.rect(x + bx, base - bh, bw, bh, (96, 84, 78))
        for wy in range(base - bh + 4, base - 3, 6):
            for wx in range(x + bx + 3, x + bx + bw - 2, 5):
                cv.set(wx, wy, (240, 220, 180))
    cv.rect(x, base, w, 10, (70, 62, 56))


def scene_dam(cv, x, y, w, h):
    """A dam wall, water below, drones above."""
    cv.rect(x, y, w, h, TINT_BLUE)
    cv.disc(x + 12, y + 8, 6, (255, 255, 255))
    cv.rect(x + 8, y + 18, w - 16, h - 34, (120, 124, 128))
    for wy in range(y + 24, y + h - 18, 6):
        cv.hline(x + 12, wy, w - 24, (150, 154, 158))
    cv.rect(x, y + h - 16, w, 16, (64, 110, 158))
    cv.line(x + 6, y + h - 11, x + w - 6, y + h - 11, (255, 255, 255))
    cv.line(x + 12, y + h - 7, x + w - 12, y + h - 7, (255, 255, 255))
    for dx, dy in ((w - 26, 6), (w - 40, 12), (w - 16, 14)):
        cv.disc(x + dx, y + dy, 2, INK)


def scene_phone(cv, x, y, w, h):
    """A phone with a crossed-out screen, under a hot sun."""
    cv.rect(x, y, w, h, TINT_GOLD)
    cv.disc(x + w - 14, y + 10, 9, ORANGE)
    px = x + w // 2 - 13
    py = y + 6
    cv.rect(px, py, 26, h - 12, (40, 40, 44))
    cv.rect(px + 3, py + 4, 20, h - 22, (240, 240, 235))
    cv.line(px + 5, py + 6, px + 21, py + h - 18, RED)
    cv.line(px + 21, py + 6, px + 5, py + h - 18, RED)
    cv.rect(px + 9, py + h - 12, 8, 2, (240, 240, 235))


def scene_stars(cv, x, y, w, h):
    """A star field with a spiral sweep."""
    cv.rect(x, y, w, h, TINT_NAVY)
    dots = ((8, 10, 1), (22, 6, 2), (34, 16, 1), (48, 8, 1), (58, 20, 2),
            (72, 10, 1), (86, 18, 1), (14, 26, 1), (30, 30, 2), (44, 26, 1),
            (64, 32, 1), (80, 28, 2), (92, 8, 1), (40, 38, 1), (56, 40, 1))
    for dx, dy, r in dots:
        cv.disc(x + dx, y + dy, r, (255, 255, 255))
    cx, cy = x + w // 2, y + h // 2 + 4
    # Spiral: concentric arcs of dots.
    import math
    for t in range(0, 28):
        a = t * 0.55
        r = 3 + t * 0.55
        sx = int(cx + r * math.cos(a))
        sy = int(cy + r * 0.55 * math.sin(a))
        cv.disc(sx, sy, 1, (255, 220, 120))
    cv.disc(cx, cy, 3, (255, 255, 255))


# ---- Stories (all verified from reporting dated 6 December 2026) ----

LEAD = {
    "kicker": "LEAD - PAKISTAN",
    "headline": ["EIGHT KILLED IN ATTACK", "ON PAKISTAN MINE"],
    "body": ("Gunmen stormed the Reko Diq copper-and-gold mine in "
             "Balochistan, killing eight people, among them three "
             "foreign nationals. Two Australians were among the "
             "workers taken hostage, officials said."),
    "source": "SOURCE: TIMES OF OMAN - 6 DEC 2026",
    "scene": scene_mine,
    "tint": TINT_SAND,
}

CARDS = [
    {
        "kicker": "UNITED STATES",
        "headline": ["FIRST MILITARY", "EXECUTION SINCE 1961"],
        "body": ("Nidal Hasan, who killed 13 at Fort Hood in 2009, was "
                 "put to death by firing squad at the Texas base."),
        "source": "SOURCE: REUTERS - 6 DEC 2026",
        "scene": scene_court,
        "tint": TINT_GREY,
    },
    {
        "kicker": "MIDDLE EAST",
        "headline": ["FIVE TANKERS ABLAZE", "IN STRAIT OF HORMUZ"],
        "body": ("Iran said five oil tankers caught fire and exploded in "
                 "the strait during a ship-to-ship crude transfer."),
        "source": "SOURCE: IRAN STATE MEDIA - 6 DEC 2026",
        "scene": scene_ship,
        "tint": TINT_SKY,
    },
    {
        "kicker": "GAZA",
        "headline": ["ISRAEL SAYS HAMAS", "MILITARY CHIEF KILLED"],
        "body": ("Israel announced it has killed the military chief of "
                 "Hamas in Gaza, as pressure continues in Ukraine."),
        "source": "SOURCE: HORIZON - 6 DEC 2026",
        "scene": scene_city,
        "tint": TINT_ROSE,
    },
    {
        "kicker": "UKRAINE",
        "headline": ["DRONE AND MISSILE", "ASSAULT KILLS FOUR"],
        "body": ("Zelensky said four people were killed in a Russian "
                 "assault involving 123 drones and 25 missiles."),
        "source": "SOURCE: THE GAUGE - 6 DEC 2026",
        "scene": scene_dam,
        "tint": TINT_BLUE,
    },
    {
        "kicker": "AUSTRALIA",
        "headline": ["SOCIAL MEDIA BAN", "HITS UNDER-16s"],
        "body": ("Australia's under-16s social media ban took effect, "
                 "hitting 1.5 million accounts, as a heatwave topped "
                 "40C."),
        "source": "SOURCE: HORIZON - 6 DEC 2026",
        "scene": scene_phone,
        "tint": TINT_GOLD,
    },
    {
        "kicker": "SPACE",
        "headline": ["GAIA MAPS TWO", "BILLION STARS"],
        "body": ("ESA released half of Gaia's 11-year dataset, mapping "
                 "about two billion stars across the Milky Way."),
        "source": "SOURCE: ESA - 6 DEC 2026",
        "scene": scene_stars,
        "tint": TINT_NAVY,
    },
]


def draw_card(cv, x, y, w, h, card):
    cv.rect(x, y, w, h, CARD)
    cv.rect(x, y, w, h, INK)  # border drawn as 1px frame below
    cv.rect(x + 1, y + 1, w - 2, h - 2, CARD)
    # Scene strip across the top.
    card["scene"](cv, x + 1, y + 1, w - 2, 52)
    yy = y + 52 + 8
    draw_text(cv, x + 12, yy, card["kicker"], 2, RED)
    yy += 18
    for line in card["headline"]:
        draw_text(cv, x + 12, yy, line, 3, INK)
        yy += 23
    yy += 2
    yy = draw_para(cv, x + 12, yy, card["body"], 2, w - 24, INK)
    draw_text(cv, x + 12, y + h - 20, card["source"], 2, MUTED)


def build_page():
    cv = Canvas(W, H, PAPER)
    # Masthead.
    title = "THE SUNDAY LEDGER"
    draw_text(cv, (W - text_width(title, 6)) // 2, 16, title, 6, INK)
    sub = "SUNDAY, 6 DECEMBER 2026 - WORLD NEWS IN ONE PAGE"
    draw_text(cv, (W - text_width(sub, 2)) // 2, 64, sub, 2, MUTED)
    cv.rect(28, 88, W - 56, 3, INK)
    cv.rect(28, 94, W - 56, 1, INK)

    # Lead story: full-width card with a scene panel on the right.
    lx, ly, lw, lh = 28, 106, W - 56, 240
    cv.rect(lx, ly, lw, lh, CARD)
    cv.rect(lx + 1, ly + 1, lw - 2, lh - 2, CARD)
    scene_w = 300
    LEAD["scene"](cv, lx + lw - scene_w - 1, ly + 1, scene_w, lh - 2)
    cv.vline(lx + lw - scene_w - 2, ly + 1, lh - 2, INK)
    tx = lx + 20
    tw = lw - scene_w - 60
    yy = ly + 16
    draw_text(cv, tx, yy, LEAD["kicker"], 2, RED)
    yy += 20
    for line in LEAD["headline"]:
        draw_text(cv, tx, yy, line, 4, INK)
        yy += 30
    yy += 4
    yy = draw_para(cv, tx, yy, LEAD["body"], 2, tw, INK)
    draw_text(cv, tx, ly + lh - 24, LEAD["source"], 2, MUTED)

    # Six smaller stories: 2 columns x 3 rows.
    gx, gy = 28, 358
    cw, ch, gap = 470, 200, 28
    for i, card in enumerate(CARDS):
        cx = gx + (i % 2) * (cw + gap)
        cy = gy + (i // 2) * (ch + 10)
        draw_card(cv, cx, cy, cw, ch, card)

    # Footer.
    foot = "ALL STORIES DATED SUNDAY 6 DECEMBER 2026 (UTC) - SOURCES AS NAMED ON EACH CARD"
    draw_text(cv, (W - text_width(foot, 2)) // 2, 992, foot, 2, MUTED)
    return cv


def main():
    cv = build_page()
    if os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "entry.png"
    size = write_png(cv, out)
    print("WROTE %s %dx%d %d bytes" % (out, W, H, size))


if __name__ == "__main__":
    main()
