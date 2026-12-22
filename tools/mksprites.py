#!/usr/bin/env python3
"""Turns art/sprites.txt into gfx_data.a80: pre-shifted TVC Graphics-4 sprite data,
the code-pointer tables the compiled-sprite builder fills, the build list, and
the 8x8 font.

Usage: python tools/mksprites.py
"""
import math
import sys
import os

DIR_SPEED = 384  # 1.5 pixels per frame in 8.8

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "art", "sprites.txt")
OUT = os.path.join(ROOT, "gfx_data.a80")
OUT_BUILD = os.path.join(ROOT, "gfx_build.a80")      # needed only while the sprites are built

# name -> (frames for phase 0..3, horizontal blank byte on both sides, blank rows top/bottom)
#   tight: formation aliens and their explosions: 4 bytes wide, no blank rows
#   free:  divers and free explosions: 6 bytes wide, 2 blank rows on top and bottom
#   ship:  6 bytes wide, no blank rows (moves only sideways)
# A frame may be (name, phase): the bonus ship has only the even phases.
def alien(a, b):
    return [a, a, b, b]

def still(a):
    return [a, a, a, a]

SETS = [
    ("FA_CMD", alien("cmd_a", "cmd_b"), False, 0),
    ("FA_GRD", alien("grd_a", "grd_b"), False, 0),
    ("FA_RAI", alien("rai_a", "rai_b"), False, 0),
    ("FA_DRN", alien("drn_a", "drn_b"), False, 0),
    ("FE_1", still("exp_1"), False, 0),
    ("FE_2", still("exp_2"), False, 0),
    ("FE_3", still("exp_3"), False, 0),
    ("DA_CMD", alien("cmd_a", "cmd_b"), True, 2),
    ("DA_GRD", alien("grd_a", "grd_b"), True, 2),
    ("DA_RAI", alien("rai_a", "rai_b"), True, 2),
    ("DA_DRN", alien("drn_a", "drn_b"), True, 2),
    ("DE_1", still("exp_1"), True, 2),
    ("DE_2", still("exp_2"), True, 2),
    ("DE_3", still("exp_3"), True, 2),
    ("SHIP", still("ship"), True, 0),
    ("BONUS", [("bonus", 0), ("bonus", 2)], True, 0),
]

# 5x7 font, placed at columns 1..5 and rows 0..6 of an 8x8 cell
FONT = {
    ' ': [],
    '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    'D': ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '-': ["", "", "", "#####", "", "", ""],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", "", "..#.."],
    ':': ["", "..#..", "", "", "", "..#..", ""],
    '[': ["..#..", "..#..", ".###.", "#####", "#.#.#", "", ""],  # life icon (small ship)
}
FONT_FIRST = ' '
FONT_LAST = '['


# Title logo: bold glyphs (2-pixel strokes), each glyph pixel LOGO_BX x
# LOGO_BY screen pixels (TVC pixels are about twice as wide as tall), slanted
# one pixel every LOGO_SLANT rows, yellow above / red below with a yellow top
# edge, and a blue drop shadow. Change LOGO_TEXT for another title (add the
# glyphs it needs to LOGO_FONT).
LOGO_TEXT = "STAR SWARM"
LOGO_BX, LOGO_BY = 3, 6
LOGO_GAP = 3                     # pixels between letters
LOGO_SLANT = 6
LOGO_FONT = {
    ' ': ["....", "....", "....", "....", "....", "....", "...."],
    'S': [".#####", "##....", "##....", ".####.", "....##", "....##", "#####."],
    'T': ["######", "..##..", "..##..", "..##..", "..##..", "..##..", "..##.."],
    'A': [".####.", "##..##", "##..##", "######", "##..##", "##..##", "##..##"],
    'R': ["#####.", "##..##", "##..##", "#####.", "##.##.", "##..##", "##..##"],
    'W': ["##...##", "##...##", "##...##", "##.#.##", "#######", "###.###", "##...##"],
    'M': ["##...##", "###.###", "#######", "##.#.##", "##...##", "##...##", "##...##"],
}


def logo_pixels():
    """Returns rows of colour indices 0..3."""
    th = 7 * LOGO_BY
    slant = (th - 1) // LOGO_SLANT
    widths = [len(LOGO_FONT[ch][0]) * LOGO_BX for ch in LOGO_TEXT]
    w = sum(widths) + LOGO_GAP * (len(widths) - 1) + slant + 2
    h = th + 3
    body = [[False] * w for _ in range(h)]
    x0 = 0
    for ch, cw in zip(LOGO_TEXT, widths):
        for fy, row in enumerate(LOGO_FONT[ch]):
            for fx, c in enumerate(row):
                if c != '#':
                    continue
                for dy in range(LOGO_BY):
                    y = fy * LOGO_BY + dy
                    off = (th - 1 - y) // LOGO_SLANT
                    for dx in range(LOGO_BX):
                        body[y][x0 + fx * LOGO_BX + dx + off] = True
        x0 += cw + LOGO_GAP

    def B(x, y):
        return 0 <= x < w and 0 <= y < h and body[y][x]

    out = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if B(x, y):
                c = 3 if y < th // 2 else 2
                if not B(x, y - 1):
                    c = 3                      # top edges catch the light
                out[y][x] = c
            elif B(x - 2, y - 3) or B(x - 1, y - 2):
                out[y][x] = 1                  # shadow
    return out


def logo_lines():
    px = logo_pixels()
    w = (len(px[0]) + 3) // 4
    lines = ["", "; title logo, " + repr(LOGO_TEXT), f"LOGO_W  equ {w}                   ; bytes", f"LOGO_H  equ {len(px)}",
             "; a row that repeats the one above is stored once: LOGO_ROWS points at each row's data"]
    data = []
    for r in px:
        r = r + [0] * (w * 4 - len(r))
        row = []
        for b in range(w):
            v = 0
            for p in range(4):
                c = r[b * 4 + p]
                if c & 2:
                    v |= 0x80 >> p
                if c & 1:
                    v |= 0x08 >> p
            row.append(v)
        data.append(row)
    labels = []
    rows = []
    for row in data:
        if rows and rows[-1] == row:
            labels.append(labels[-1])
        else:
            labels.append(f"LOGO_R{len(rows)}")
            rows.append(row)
    lines.append("LOGO_ROWS:")
    for i in range(0, len(labels), 8):
        lines.append("        dw      " + ", ".join(labels[i:i + 8]))
    for i, row in enumerate(rows):
        lines.append(f"LOGO_R{i}:")
        lines.append("        db      " + ", ".join(f"${v:02x}" for v in row))
    return lines


def logo_preview(path):
    from PIL import Image
    pal = [(0, 0, 0), (40, 60, 255), (230, 30, 30), (255, 230, 0)]
    px = logo_pixels()
    im = Image.new("RGB", (len(px[0]), len(px)))
    for y, r in enumerate(px):
        for x, c in enumerate(r):
            im.putpixel((x, y), pal[c])
    im.resize((len(px[0]) * 4, int(len(px) * 4 / 2.08)), Image.NEAREST).save(path)


def read_art():
    sprites, cur, name = {}, None, None
    with open(ART) as f:
        for line in f:
            line = line.rstrip("\n").rstrip()
            if not line or line.startswith("#"):
                if cur is None:
                    continue
            if line.startswith("sprite "):
                name, cur = line.split()[1], []
            elif line == "end":
                sprites[name], cur = cur, None
            elif cur is not None:
                cur.append([0 if c == '.' else int(c) for c in line])
    return sprites


def encode(rows, phase, hpad, vpad):
    nbytes = 4 + (2 if hpad else 0)
    lead = (4 if hpad else 0) + phase
    out = []
    blank = [0] * nbytes
    out += [blank] * vpad
    for r in rows:
        assert len(r) <= 13, "sprite wider than 13 pixels"
        px = [0] * lead + r
        px += [0] * (nbytes * 4 - len(px))
        assert len(px) == nbytes * 4
        row = []
        for b in range(nbytes):
            v = 0
            for p in range(4):
                c = px[b * 4 + p]
                if c & 2:
                    v |= 0x80 >> p
                if c & 1:
                    v |= 0x08 >> p
            row.append(v)
        out.append(row)
    out += [blank] * vpad
    return nbytes, out


def main():
    art = read_art()
    lines = ["; Generated by tools/mksprites.py from art/sprites.txt - do not edit", ""]
    build = []
    for name, frames, hpad, vpad in SETS:
        lines.append(f"{name}_CODE:  dw      " + ", ".join(["0"] * len(frames)))
    lines.append("")
    keep = lines
    lines = ["; Generated by tools/mksprites.py from art/sprites.txt - do not edit",
             "; Sprite data, used only while the compiled sprites are built: the",
             "; compiled code overwrites it (see galaxian.a80)", ""]
    for name, frames, hpad, vpad in SETS:
        for phase, fr in enumerate(frames):
            shift = phase
            if isinstance(fr, tuple):
                fr, shift = fr
            nbytes, rows = encode(art[fr], shift, hpad, vpad)
            label = f"{name}_D{phase}"
            lines.append(f"{label}:")
            lines.append(f"        db      {nbytes}, {len(rows)}")
            for r in rows:
                lines.append("        db      " + ", ".join(f"${v:02x}" for v in r))
            build.append((f"{name}_CODE+{phase * 2}", label))
    lines.append("")
    lines.append("; compiled-sprite build list: code pointer storage, sprite data; 0 ends it")
    lines.append("SPRITE_BUILD_LIST:")
    for store, data in build:
        lines.append(f"        dw      {store}, {data}")
    lines.append("        dw      0")
    with open(OUT_BUILD, "w", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")
    lines = keep
    lines.append("; 8x8 font, one byte per row, top row first, MSB = left pixel")
    lines.append(f"FONT_FIRST_CHAR equ ${ord(FONT_FIRST):02x}")
    lines.append("FONT_DATA:")
    for code in range(ord(FONT_FIRST), ord(FONT_LAST) + 1):
        ch = chr(code)
        g = FONT.get(ch, [])
        rows = []
        for y in range(8):
            v = 0
            if y < len(g):
                for x, c in enumerate(g[y]):
                    if c == '#':
                        v |= 0x40 >> x
            rows.append(v)
        lines.append("        db      " + ", ".join(f"${v:02x}" for v in rows) + f"   ; '{ch}'")
    lines.append("")
    lines.append("; 32 directions (0 = up, 8 = right, 16 = down), velocity x, y in 8.8 pixels/frame")
    lines.append(f"DIR_SPEED equ {DIR_SPEED}")
    lines.append("DIR_TABLE:")
    for d in range(32):
        a = d * 2 * math.pi / 32
        vx = round(DIR_SPEED * math.sin(a)) & 0xFFFF
        vy = round(-DIR_SPEED * math.cos(a)) & 0xFFFF
        lines.append(f"        dw      ${vx:04x}, ${vy:04x}   ; {d}")
    lines += logo_lines()
    with open(OUT, "w", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {OUT}: {len(build)} sprites")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--logo-preview":
        logo_preview(sys.argv[2])
    else:
        main()
