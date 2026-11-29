"""Chess960: every start position number vs python-chess, then random games."""
import os, sys, random
os.environ.setdefault('PRG', 'chess3.txt')
from harness import *

def calc_board(c):
    R = c.regs; out = {}
    for s in range(64):
        v = R[sq42(s)]
        if abs(v) >= 1: out[s] = int(v)
    return out
def py_board(b):
    return {s: (1 if p.color else -1) * TYPE[p.piece_type] for s, p in b.piece_map().items()}

c = new_calc()
nums = range(960) if (len(sys.argv) > 2 and sys.argv[2] == 'all') else random.Random(1).sample(range(960), 60)
for n in nums:
    c.regs[35] = D(n); svc(c, 'Ch960')
    b = chess.Board.from_chess960_pos(n)
    assert calc_board(c) == py_board(b), n
    assert c.regs[8] == 15 and c.regs[5] == 1 and c.regs[6] == 0, n
    k = b.king(chess.WHITE); rooks = sorted(b.pieces(chess.ROOK, chess.WHITE))
    assert (c.regs[37], c.regs[36], c.regs[58]) == (sq42(k), sq42(rooks[0]), sq42(rooks[1])), n
print("start positions ok:", len(nums))

rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
npos = 0
for g in range(25):
    n = rnd.randrange(960)
    b = chess.Board.from_chess960_pos(n); b.chess960 = True
    c.regs[35] = D(n); svc(c, 'Ch960')
    for ply in range(80):
        saved = list(c.regs)
        mine = legal42(c)              # also checks make/unmake restores everything
        ref = legal_pc(b)
        if set(mine) != ref:
            print("MISMATCH", n, b.fen(), sorted(set(mine) - ref), sorted(ref - set(mine))); sys.exit(1)
        npos += 1
        if not ref: break
        # prefer castling moves when available, to exercise them
        legal = [m for m in b.legal_moves if not m.promotion or m.promotion == chess.QUEEN]
        cast = [m for m in legal if b.is_castling(m)]
        mv = rnd.choice(cast) if cast and rnd.random() < 0.7 else rnd.choice(legal)
        u = b.uci(mv, chess960=True)[:4]
        ms = {m2uci(m): m for m in gen_list(c)}
        c.regs[21] = ms[u]; svc(c, 'ChMAKE'); b.push(mv)
        # incremental state must equal a fresh load of the same position
        inc = (calc_board(c), c.regs[5], c.regs[7], c.regs[8], c.regs[9], c.regs[10], c.regs[6])
        keep = list(c.regs)
        load(c, b)
        fresh = (calc_board(c), c.regs[5], c.regs[7], c.regs[8], c.regs[9], c.regs[10], c.regs[6])
        if inc != fresh:
            print("STATE DIFF after", u, b.fen(), inc[1:], fresh[1:]); sys.exit(1)
        c.regs = keep
print("960 positions ok:", npos)
