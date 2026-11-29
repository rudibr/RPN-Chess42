"""Bitmaps for the graphical DM42 chess board: piece sprites, square variants, 5x7 font."""

SQ = 30          # square size in pixels (board fills the 240-pixel height)

# 20x20 silhouettes ('#' = filled)
PIECES = {
'P': """
....................
....................
....................
........####........
.......######.......
.......######.......
.......######.......
........####........
.......######.......
......########......
.......######.......
.......######.......
......########......
.....##########.....
....############....
....############....
...##############...
...##############...
....................
....................""",
'N': """
....................
.......#..#.........
......########......
.....##########.....
....############....
...#######.#####....
..##############....
.################...
.################...
..#####..#########..
...##...##########..
.......###########..
......###########...
.....###########....
.....###########....
.....###########....
....#############...
...###############..
...###############..
....................""",
'B': """
.........##.........
........####........
.......######.......
......####.###......
......###.####......
.....###.######.....
.....##.#######.....
.....##########.....
......########......
.......######.......
........####........
.......######.......
......########......
.......######.......
.......######.......
.....##########.....
...##############...
...##############...
....................
....................""",
'R': """
....................
...###..####..###...
...###..####..###...
...###..####..###...
...##############...
...##############...
....############....
.....##########.....
.....##########.....
.....##########.....
.....##########.....
.....##########.....
.....##########.....
.....##########.....
....############....
...##############...
..################..
..################..
....................
....................""",
'Q': """
....................
..##.....##.....##..
..##.....##.....##..
...#....####....#...
...##...####...##...
...##...####...##...
...###.######.###...
....############....
....############....
....############....
.....##########.....
.....##########.....
......########......
.....##########.....
....############....
...##############...
..################..
..################..
....................
....................""",
'K': """
.........##.........
........####........
.........##.........
.......######.......
......########......
......########......
..####..####..####..
.#################..
.##################.
.##################.
..################..
...##############...
....############....
.....##########.....
.....##########.....
....############....
...##############...
...##############...
....................
....................""",
}


def grid(s):
    rows = [r for r in s.strip("\n").split("\n")]
    assert len(rows) == 20 and all(len(r) == 20 for r in rows), [len(r) for r in rows]
    return [[c == '#' for c in r] for r in rows]


def erode(g):
    h, w = len(g), len(g[0])
    out = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if g[y][x] and all(0 <= y + dy < h and 0 <= x + dx < w and g[y + dy][x + dx]
                               for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y][x] = True
    return out


def dilate(g, r=1):
    h, w = len(g), len(g[0])
    out = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if any(0 <= y + dy < h and 0 <= x + dx < w and g[y + dy][x + dx]
                   for dy in range(-r, r + 1) for dx in range(-r, r + 1)):
                out[y][x] = True
    return out


def blank(w=SQ, h=SQ):
    return [[False] * w for _ in range(h)]


def dots(x, y):
    return x % 2 == 0 and y % 2 == 0


def square_bitmap(piece, white, dark):
    """SQ x SQ bitmap for one square. Dark squares are dotted, with two small clear
    corner patches (top-left, bottom-right) where the board coordinates are printed."""
    img = blank()
    off = (SQ - 20) // 2
    sil = None
    if piece:
        g = grid(PIECES[piece])
        sil = [[False] * SQ for _ in range(SQ)]
        for y in range(20):
            for x in range(20):
                sil[y + off][x + off] = g[y][x]
    if dark:
        mask = dilate(sil, 1) if sil else blank()
        for y in range(SQ):
            for x in range(SQ):
                notch = (x < 5 and y < 7) or (x >= SQ - 5 and y >= SQ - 7)
                if dots(x, y) and not mask[y][x] and not notch:
                    img[y][x] = True
    if sil:
        if white:
            inner = erode(sil)
            for y in range(SQ):
                for x in range(SQ):
                    if sil[y][x] and not inner[y][x]:
                        img[y][x] = True
        else:
            for y in range(SQ):
                for x in range(SQ):
                    if sil[y][x]:
                        img[y][x] = True
    return img


def frame_bitmap():
    img = blank()
    for i in range(SQ):
        for t in (0, 1, SQ - 2, SQ - 1):
            img[t][i] = img[i][t] = True
    return img


def corners_bitmap():
    img = blank()
    L = 7
    for i in range(L):
        for (cy, cx, sy, sx) in ((0, 0, 1, 1), (0, SQ - 1, 1, -1), (SQ - 1, 0, -1, 1), (SQ - 1, SQ - 1, -1, -1)):
            for t in (0, 1):
                img[cy + sy * t][cx + sx * i] = True
                img[cy + sy * i][cx + sx * t] = True
    return img


def corner_fill(top_left):
    """The dots that the corner gap of a dark square leaves out; drawn on dark squares
    that carry no coordinate label, so only labelled squares keep the gap."""
    img = blank()
    for y in range(SQ):
        for x in range(SQ):
            inside = (x < 5 and y < 7) if top_left else (x >= SQ - 5 and y >= SQ - 7)
            if inside and dots(x, y):
                img[y][x] = True
    return img


def selected_bitmap():
    img = blank()
    for i in range(3, SQ - 3):
        if (i // 2) % 2 == 0:
            for t in (3, 4, SQ - 5, SQ - 4):
                img[t][i] = img[i][t] = True
    return img


PTYPES = ['P', 'N', 'B', 'R', 'Q', 'K']


def dark_square(window):
    """Dotted dark-square background. window=True leaves a clear 22x22 middle for a piece.
    The corner gaps (top-left, bottom-right) are filled in separately where no label is."""
    img = blank()
    for y in range(SQ):
        for x in range(SQ):
            notch = (x < 5 and y < 7) or (x >= SQ - 5 and y >= SQ - 7)
            hole = window and 4 <= x < SQ - 4 and 4 <= y < SQ - 4
            if dots(x, y) and not notch and not hole:
                img[y][x] = True
    return img


def window_fill(piece):
    """Dots inside the clear window of a dark square, up to 1 pixel from the piece's
    outline. Drawn with dark_square(True) this gives the full dotted look around a piece.
    Same for both colours, as it depends only on the piece's shape."""
    off = (SQ - 20) // 2
    g = grid(PIECES[piece])
    sil = [[False] * SQ for _ in range(SQ)]
    for y in range(20):
        for x in range(20):
            sil[y + off][x + off] = g[y][x]
    mask = dilate(sil, 1)
    img = blank()
    for y in range(4, SQ - 4):
        for x in range(4, SQ - 4):
            notch = (x < 5 and y < 7) or (x >= SQ - 5 and y >= SQ - 7)
            if dots(x, y) and not mask[y][x] and not notch:
                img[y][x] = True
    return img


def sprite_list():
    """code -> bitmap. Pieces: code = p+6 (p = -6..6 signed type, 0..5 black, 7..12 white),
    drawn on top of the square background. 13 empty dark square, 14 dark square with a
    window for a piece, 26 cursor, 27 last-move corners, 28 selected, 29/30 corner dots."""
    out = {}
    for p in list(range(-6, 0)) + list(range(1, 7)):
        out[p + 6] = square_bitmap(PTYPES[abs(p) - 1], p > 0, False)
    for t in range(1, 7):                    # 16..21: dots round a pawn .. king
        out[15 + t] = window_fill(PTYPES[t - 1])
    out[13] = dark_square(False)
    out[14] = dark_square(True)
    out[26] = frame_bitmap()
    out[27] = corners_bitmap()
    out[28] = selected_bitmap()
    out[29] = corner_fill(top_left=True)
    out[30] = corner_fill(top_left=False)
    return out


def strips(img):
    """-> list of (row_offset, col_offset, bytes) with bit0 = top pixel."""
    h, w = len(img), len(img[0])
    res = []
    for j in range(0, h, 8):
        cols = []
        for x in range(w):
            b = 0
            for k in range(8):
                if j + k < h and img[j + k][x]:
                    b |= 1 << k
            cols.append(b)
        nz = [i for i, b in enumerate(cols) if b]
        if not nz:
            continue
        a, z = nz[0], nz[-1]
        res.append((j, a, bytes(cols[a:z + 1])))
    return res


# ---------------- 5x7 font ----------------
FONT_SRC = {
' ': ".....|.....|.....|.....|.....|.....|.....",
'!': "..#..|..#..|..#..|..#..|..#..|.....|..#..",
',': ".....|.....|.....|.....|.....|..#..|.#...",
'-': ".....|.....|.....|#####|.....|.....|.....",
'.': ".....|.....|.....|.....|.....|.....|..#..",
':': ".....|..#..|.....|.....|.....|..#..|.....",
'/': "....#|....#|...#.|..#..|.#...|#....|#....",
'<': "...#.|..#..|.#...|#....|.#...|..#..|...#.",
'0': ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
'1': "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
'2': ".###.|#...#|....#|...#.|..#..|.#...|#####",
'3': "####.|....#|....#|.###.|....#|....#|####.",
'4': "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
'5': "#####|#....|####.|....#|....#|#...#|.###.",
'6': "..##.|.#...|#....|####.|#...#|#...#|.###.",
'7': "#####|....#|...#.|..#..|.#...|.#...|.#...",
'8': ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
'9': ".###.|#...#|#...#|.####|....#|...#.|.##..",
'A': ".###.|#...#|#...#|#####|#...#|#...#|#...#",
'C': ".###.|#...#|#....|#....|#....|#...#|.###.",
'D': "####.|#...#|#...#|#...#|#...#|#...#|####.",
'E': "#####|#....|#....|####.|#....|#....|#####",
'H': "#...#|#...#|#...#|#####|#...#|#...#|#...#",
'I': ".###.|..#..|..#..|..#..|..#..|..#..|.###.",
'L': "#....|#....|#....|#....|#....|#....|#####",
'M': "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
'N': "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
'Q': ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
'P': "####.|#...#|#...#|####.|#....|#....|#....",
'R': "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
'S': ".####|#....|#....|.###.|....#|....#|####.",
'T': "#####|..#..|..#..|..#..|..#..|..#..|..#..",
'X': "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
'Y': "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
'a': ".....|.....|.###.|....#|.####|#...#|.####",
'b': "#....|#....|#.##.|##..#|#...#|#...#|####.",
'c': ".....|.....|.###.|#....|#....|#...#|.###.",
'd': "....#|....#|.##.#|#..##|#...#|#...#|.####",
'e': ".....|.....|.###.|#...#|#####|#....|.###.",
'f': "..##.|.#..#|.#...|###..|.#...|.#...|.#...",
'g': ".....|.####|#...#|#...#|.####|....#|.###.",
'h': "#....|#....|#.##.|##..#|#...#|#...#|#...#",
'i': "..#..|.....|.##..|..#..|..#..|..#..|.###.",
'k': "#....|#....|#..#.|#.#..|##...|#.#..|#..#.",
'l': ".##..|..#..|..#..|..#..|..#..|..#..|.###.",
'm': ".....|.....|##.#.|#.#.#|#.#.#|#...#|#...#",
'n': ".....|.....|#.##.|##..#|#...#|#...#|#...#",
'o': ".....|.....|.###.|#...#|#...#|#...#|.###.",
'p': ".....|.....|####.|#...#|####.|#....|#....",
'q': ".....|.....|.####|#...#|.####|....#|....#",
'r': ".....|.....|#.##.|##..#|#....|#....|#....",
's': ".....|.....|.###.|#....|.###.|....#|####.",
't': ".#...|.#...|###..|.#...|.#...|.#..#|..##.",
'u': ".....|.....|#...#|#...#|#...#|#..##|.##.#",
'v': ".....|.....|#...#|#...#|#...#|.#.#.|..#..",
'w': ".....|.....|#...#|#...#|#.#.#|#.#.#|.#.#.",
'y': ".....|.....|#...#|#...#|.####|....#|.###.",
'+': ".....|..#..|..#..|#####|..#..|..#..|.....",
}


def glyph(c):
    rows = FONT_SRC[c].split("|")
    assert len(rows) == 7 and all(len(r) == 5 for r in rows), c
    cols = [0]  # leading blank column (keeps first byte < 0x7F)
    for x in range(5):
        b = 0
        for y in range(7):
            if rows[y][x] == '#':
                b |= 1 << y
        cols.append(b)
    return bytes(cols)


def text_bytes(s):
    return b"".join(glyph(c) for c in s)


FONT_SRC.update({
    'B': "####.|#...#|#...#|####.|#...#|#...#|####.",
    'F': "#####|#....|#....|####.|#....|#....|#....",
    'W': "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    '#': ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
})


def tall_glyph(c):
    """5x7 glyph doubled in height: (top 6 bytes, bottom 6 bytes), leading blank column."""
    rows = FONT_SRC[c].split("|")
    top, bot = [0], [0]
    for x in range(5):
        col = 0
        for y in range(7):
            if rows[y][x] == '#':
                col |= 3 << (2 * y)
        top.append(col & 0xFF)
        bot.append(col >> 8)
    return bytes(top), bytes(bot)


def tall_bytes(s):
    return (b"".join(tall_glyph(c)[0] for c in s), b"".join(tall_glyph(c)[1] for c in s))


TINY = {
    '1': ".#.|##.|.#.|.#.|###", '2': "##.|..#|.#.|#..|###", '3': "##.|..#|.#.|..#|##.",
    '4': "#.#|#.#|###|..#|..#", '5': "###|#..|##.|..#|##.", '6': ".##|#..|###|#.#|###",
    '7': "###|..#|.#.|.#.|.#.", '8': "###|#.#|###|#.#|###",
    'a': "...|.##|#.#|#.#|.##", 'b': "#..|##.|#.#|#.#|##.", 'c': "...|.##|#..|#..|.##",
    'd': "..#|.##|#.#|#.#|.##", 'e': "...|.#.|###|#..|.##", 'f': ".##|#..|##.|#..|#..",
    'g': ".##|#.#|.##|..#|##.", 'h': "#..|##.|#.#|#.#|#.#",
}


def tiny_glyph(c):
    """3x5 coordinate label for a 5x7 corner patch: 5 columns, rows at bits 1..5."""
    rows = TINY[c].split("|")
    cols = [0]
    for x in range(3):
        b = 0
        for y in range(5):
            if rows[y][x] == '#':
                b |= 1 << (y + 1)
        cols.append(b)
    return bytes(cols + [0])
