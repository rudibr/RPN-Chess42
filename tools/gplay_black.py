"""Play a whole game as Black (after +/-) through the cursor keys on the flipped board."""
import os, sys, random; os.environ['PRG'] = 'chess3.txt'
from harness import *
UP, DOWN, LEFT, RIGHT, ENTER, SWAP = 20, 30, 24, 26, 13, 15
rnd = random.Random(int(sys.argv[1]))
c = new_calc()
def press(*ks):
    for k in ks:
        c.keys.append(k); r = c.cont(); assert r == 'GETKEY', r
def goto(u):                       # screen directions are reversed for Black
    f, r = ord(u[0]) - 96, int(u[1]); cur = int(c.regs[83]); cf, cr = cur % 10, cur // 10 - 11
    press(*([LEFT] * (f - cf) if f > cf else [RIGHT] * (cf - f)), *([DOWN] * (r - cr) if r > cr else [UP] * (cr - r)))
    assert int(c.regs[83]) == 110 + 10 * r + f
press(SWAP)
b = chess.Board(); b.push(chess.Move.from_uci(m2uci(c.regs[54])))
for i in range(60):
    legal = [m for m in b.legal_moves if not m.promotion or m.promotion == chess.QUEEN]
    mv = rnd.choice(legal); u = b.uci(mv, chess960=True)
    goto(u[:2]); press(ENTER); goto(u[2:4]); press(ENTER)
    assert c.regs[53] not in (3, 8), (u, b.fen())
    b.push(mv)
    if c.regs[31] == 0 or c.regs[53] in (5, 6, 7): break
    em = chess.Move.from_uci(m2uci(c.regs[54]))
    if b.piece_at(em.from_square).piece_type == chess.PAWN and chess.square_rank(em.to_square) in (0, 7): em.promotion = chess.QUEEN
    if b.piece_at(em.to_square) and b.piece_at(em.to_square).color == b.turn: em = b.parse_uci(m2uci(c.regs[54]))
    assert em in b.legal_moves, (em, b.fen()); b.push(em)
print("played as Black:", i + 1, "moves, status", c.regs[53], "you =", c.regs[32])
