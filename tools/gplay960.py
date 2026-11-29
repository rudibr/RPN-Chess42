import os, sys, random; os.environ['PRG'] = 'chess3.txt'
from harness import *
UP, DOWN, LEFT, RIGHT, ENTER, NINE = 20, 30, 24, 26, 13, 21
DIG = {0: 34, 1: 29, 2: 30, 3: 31, 4: 24, 5: 25, 6: 26, 7: 19, 8: 20, 9: 21}
rnd = random.Random(int(sys.argv[1]))
c = new_calc()
def press(*ks):
    for k in ks:
        c.keys.append(k); r = c.cont(); assert r == 'GETKEY', r
def goto(u):
    f, r = ord(u[0]) - 96, int(u[1]); cur = int(c.regs[83]); cf, cr = cur % 10, cur // 10 - 11
    press(*([RIGHT] * (f - cf) if f > cf else [LEFT] * (cf - f)), *([UP] * (r - cr) if r > cr else [DOWN] * (cr - r)))
n = rnd.randrange(960)
press(NINE, *[DIG[int(d)] for d in str(n)], ENTER)
b = chess.Board.from_chess960_pos(n); b.chess960 = True
castles = 0
for i in range(60):
    legal = [m for m in b.legal_moves if not m.promotion or m.promotion == chess.QUEEN]
    cast = [m for m in legal if b.is_castling(m)]
    mv = rnd.choice(cast) if cast else rnd.choice(legal)
    castles += bool(cast)
    u = b.uci(mv, chess960=True)
    goto(u[:2]); press(ENTER); goto(u[2:4]); press(ENTER)
    assert c.regs[53] != 3, ("illegal?", u, b.fen())
    b.push(mv)
    if c.regs[31] == 0 or c.regs[53] in (5, 6, 7): break
    em = m2uci(c.regs[54]); m = chess.Move.from_uci(em)
    if b.piece_at(m.from_square).piece_type == chess.PAWN and chess.square_rank(m.to_square) in (0, 7): m.promotion = chess.QUEEN
    if b.piece_at(m.to_square) and b.piece_at(m.to_square).color == b.turn:   # calculator castled
        m = b.parse_uci(em)
    assert m in b.legal_moves, (em, b.fen())
    b.push(m)
    if b.is_game_over(): break
print("960 #", n, "moves", i + 1, "you castled", castles, "times; result", b.result(), "status", c.regs[53])
