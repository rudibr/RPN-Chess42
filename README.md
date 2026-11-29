# RPN Chess42

A chess program for the **SwissMicros DM42**, written in HP-42S RPN. The board fills the full height of the DM42's 400×240 screen (GrMod 3), you move pieces with a cursor, and it plays both standard chess and **Chess960**, with a clock for each side.

![Screenshot](screenshot.png)

### Demo

![A game in progress](demo.gif)

*Recorded in the project's simulator at the DM42's native 400×240 resolution, with the program playing Black at level 2. White, the "human", opens with the Queen's Gambit (1.d4 d5 2.c4); the program accepts with 2...dxc4, and from move 3 White's moves come from Stockfish. All moves are entered with the cursor keys. Game: 1.d4 d5 2.c4 dxc4 3.Nf3 f5 4.e4 fxe4 5.Ng5 Qd5 6.Nc3 Qd6 7.Bxc4 Qb4 8.Bf7+ Kd8 9.a3 Qd6 10.Bxg8 Rxg8 11.Nf7+ Ke8 12.Nxd6+ exd6 13.Nd5 c6 14.Nc7+ Kf7 15.Nxa8 g5 16.Qh5+ Kf6 17.h4 gxh4 18.Qxh4+ Kf5 19.Qxh7+ Rg6 20.Qf7+ Rf6 21.g4+ Kxg4 22.Qh5#*

It needs a DM42 because of the GrMod graphics mode and the real-time clock, so it won't run on an original HP-42S.

## Requirements

- About 35 KB of free memory: roughly 14 KB of program and 1,201 registers.
- Uses registers R00–R1200 (SIZE 1201, set automatically) and flags 01–08, so save anything you need there first.

## Installation

1. Connect the DM42 by USB and copy [`CHESS.raw`](CHESS.raw) to its disk.
2. Load it with SETUP (Shift + 0) → File → Load Program → `CHESS.raw`.
3. Start a game with **XEQ "CHESS"**.

The file contains two programs:

- **CHESS** starts a new standard game.
- **CHCON** continues the current game.

If you had an earlier version loaded, delete it first with CLP, so there is only one CHESS program.

## Screen

The board fills the left of the screen, with coordinates printed in small figures inside the edge squares. The panel on the right shows:

| Line | Shows |
|---|---|
| 1 | Clocks: `W 01:15  B 00:45` (minutes:seconds used by each side) |
| 2 | `You: White   Level 2` |
| 3 | Status: Your move / Thinking... / Check! / Illegal move / Mate - I win / Mate - you win / Stalemate / Chess960 #nnn |
| 4 | `Move: e2-e4`: the piece you have selected and the cursor square |
| 5–12 | Key help |

## Controls

| Key | Action |
|---|---|
| 8 / 2 | cursor up / down |
| 4 / 6 | cursor left / right |
| ENTER | select piece, then select destination |
| ← | cancel selection |
| +/- | change sides (the calculator then plays your old colour) |
| 0 | the calculator plays your move for you, then replies |
| 1 | change level (1–3) |
| 9 | new Chess960 game |
| EXIT | quit (XEQ "CHCON" to continue) |

## Playing

- Move the cursor (thick frame) to your piece and press ENTER. The piece gets a dotted frame.
- Move the cursor to the target square and press ENTER again, and the calculator replies.
- Corner marks show the last move.
- To castle, move the king two squares, or move the king onto its own rook (the only way in Chess960, where the king may start anywhere).
- En passant is supported.
- Promotion is always to a queen.

## Chess960

Press **9**. The status line shows `Pos 0-959:`.

- Type a start position number (up to three digits) and press ENTER, for example 113. Number 518 is the normal starting position.
- Press ENTER without a number for a random position.
- ← deletes a digit, EXIT cancels.

The numbering is the standard Chess960 (Scharnagl) numbering. The status line shows `Chess960 #nnn` until the first move. Castling follows the Chess960 rules: the king ends on the g- or c-file and the rook next to it on the f- or d-file.

## Clocks

The clocks count the time each side has used. They are updated whenever the screen is redrawn (after every key press and every move), not continuously, because the program waits for a key with GETKEY. Time away from the program (after EXIT) is not counted, and the clocks stop when the game is over.

## Levels

- **1:** fast, a few seconds per move.
- **2:** default, stronger, slower.
- **3:** slow.

Thinking time is longer on battery than on USB power.

## Notes

- Don't press EXIT while it's thinking. That stops the program mid-search and scrambles the position, so you'd have to start a new game.
- There's no draw by repetition or 50-move rule.
- It plays sensibly and punishes blunders, but it's not a strong engine.

## How it works

### Search depth

The level is the number of half-moves (plies) searched in full:

| Level | Every move searched | Captures afterwards | Deepest line |
|---|---|---|---|
| 1 | 1 half-move | up to 4 more | 5 |
| 2 | 2 half-moves | up to 4 more | 6 |
| 3 | 3 half-moves | up to 4 more | 7 |

After the full-width part, a quiescence search follows only captures and queen promotions for up to 4 more half-moves, so the engine doesn't think it has won a piece that will simply be taken back. At any point in that phase a side may choose not to capture and take the position as it stands. Two shortcuts keep it fast:

- Captures that can't possibly bring the score up to the best result already found are skipped.
- Captures where a more valuable piece takes a less valuable one on a defended square (such as a queen taking a protected pawn) are skipped.

### Alpha-beta

The search is alpha-beta minimax in negamax form. The HP-42S can't comfortably run deep recursive subroutines, so the search runs as a loop that keeps its own record of each level in registers R220–R355.

Captures are searched first, ordered by "most valuable victim, least valuable attacker", then quiet moves. There's no iterative deepening, transposition table or killer moves.

### Other details

- **Legality:** moves are generated without first checking for check. A move that leaves its own king in check is caught one half-move later, when the opponent could capture the king, and it's rejected.
- **Castling:** encoded internally as "king takes own rook", which covers standard chess and Chess960 with the same code. The start squares of the king and rooks are kept in R37, R58 and R36.
- **Mates:** it prefers a faster mate when winning and tries to delay being mated.
- **Evaluation:** material (pawn 100, knight 300, bishop 320, rook 500, queen 900), plus small bonuses for knights, bishops and the queen near the centre, bonuses for advanced pawns, and a preference for keeping the king near the edge (sensible in the middlegame, weak in endgames).
- **Board:** 10×12 mailbox in registers R100–R219, with piece lists for fast move generation.
- **Program structure:** two programs. CHESS holds the engine; CHCON holds the graphics and controls. CHCON calls engine routines by setting flag 06, putting a service code in R38 and calling XEQ "CHESS", so only the two named labels appear in the catalog. Each program stays within the HP-42S limit of 115 local labels.

## Files

- [`CHESS.raw`](CHESS.raw): the program file to load onto the DM42.
- [`CHESS_listing.txt`](CHESS_listing.txt): the full RPN listing, with Free42-style line numbers (`0000 { n-Byte Prgm }`, then 0001, 0002, ... for each program) and comments (starting with `'`) describing each routine, register and flag. Picture data in strings is written as `[xHH]` byte codes (this project's own notation), so load the `.raw` file rather than pasting the listing into an encoder.
- [`tools/`](tools): Python sources that generate the program, plus a small HP-42S simulator used for testing.

`CHESS.raw` uses Free42's standard encoding. Decoding it with [DM42EncoderDecoder](https://github.com/rudibr/DM42EncoderDecoder) and encoding the result again gives the same bytes.

## Building and testing

Requires Python 3. The tests also need `python-chess`, and screenshots need `Pillow`.

```
cd tools
python3 build.py              # writes ../CHESS.raw and ../CHESS_listing.txt
python3 test_gen.py 1         # compares legal moves with python-chess
python3 test_make.py 1        # checks make/unmake keeps the position consistent
python3 test_960.py 1 all     # all 960 start positions, then random Chess960 games
python3 gplay2.py 1 2         # plays a game through the cursor keys at level 2
python3 gplay960.py 1         # plays a Chess960 game through the keys
python3 gtest4.py             # castling input, change sides, play for me, number entry, clocks
```

- `gen_listing.py`: engine (move generation, make/unmake, evaluation, search, Chess960 setup).
- `gen3.py`: graphical UI and the two-program assembly.
- `gfx.py`: piece sprites and fonts.
- `sim42.py`: simulator for the instruction subset used, plus the `.raw` encoder.
- `decode42.py`: `.raw` decoder used for the round-trip check.
- `annotate.py`: writes the commented listing (called by `build.py`).
- `make_gif.py`: records `demo.gif` (run `python3 gen3.py chess3.txt` first; uses Stockfish for White if installed).

## License

MIT. See [LICENSE](LICENSE).
