#!/usr/bin/env python3
"""DM42 chess, two programs: "CHESS" (engine + new game) and "CHCON" (graphical UI).
Only those two global labels exist. CHCON calls engine services by setting flag 06,
putting a service code in R38 and doing XEQ "CHESS"."""
import re
import sys
import gen_listing as G
from gfx import sprite_list, strips, glyph, FONT_SRC, tall_glyph, tall_bytes, tiny_glyph

SVC = {"ChGEN0": 1, "ChMAKE": 2, "ChMCHK": 3, "ChUNMK": 4, "ChSRCH": 5,
       "ChHASMV": 6, "ChINCHK": 7, "ChRESC": 8, "Ch960": 9}


def svc(name):
    return ["SF 06", str(SVC[name]), "STO 38", 'XEQ "CHESS"']


# ------------------------------------------------------------ helpers
def esc(bs):
    out = ""
    for b in bs:
        if b == 10:
            out += "[LF]"
        elif 32 <= b <= 126 and chr(b) not in '"[]':
            out += chr(b)
        else:
            out += f"[x{b:02X}]"
    return out


def lit(bs, append=False):
    bs = bytes(bs)
    out = []
    first = not append
    if first and bs[0] >= 0x7F:
        out.append("CLA")
        first = False
    while bs:
        n = 15 if first else 14
        chunk, bs = bs[:n], bs[n:]
        out.append(("" if first else "├") + '"' + esc(chunk) + '"')
        first = False
    return out


def agraph_at(bs, y, x):
    out = []
    for i in range(0, len(bs), 42):
        out += lit(bs[i:i + 42]) + [str(y), str(x + i), "AGRAPH"]
    return out


def big_glyph(c):
    """2x scaled 5x7 glyph -> (top 12 bytes, bottom 12 bytes)"""
    rows = FONT_SRC[c].split("|")
    top, bot = [], []
    for x in range(6):
        col = 0
        if x > 0:
            for y in range(7):
                if rows[y][x - 1] == '#':
                    col |= 3 << (2 * y)       # 14-bit column
        for _ in range(2):
            top.append(col & 0xFF)
            bot.append(col >> 8)
    return bytes(top), bytes(bot)


def big_bytes(s):
    t = b"".join(big_glyph(c)[0] for c in s)
    b = b"".join(big_glyph(c)[1] for c in s)
    return t, b


def big_at(s, y, x):
    t, b = big_bytes(s)
    out = agraph_at(t, y, x)
    if any(b):
        out += agraph_at(b, y + 8, x)
    return out


# ------------------------------------------------------------ engine program
def localize(prog_lines, tag):
    """numeric local labels -> @tag_n ; "ChXXX" globals -> @ChXXX ; drop END"""
    out = []
    for l in prog_lines:
        if l == "END":
            continue
        m = re.fullmatch(r'(LBL|GTO|XEQ) (\d\d)', l)
        if m:
            out.append(f"{m.group(1)} @{tag}_{m.group(2)}")
            continue
        m = re.fullmatch(r'(LBL|GTO|XEQ) "(Ch\w+)"', l)
        if m:
            out.append(f"{m.group(1)} @{m.group(2)}")
            continue
        out.append(l)
    return out


engine = [
    'LBL "CHESS"',
    "FS?C 06", "GTO @SVC",
    "SIZE 1201",
    "XEQ @ChCINIT",
    "XEQ @ChSETUP",
    "0", "STO 49", "STO 54",
    "1", "STO 53", "STO 32",          # status "Your move"; you play White
    "135", "STO 83",
    "SF 07",
    'GTO "CHCON"',
    "LBL @SVC",
    "RCL 38",
]
for name, k in SVC.items():
    engine += [str(k), "X=Y?", f"GTO @{name}", "R↓"]
engine += ["RTN"]
for tag, prog in (("ci", G.cinit), ("se", G.srch), ("ge", G.gen), ("ma", G.make)):
    engine += localize(G.split_strings(prog), tag)
engine += ["END"]

# ------------------------------------------------------------ UI program
# Board: 30-pixel squares filling the 240-pixel height (x 1..240). Panel from x = 244.
# UI registers: R32 your colour (+1/-1), R49 selection stage, R50 selected square,
# R53 status, R54 last move, R83 cursor; R1196/R1197 White/Black clock (s),
# R1198 time of last clock update, R1199 Chess960 number being typed / played,
# R1200 digits typed. Flag 04 = game over, flag 08 = castling input retried.
PX = 244
Y = [3 + 20 * i for i in range(12)]
MSGS = {1: "Your move", 2: "Thinking...", 3: "Illegal move", 4: "Check!",
        5: "Mate - I win", 6: "Mate - you win", 7: "Stalemate", 8: "Pick own piece"}
HELP = ["8/2/4/6 move", "ENTER select", "<- clear", "+/- change sides",
        "0 play for me", "1 level", "9 Chess960", "EXIT quit"]


def tall_at(s, y, x):
    t, b = tall_bytes(s)
    return agraph_at(t, y, x) + agraph_at(b, y + 8, x)


def ptr(reg):
    return [str(reg), "STO 39"]


ui = [
    'LBL "CHCON"',
    "TIME", "→HR", "3600", "×", *ptr(1198), "R↓", "STO IND 39",   # clocks resume now
    "FS?C 07", "XEQ @UINIT",
    "GTO @AUTO",
    "LBL @REDRAW",
    "3", 'STO "GrMod"',
    "XEQ @DRAW",
    "LBL @KEY",
    "GETKEY",
    "STO 55",
    "RCL 53", "10", "X=Y?", "GTO @EKEY",      # typing a Chess960 number
    "RCL 55", "13", "X=Y?", "GTO @ENTER",
    "RCL 55", "20", "X=Y?", "GTO @UP",        # 8
    "RCL 55", "30", "X=Y?", "GTO @DOWN",      # 2
    "RCL 55", "24", "X=Y?", "GTO @LEFT",      # 4
    "RCL 55", "26", "X=Y?", "GTO @RIGHT",     # 6
    "RCL 55", "17", "X=Y?", "GTO @CLEAR",     # <-
    "RCL 55", "15", "X=Y?", "GTO @SWAP",      # +/-
    "RCL 55", "34", "X=Y?", "GTO @PLAY",      # 0
    "RCL 55", "29", "X=Y?", "GTO @LEVEL",     # 1
    "RCL 55", "21", "X=Y?", "GTO @N960",      # 9
    "RCL 55", "33", "X=Y?", "GTO @QUIT",      # EXIT
    "GTO @KEY",
    "LBL @UP", "10", "GTO @MOVE",
    "LBL @DOWN", "10", "+/-", "GTO @MOVE",
    "LBL @LEFT", "1", "+/-", "GTO @MOVE",
    "LBL @RIGHT", "1",
    "LBL @MOVE",
    "RCL 83", "+", "STO 39",
    "RCL IND 39", "0.5", "X=Y?", "GTO @KEY",
    "RCL 39", "STO 83",
    "GTO @REDRAW",
    "LBL @ENTER",
    "FS? 04", "GTO @KEY",
    "RCL 49", "X≠0?", "GTO @DEST",
    "RCL IND 83", "RCL 05", "×", "1", "X>Y?", "GTO @NOTOWN",
    "RCL 83", "STO 50",
    "1", "STO 49", "STO 53",
    "GTO @REDRAW",
    "LBL @NOTOWN",
    "8", "STO 53",
    "GTO @REDRAW",
    "LBL @DEST",
    "RCL 83", "RCL 50", "X=Y?", "GTO @CLEAR",
    "RCL 50", "1000", "×", "RCL 83", "+", "STO 21",
    *svc("ChGEN0"),
    "LBL @SCAN0",
    "RCL 30", "STO 18",
    "LBL @SCAN",
    "RCL 18", "RCL 19", "X≠Y?", "GTO @SCAN2",
    "RCL 20", "STO 18",
    "LBL @SCAN2",
    "RCL 30", "80", "+", "RCL 18", "X=Y?", "GTO @NOTFND",
    "RCL IND ST X", "1000000", "MOD", "RCL 21", "X=Y?", "GTO @FOUND",
    "1", "STO+ 18", "GTO @SCAN",
    "LBL @NOTFND",                      # king two squares sideways = castling
    "FS?C 08", "GTO @BAD",
    "RCL IND 50", "ABS", "IP", "6", "X≠Y?", "GTO @BAD",
    "RCL 83", "RCL 50", "-", "ABS", "2", "X≠Y?", "GTO @BAD",
    "SF 08",
    "RCL 83", "RCL 50", "X<Y?", "GTO @CK",
    "RCL 36", "GTO @CR",
    "LBL @CK", "RCL 58",
    "LBL @CR",
    "35", "+", "RCL 05", "35", "×", "-",
    "RCL 50", "1000", "×", "+", "STO 21",
    "GTO @SCAN0",
    "LBL @FOUND",
    "CF 08",
    "XEQ @TICK",
    *svc("ChMAKE"),
    *svc("ChMCHK"),
    "FC? 03", "GTO @LEGAL",
    *svc("ChUNMK"),
    "LBL @BAD",
    "CF 08",
    "0", "STO 49",
    "3", "STO 53",
    "GTO @REDRAW",
    "LBL @LEGAL",
    "0", "STO 49",
    "RCL 21", "STO 54",
    "1", "STO 53",
    "GTO @AUTO",
    "LBL @LEVEL",
    "RCL 33", "3", "MOD", "1", "+", "STO 33",
    "GTO @REDRAW",
    "LBL @CLEAR",
    "0", "STO 49",
    "GTO @REDRAW",
    "LBL @SWAP",                        # +/-: you take the other colour
    "RCL 32", "+/-", "STO 32",
    "0", "STO 49",
    "GTO @AUTO",
    "LBL @PLAY",                        # 0: the calculator moves for you
    "FS? 04", "GTO @KEY",
    "GTO @ENGINE",
    "LBL @N960",                        # 9: start typing a Chess960 number
    "0", *ptr(1199), "R↓", "STO IND 39", *ptr(1200), "R↓", "STO IND 39",
    "0", "STO 49",
    "10", "STO 53",
    "GTO @REDRAW",
    "LBL @QUIT",
    "XEQ @TICK",
    "CLLCD",
    "0", 'STO "GrMod"',
    '"XEQ CHCON to"',
    '├"[LF]continue"',
    "AVIEW",
    "RTN",
    # ---- Chess960 number entry
    "LBL @EKEY",
    "RCL 55", "17", "X=Y?", "GTO @EBS",
    "RCL 55", "13", "X=Y?", "GTO @EOK",
    "RCL 55", "33", "X=Y?", "GTO @ECAN",
    "RCL 55", "34", "X=Y?", "GTO @E0",
    "RCL 55", "19", "-", "STO 04",      # digit keys: 7 8 9 / 4 5 6 / 1 2 3
    "X<0?", "GTO @KEY",
    "15", "X≤Y?", "GTO @KEY",
    "RCL 04", "5", "MOD", "2", "X<Y?", "GTO @KEY",
    "7", "RCL 04", "5", "÷", "IP", "3", "×", "-", "RCL 04", "5", "MOD", "+",
    "GTO @EDIG",
    "LBL @E0", "0",
    "LBL @EDIG",
    "STO 04",
    *ptr(1200), "RCL IND 39", "3", "X≤Y?", "GTO @KEY",
    "1", "STO+ IND 39",
    *ptr(1199), "RCL IND 39", "10", "×", "RCL 04", "+", "STO IND 39",
    "GTO @REDRAW",
    "LBL @EBS",
    *ptr(1200), "RCL IND 39", "X=0?", "GTO @KEY",
    "1", "STO- IND 39",
    *ptr(1199), "RCL IND 39", "10", "÷", "IP", "STO IND 39",
    "GTO @REDRAW",
    "LBL @ECAN",
    "1", "STO 53",
    "GTO @REDRAW",
    "LBL @EOK",
    *ptr(1200), "RCL IND 39", "X=0?", "GTO @ERND",
    *ptr(1199), "RCL IND 39", "960", "X≤Y?", "GTO @EBEEP",
    "R↓", "STO 35",
    "GTO @ESET",
    "LBL @EBEEP", "BEEP", "GTO @KEY",
    "LBL @ERND", "1", "+/-", "STO 35",
    "LBL @ESET",
    *svc("Ch960"),
    "RCL 35", *ptr(1199), "R↓", "STO IND 39",
    "0", "STO 49", "STO 54",
    "9", "STO 53",
    "XEQ @CLR",
    "GTO @AUTO",
    # ---- whose turn: the calculator moves when it is not your colour
    "LBL @AUTO",
    "FS? 04", "GTO @REDRAW",
    "RCL 05", "RCL 32", "X≠Y?", "GTO @ENGINE",
    "GTO @REDRAW",
    "LBL @ENGINE",
    "FS? 04", "GTO @REDRAW",
    "0", "STO 49",
    "2", "STO 53",
    "3", 'STO "GrMod"',
    "XEQ @DRAW",
    *svc("ChSRCH"),
    "RCL 31",
    "X=0?", "GTO @NOMOVE",
    "STO 21", "STO 54",
    "XEQ @TICK",
    *svc("ChMAKE"),
    *svc("ChHASMV"),
    *svc("ChINCHK"),
    "1", "STO 53",
    "FS? 03", "XEQ @SETCHK",
    "FC? 05", "XEQ @SETEND",
    "GTO @AUTO",
    "LBL @SETCHK", "4", "STO 53", "RTN",
    "LBL @SETEND",                      # side to move has no move: mate or stalemate
    "SF 04", "7", "STO 53",
    "FC? 03", "RTN",
    "6", "STO 53",                      # the side to move is mated:
    "RCL 05", "RCL 32", "X≠Y?", "RTN",  # not you -> you win
    "5", "STO 53",                      # you -> I win
    "RTN",
    "LBL @NOMOVE",
    *svc("ChINCHK"),
    "1", "STO 53",
    "XEQ @SETEND",
    "GTO @REDRAW",
    # ---- clocks: charge the time since the last update to the side to move
    "LBL @TICK",
    "TIME", "→HR", "3600", "×", "STO 03",
    *ptr(1198),
    "RCL 03", "RCL IND 39", "-", "86400", "MOD", "STO 04",
    "RCL 03", "STO IND 39",
    "FS? 04", "RTN",
    "1196.5", "RCL 05", "2", "÷", "-", "STO 39",
    "RCL 04", "STO+ IND 39",
    "RTN",
    "LBL @CLR",                         # new game: clocks to zero
    "0", *ptr(1196), "R↓", "STO IND 39",
    *ptr(1197), "R↓", "STO IND 39",
    "TIME", "→HR", "3600", "×", *ptr(1198), "R↓", "STO IND 39",
    "CF 04", "CF 08",
    "RTN",
    # ---- full screen redraw
    "LBL @DRAW",
    "XEQ @TICK",
    "CLLCD",
    "1", "STO 84",
    "LBL @DR1",
    "1", "STO 85",
    "LBL @DR2",
    "RCL 84", "10", "×", "RCL 85", "+", "110", "+", "STO 39",
    "XEQ @SQXY",
    "RCL IND 39", "ABS", "IP", "RCL IND 39", "SIGN", "×", "6", "+", "2", "×",
    "RCL 84", "RCL 85", "+", "2", "MOD", "1", "X<>Y", "-", "+",
    "STO 13",
    "12", "X≠Y?", "XEQ @SPR",
    "RCL 84", "RCL 85", "+", "2", "MOD", "X≠0?", "GTO @DR5",   # dark square:
    "RCL 85", "1", "X≠Y?", "XEQ @S29",                          # fill corner gaps where
    "RCL 84", "1", "X≠Y?", "XEQ @S30",                          # no coordinate is printed
    "LBL @DR5",
    "1", "STO+ 85", "RCL 85", "9", "X≠Y?", "GTO @DR2",
    "1", "STO+ 84", "RCL 84", "9", "X≠Y?", "GTO @DR1",
    "RCL 54", "X=0?", "GTO @DR3",       # last move: corner marks
    "1000", "÷", "IP", "STO 39", "XEQ @SQXY", "27", "STO 13", "XEQ @SPR",
    "RCL 54", "1000", "MOD", "STO 39", "XEQ @SQXY", "27", "STO 13", "XEQ @SPR",
    "LBL @DR3",
    "RCL 83", "STO 39", "XEQ @SQXY", "26", "STO 13", "XEQ @SPR",   # cursor
    "RCL 49", "X=0?", "GTO @DR4",
    "RCL 50", "STO 39", "XEQ @SQXY", "28", "STO 13", "XEQ @SPR",   # selected piece
    "LBL @DR4",
    *lit(bytes([255])),                 # line between board and panel
    "1", "STO 51",
    "LBL @SEP",
    "RCL 51", "241", "AGRAPH",
    "8", "STO+ 51",
    "RCL 51", "240", "X>Y?", "GTO @SEP",
    "1", "STO 84",                      # coordinates inside the edge squares
    "LBL @CRD",
    "CLA", "RCL 84", "1150", "+", "STO 39", "ARCL IND 39",
    "241", "RCL 84", "30", "×", "-", "1", "AGRAPH",
    "CLA", "RCL 84", "1140", "+", "STO 39", "ARCL IND 39",
    "234", "RCL 84", "30", "×", "4", "-", "AGRAPH",
    "1", "STO+ 84", "RCL 84", "9", "X≠Y?", "GTO @CRD",
    # panel line 1: clocks
    *tall_at("W   :    B   :", Y[0], PX),
    str(Y[0]), "STO 51",
    str(PX + 12), "STO 52", *ptr(1196), "RCL IND 39", "XEQ @CLK",
    str(PX + 66), "STO 52", *ptr(1197), "RCL IND 39", "XEQ @CLK",
    # line 2: your colour and level
    *tall_at("You:", Y[1], PX),
    "RCL 32", "X>0?", "XEQ @WH",
    "RCL 32", "X<0?", "XEQ @BL",
    *tall_at("Level", Y[1], PX + 78),
    str(Y[1]), "STO 51", str(PX + 114), "STO 52",
    "RCL 33", "XEQ @TD",
]
for k in list(MSGS) + [9, 10]:
    ui += ["RCL 53", str(k), "X=Y?", f"XEQ @MSG{k}"]
ui += [
    # line 4: the move being entered
    *tall_at("Move:", Y[3], PX),
    str(Y[3]), "STO 51", str(PX + 36), "STO 52",
    "RCL 49", "X=0?", "GTO @PN2",
    "RCL 50", "XEQ @TSQ",
    *tall_at("-", Y[3], PX + 48),
    "6", "STO+ 52",
    "LBL @PN2",
    "RCL 83", "XEQ @TSQ",
]
for i, h in enumerate(HELP):
    ui += tall_at(h, Y[4 + i], PX)
ui += [
    "RTN",
    "LBL @WH", *tall_at("White", Y[1], PX + 30), "RTN",
    "LBL @BL", *tall_at("Black", Y[1], PX + 30), "RTN",
    # square R39 -> R51 row, R52 column of its top-left pixel
    "LBL @SQXY",
    "241", "RCL 39", "10", "÷", "IP", "11", "-", "30", "×", "-", "STO 51",
    "RCL 39", "10", "MOD", "30", "×", "29", "-", "STO 52",
    "RTN",
    # clock X seconds as mm:ss at R51/R52
    "LBL @CLK",
    "IP", "STO 04",
    "60", "÷", "IP", "100", "MOD", "STO 02",
    "10", "÷", "IP", "XEQ @TD",
    "RCL 02", "10", "MOD", "XEQ @TD",
    "6", "STO+ 52",
    "RCL 04", "60", "MOD", "STO 02",
    "10", "÷", "IP", "XEQ @TD",
    "RCL 02", "10", "MOD",
    # tall digit X at R51/R52
    "LBL @TD",
    "2", "×", "1160", "+",
    # tall glyph whose two registers start at X
    "LBL @TG",
    "STO 03",
    "CLA", "ARCL IND 03", "RCL 51", "RCL 52", "AGRAPH",
    "1", "STO+ 03",
    "CLA", "ARCL IND 03", "RCL 51", "8", "+", "RCL 52", "AGRAPH",
    "6", "STO+ 52",
    "RTN",
    # square name X (e.g. e4) in tall letters
    "LBL @TSQ",
    "STO 04",
    "10", "MOD", "2", "×", "1178", "+", "XEQ @TG",
    "RCL 04", "10", "÷", "IP", "11", "-", "GTO @TD",
]
for k, m in MSGS.items():
    ui += [f"LBL @MSG{k}"] + tall_at(m, Y[2], PX) + ["RTN"]
ui += [
    "LBL @MSG9",                        # Chess960 #nnn
    *tall_at("Chess960 #", Y[2], PX),
    str(Y[2]), "STO 51", str(PX + 60), "STO 52",
    *ptr(1199), "RCL IND 39", "STO 02",
    "100", "÷", "IP", "XEQ @TD",
    "RCL 02", "10", "÷", "IP", "10", "MOD", "XEQ @TD",
    "RCL 02", "10", "MOD", "GTO @TD",
    "LBL @MSG10",                       # Pos 0-959: typed digits
    *tall_at("Pos 0-959:", Y[2], PX),
    str(Y[2]), "STO 51", str(PX + 66), "STO 52",
    *ptr(1200), "RCL IND 39", "STO 02",
    "LBL @EDL",
    "RCL 02", "X=0?", "RTN",
    "1", "STO- 02",
    *ptr(1199), "RCL IND 39", "10", "RCL 02", "Y↑X", "÷", "IP", "10", "MOD", "XEQ @TD",
    "GTO @EDL",
]
# one-time tables: tiny coordinate glyphs and tall panel glyphs
ui += ["LBL @UINIT", "1141", "STO 03"]
for c in "abcdefgh":
    ui += lit(tiny_glyph(c)) + ["ASTO IND 03", "1", "STO+ 03"]
ui += ["1151", "STO 03"]
for c in "12345678":
    ui += lit(tiny_glyph(c)) + ["ASTO IND 03", "1", "STO+ 03"]
ui += ["1160", "STO 03"]                # tall: digits 0-9 at 1160.., files a-h at 1180..
for c in "0123456789abcdefgh":
    t, b = tall_glyph(c)
    for part in (t, b):
        ui += lit(part) + ["ASTO IND 03", "1", "STO+ 03"]
ui += ["GTO @CLR"]

# sprites: R13 = code, R51/R52 = square origin. Most common codes are tested first.
sp = sprite_list()
order = [13, 14, 15, 10, 11] + [c for c in sorted(sp) if c not in (13, 14, 15, 10, 11)]
ui += ["LBL @SPR", "RCL 13"]
for c in order[:-1]:
    ui += [str(c), "X=Y?", f"GTO @S{c}", "R↓"]
ui += [f"GTO @S{order[-1]}"]
for c in sorted(sp):
    ui.append(f"LBL @S{c}")
    for (j, a, bs) in strips(sp[c]):
        ui += lit(bs)
        ui += ["RCL 51"] + ([str(j), "+"] if j else [])
        ui += ["RCL 52"] + ([str(a), "+"] if a else [])
        ui += ["AGRAPH"]
    ui.append("RTN")
ui += ["END"]


# ------------------------------------------------------------ assign label numbers
POOL = [f"{n:02d}" for n in range(15, 100)] + list("ABCDEFGHIJabcde") + [f"{n:02d}" for n in range(0, 15)]


def assign(prog):
    names = []
    for l in prog:
        m = re.fullmatch(r'LBL (@\S+)', l)
        if m:
            assert m.group(1) not in names, m.group(1)
            names.append(m.group(1))
    assert len(names) <= len(POOL), (prog[0], len(names))
    mp = dict(zip(names, POOL))
    out = []
    for l in prog:
        m = re.fullmatch(r'(LBL|GTO|XEQ) (@\S+)', l)
        if m:
            assert m.group(2) in mp, l
            l = f"{m.group(1)} {mp[m.group(2)]}"
        out.append(l)
    return out, len(names), mp


ENG, ne, ENG_MAP = assign(engine)
UI, nu, UI_MAP = assign(ui)
ALL = ENG + UI

if __name__ == "__main__":
    print("labels: CHESS", ne, " CHCON", nu, "(max 115)", file=sys.stderr)
    open(sys.argv[1] if len(sys.argv) > 1 else "chess3.txt", "w").write("\n".join(ALL) + "\n")
