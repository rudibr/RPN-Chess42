import os; os.environ['PRG'] = 'chess3.txt'
from harness import *
from sim42 import screenshot
UP, DOWN, LEFT, RIGHT, ENTER, BACK, EXIT, PM, ZERO, ONE, NINE = 20, 30, 24, 26, 13, 17, 33, 15, 34, 29, 21
DIG = {0: 34, 1: 29, 2: 30, 3: 31, 4: 24, 5: 25, 6: 26, 7: 19, 8: 20, 9: 21}
c = new_calc()
def press(*ks):
    for k in ks:
        c.keys.append(k); r = c.cont(); assert r == 'GETKEY', r
def goto(u):
    f, r = ord(u[0]) - 96, int(u[1]); cur = int(c.regs[83]); cf, cr = cur % 10, cur // 10 - 11
    press(*([RIGHT] * (f - cf) if f > cf else [LEFT] * (cf - f)), *([UP] * (r - cr) if r > cr else [DOWN] * (cr - r)))
def move(u):
    goto(u[:2]); press(ENTER); goto(u[2:]); press(ENTER)
def pos(): return calc_fen()
def calc_fen():
    b = chess.Board(None)
    names = {1: chess.PAWN, 2: chess.KNIGHT, 3: chess.BISHOP, 4: chess.ROOK, 5: chess.QUEEN, 6: chess.KING}
    for s in range(64):
        v = c.regs[sq42(s)]
        if abs(v) >= 1: b.set_piece_at(s, chess.Piece(names[int(abs(v))], v > 0))
    return b.board_fen()

# 1. castling by moving the king two squares (standard chess)
load(c, chess.Board("r3k2r/pppq1ppp/2n2n2/2bpp3/2BPP3/2N2N2/PPPQ1PPP/R3K2R w KQkq - 0 1")); c.regs[54] = D(0)
c.rtn = []; c.pc = list(c.globals['CHCON']); c.cont()
move('e1g1'); print("O-O by king two squares:", c.regs[127], c.regs[126], "white K/R on g1/f1:", abs(c.regs[127]) // 1 == 6 and abs(c.regs[126]) // 1 == 4)
# 2. castling by moving the king onto its rook
load(c, chess.Board("r3k2r/pppq1ppp/2n2n2/2bpp3/2BPP3/2N2N2/PPPQ1PPP/R3K2R w KQkq - 0 1")); c.regs[54] = D(0)
c.rtn = []; c.pc = list(c.globals['CHCON']); c.cont()
move('e1a1'); print("O-O-O by king onto rook: c1/d1 =", c.regs[123], c.regs[124])
# 3. +/- change sides at the start: calculator plays White
c = new_calc(); press(PM); print("after +/-: you =", c.regs[32], " side to move =", c.regs[5], " calculator moved:", m2uci(c.regs[54]))
screenshot(c, 't_swap.png')
# 4. 0 = play for me: two moves happen (yours by the calculator, then its reply)
c = new_calc(); press(ZERO); b = chess.Board(); print("after 0: side to move =", c.regs[5], "(1 = your turn again)", "last:", m2uci(c.regs[54]))
# 5. Chess960 #518 is the normal start; typing, backspace, enter
c = new_calc(); press(NINE, DIG[5], DIG[1], DIG[9], BACK, DIG[8]); screenshot(c, 't_entry.png'); press(ENTER)
print("960 #518 == standard:", calc_fen() == chess.Board().board_fen(), "status", c.regs[53])
# 6. a specific 960 position and the start screen
c = new_calc(); press(NINE, DIG[1], DIG[1], DIG[3], ENTER)
print("960 #113:", calc_fen() == chess.Board.from_chess960_pos(113).board_fen(), "status", c.regs[53]); screenshot(c, 't_960.png')
# 7. random 960 (ENTER with no digits) and out-of-range 960 refused
c = new_calc(); press(NINE, DIG[9], DIG[9], DIG[9], ENTER); print("999 refused, still typing:", c.regs[53] == 10)
press(BACK, BACK, BACK, ENTER); n = int(c.regs[1199]); print("random 960 #", n, calc_fen() == chess.Board.from_chess960_pos(n).board_fen())
# 8. clocks run for the side to move
c = new_calc(); move('e2e4'); print("clocks W/B (s):", round(float(c.regs[1196]), 1), round(float(c.regs[1197]), 1))
screenshot(c, 't_clock.png')
# 9. EXIT and continue
press(EXIT) if False else None
c.keys.append(EXIT); print("EXIT ->", c.cont(), repr(c.display[-1]), c.named)
c.rtn = []; c.pc = list(c.globals['CHCON']); print("CHCON ->", c.cont(), c.named)
