# CHESS 47 — native chess for the SwissMicros DM42n

**CHESS47.pg5** is a stand-alone DMCP5 program written in C for the
SwissMicros **DM42n**. It replaces the calculator program (Free42) with a full
chess machine that has graphic pieces, a **tournament chess clock** (FIDE blitz 3+2, rapid 15+10, classical 90+30,
and more), a **thinking display** (the CPU's expected line, its search counts and its move on the board), Chess960,
10 levels (including **CRAZY**), save/load, PGN export, an on-screen **QR code** of the game, and USB serial output
through DMCP5 3.58's serial console (play Stockfish or Lichess with the calculator as your board). **Xiangqi** (Chinese chess) is built in, with the
same engine, and the whole program also runs in a browser (`web/chess47.html`).

The engine judges positions with a small **neural network** (NNUE, trained for this program, one for each game) and
knows the basic endgames exactly (king and pawn against king from a table; the mates with queen, rook, and bishop and
knight). Its strength runs from about 1100 (level 1) to about 2900 (level 9) on Stockfish's scale: see
[Strength](#strength-measured-against-stockfish).

Part of the "47" family of projects (almanac47, chess47, logic47, tide47 …).
This is the native C sister of the RPN `chess47` program for the C47.

![Chess 47 screens](docs/screens.png)

*A 15+10 game against level 4; level 9 thinking (its expected line, the counts, its move marked); Chess960 with the
clock OFF (each side's time used); the CRAZY level.*

### New in v1.7: DMCP5's serial console, the MODE list, figurines

**Chess 47 v1.7 needs DMCP5 3.58 or later** ([Install](#install-on-the-dm42n)): an older DMCP5 refuses to load it.
Keep v1.6 for older firmware.

- **USB through DMCP5's own serial console** (DMCP5 3.58, the official SDK headers) instead of Chess 47's own
  TinyUSB driver, which is gone. **SHIFT 0 → USB serial console** has its switches: the console, the screen, keys,
  printf, IR printer; the choice is kept with the game. The moves, the bridges to Stockfish and Lichess and
  `tools/dm42view.py` work as before. See [The USB](#the-usb-dmcp5s-serial-console-dmcp5-358-and-later).
- **MODE opens a list** on the soft keys (F1 You vs CPU, F2 2 players, F3 CPU vs CPU, F4 You vs USB, F5 CPU vs USB,
  F6 Cancel): nothing changes until you choose, so stepping past *You vs USB* no longer turns the USB on.
- **The CPU vs CPU demo waits for ENTER** (after MODE, NEW, a resumed game); ENTER pauses it and stops its clock.
  See [Soft keys](#soft-keys).
- **Figurines in the move list**: the pieces drawn in place of N B R Q K (`♘f3`, `e8=♕+`); PGN and the USB keep
  the letters. See [The move list](#the-move-list).
- Fixed: with the clock **OFF** (each side's time used, counting up) a side at 0:00 used no longer loses on time.
- The same in Xiangqi (MODE, the demo) and in the web version.

### New in v1.6: endgame knowledge (chess)

The network plays the middlegame well but did not know how to finish a few basic endgames. Chess 47 now has rules
for them (levels 4–9):

- **King and pawn against king**: a 24 KB table of every position (`src/kpk.h`, made by `tools/kpk_gen.c` and
  checked against Stockfish), so it knows exactly which ones win and which are draws.
- **King and queen, or rook, against king**: the bare king is driven to the edge and mated.
- **King, bishop and knight against king**: the king is driven to a corner of the bishop's colour, the hardest of the
  basic mates.
- Material that cannot force mate (one minor piece, two knights) counts as a draw, so it is no longer traded into.

Won positions converted against Stockfish's defence before the 50-move rule (`test/endgames.py`, 50k nodes a move):

| | v1.5 | v1.6 |
|---|---|---|
| King and pawn | 15 / 20 | **30 / 30** |
| Bishop and knight | 1 / 20 | **30 / 30** |
| Queen, rook | — | **60 / 60** |

The search's pruning margins were also tested on the network's scale (×0.7 to ×2): the current ones were the best, so
they stay.

Every level was measured again ([Strength](#the-levels-v16-november-2026)): in chess from about 1120 (level 1) to
about 2920 (level 9) on Stockfish's scale.

### New in v1.5: neural-network evaluation (NNUE), chess and Xiangqi

Both games now judge positions with a small neural network instead of the hand-written evaluation: the pieces on
the board, as seen by each side, feed 128 hidden values per side, which are kept up to date move by move during the
search (an "efficiently updatable" network). The weights are int16 constants in flash: 196 KB for chess
(`src/nnue_chess.h`), 323 KB for Xiangqi (`src/nnue_xq.h`).

They were trained on the PC (`tools/nnue/`, PyTorch on the GPU) from Chess 47's own games, about 8.5 million chess
positions and 9.5 million Xiangqi positions, each scored by Stockfish or Pikafish at depth 8 and by the game's
result. The training data comes from engine self-play only.

Against the hand-written evaluation (400 games each, `test/ab.py`):

| | equal nodes (25k) | equal time (20 ms a move) |
|---|---|---|
| Chess | **+134 Elo** (95%: +101 .. +169) | **+165 Elo** (+131 .. +202) |
| Xiangqi | **+453 Elo** (+399 .. +526) | **+467 Elo** (+411 .. +545) |

Levels 1–3 would also have become 120–330 Elo stronger, so they keep the hand-written evaluation and play as in
v1.4. The web version has the same networks, node for node (the page grows to 880 KB).

### New in v1.4: stronger engines (chess and Xiangqi)

The search that both games share was improved. Each change was kept only if it won in A/B matches of hundreds of
games (`test/ab.py`, the calculator's 1 MB hash table):

- aspiration windows at the root;
- losing captures ordered last and skipped in the quiescence search;
- late move reductions from a table (by depth and move number), adjusted by the history;
- history with penalties for the quiet moves that failed;
- the hash table probed in the quiescence search, plus mate distance pruning;
- in chess, the hash table in buckets of two entries.

Against v1.3 (800 games at equal time, 400 at the higher levels' node budget):

| | equal time (~ level 6) | 100k nodes (~ level 8 on USB power) |
|---|---|---|
| Chess | **+81 Elo** (±22) | **+85 Elo** (±30) |
| Xiangqi | **+49 Elo** (±22) | **+94 Elo** (±30) |

Levels 1–3 search only 1–3 plies with random noise, so the changes affect them little. The web version has the same
engines, node for node (`test/test_web.js`, `test/test_web_xq.js`).

### New in v1.3: Puzzles 47

**SHIFT 4** opens **Puzzles 47**: 47 chess problems, as a newspaper printed them: *White to play and mate in 3*,
*Black to play and win*, *White to play and draw*. Opening traps, the finishes of famous old games (the Opera Game,
the Immortal, the Evergreen), and composed problems and endgame studies whose authors died more than 70 years ago
(Loyd, Turton, Taverner, Shinkman, Heathcote, Stamma, Philidor, Saavedra, Réti, Rinck, Kubbel,
Liburkin...). Your game waits meanwhile, its clock stopped. See [Puzzles 47](#puzzles-47).

### New in v1.2

(v1.2.1: the thinking display's expected line always complete; this manual and the screenshots updated.)

* **Tournament clock**: OFF, 1+0, 3+2, 5+3, 10+5, 15+10, 25+10, 90+30. A clock can't be refilled during a game: there
  CLOCK only stops it (pressed twice); OFF counts each side's time used. Chess and Xiangqi each keep their own
  clock (SHIFT F1). See [The clock](#the-clock).
* **Thinking display** (SHIFT F6): while the CPU thinks, its expected line, positions searched and speed, and its
  move marked on the board. See [The thinking display](#the-thinking-display). The search plays exactly as in v1.1.
* The same in Xiangqi and in the web version, which now also keeps both games' clocks when the page is closed.

## Install on the DM42n

**Chess 47 needs DMCP5 3.58 or later** (the firmware with the USB serial console, program interface IFC 3.18). An
older DMCP5 refuses to load the program. To update, download the DM42n firmware
(`DMCP5_flash_<DMCP version>_DM42-<version>.bin`, 3.58 or later) from the SwissMicros web site (Technical → DM42),
copy it to the calculator disk and load it from the DMCP menu, as SwissMicros describes. Chess 47 v1.6 and earlier
also run on older DMCP5: they had their own USB driver (TinyUSB).

1. **Back up the calculator disk first** (connect USB, copy everything).
2. Copy `release/CHESS47.pg5` to the root of the calculator's USB disk.
   Also keep the current `DM42-x.yy.pg5` from SwissMicros there, so you can go back.
3. Open the DMCP menu: **SETUP → System → Run DMCP**, or press **RESET while holding F1**.
4. Choose **Load program → CHESS47.pg5**.

To return to Free42: in Chess 47 press **SHIFT 0 (SETUP) → System**, or use
**RESET+F1**, then **Load program → DM42-x.yy.pg5**.

> DMCP5 holds one program at a time, so loading Chess 47 replaces Free42 until you
> load the DM42 program again. Your state files on the disk are not touched.

## Puzzles 47

![Puzzles 47: Loyd's Charles XII (1859), and the Opera Game solved](docs/puzzles.png)

**SHIFT 4** puts your game aside (its clock stopped) and shows a puzzle; SHIFT 4 again, or **EXIT**, brings the game
back as it was. The board turns to the side that plays. The panel shows the puzzle's number (`*` once solved), its
title, and the task: **White to play and mate in 3**, **Black to play and win**, **White to play and draw**.

| F1 | F2 | F3 | F4 | F5 | F6 |
|---|---|---|---|---|---|
| PREV | NEXT | HINT | SOLVE | RETRY | EXIT |

* Play your move with the cursor as in a game; the calculator answers with the defence and checks each of your moves.
  A wrong one is taken back (**Not the solution**, or **No mate: try again**); **←** takes your last move back.
* **Mates**: any move that still mates in the moves left is right, not only the published one. The calculator proves
  it: it tries every defence (a small exact mate solver), and for a long proof it asks the search. The defence
  plays the published line while you follow it, otherwise the longest resistance it finds.
* **Studies** (win / draw): the published move at once; another move if a short search finds it keeps the result.
  Solved after the published line's moves (or a mate, or a draw in a draw study).
* **HINT**: first the piece to move, a second press the move. **SOLVE** plays the solution. **RETRY** starts again.
* Your progress (the puzzle shown, the ones solved) is kept in `/CHESS47/PUZZLES.TXT`. Switching the calculator off
  in the puzzles keeps your game (`AUTO.TXT`), not the puzzle.
* The web version has them too (Shift+4), its progress kept in the browser.

Every puzzle is checked by `make puzzle-test` (`tools/puzzles_check.py`, python-chess and Stockfish): a mate in
exactly *n* with one first move only, a study's first move the only one that wins (or draws), and the solution's line
keeping the result. Problems with a second solution (a *cook*) were left out. `test/test_puzzles.py` (the simulator)
and `test/test_web_puzzles.py` (the web, Playwright) play them.

The positions are in the public domain: composed problems and studies whose authors died more than 70 years ago,
and positions from famous old games and opening traps (game moves are facts, not works). Four of them tell
**Loyd's story of Charles XII at Bender** (1859): the king announces mate in 3; a Turkish bullet knocks his knight off
the board, and he mates in 4 without it; a second bullet takes a pawn: mate in 5; and Amelung's version (1900), the
rook hit instead of the knight: mate in 6.

| # | Puzzle | To play | # | Puzzle | To play |
|---:|---|---|---:|---|---|
| 1 | Fool's mate | Black, mate in 1 | 25 | Loyd: the second bullet | White, mate in 5 |
| 2 | Scholar's mate | White, mate in 1 | 26 | Amelung 1900: no rook | White, mate in 6 |
| 3 | Smothered mate (Caro-Kann) | White, mate in 1 | 27 | T. Taverner, 1889 | White, mate in 2 |
| 4 | Kieninger trap (Budapest) | Black, mate in 1 | 28 | G. Heathcote, 1905 | White, mate in 2 |
| 5 | Halosar trap (Blackmar-Diemer) | White, mate in 1 | 29 | H. Turton, 1856 | White, mate in 3 |
| 6 | Legall - Saint Brie, 1750 | White, mate in 2 | 30 | W. Shinkman, 1910 | White, mate in 3 |
| 7 | Morphy: the Opera Game, 1858 | White, mate in 2 | 31 | Loyd 1903: Steinitz Gambit | White, mate in 3 |
| 8 | Greco - NN, 1620 | White, mate in 2 | 32 | The Evergreen Game, 1852 | White wins |
| 9 | Fishing Pole trap (Ruy Lopez) | Black, mate in 2 | 33 | The Evergreen Game, 1852 | White, mate in 4 |
| 10 | Stafford Gambit trap | Black, mate in 2 | 34 | Paulsen - Morphy, 1857 | Black wins |
| 11 | P. Morphy, about 1850 | White, mate in 2 | 35 | Lasker - Bauer, 1889 | White wins |
| 12 | Elephant trap (Queen's Gambit) | Black wins | 36 | Ed. Lasker - Thomas, 1912 | White, mate in 7 |
| 13 | Noah's Ark trap (Ruy Lopez) | Black wins | 37 | Loyd 1861: Excelsior | White, mate in 5 |
| 14 | Siberian trap (Smith-Morra) | Black wins | 38 | Saavedra & Barbier, 1895 | White wins |
| 15 | Magnus Smith trap (Sicilian) | White wins | 39 | R. Reti, 1921 | White draws |
| 16 | Tarrasch trap (Ruy Lopez) | White wins | 40 | R. Reti, 1928 | White draws |
| 17 | Lasker trap (Albin) | Black wins | 41 | Lasker & Reichhelm, 1901 | White wins |
| 18 | The pawn breakthrough | White wins | 42 | A. D. Philidor, 1777 | White wins |
| 19 | Ph. Stamma, 1737 | White, mate in 3 | 43 | Lasker - Tarrasch, 1914 | White draws |
| 20 | NN - Greco, 1620 | Black, mate in 3 | 44 | Yates - Marshall, 1929 | Black draws |
| 21 | The Immortal Game, 1851 | White, mate in 3 | 45 | H. Rinck, 1950 | White wins |
| 22 | Reti - Tartakower, 1910 | White, mate in 3 | 46 | L. Kubbel, 1922 | White wins |
| 23 | Loyd 1859: Charles XII | White, mate in 3 | 47 | M. Liburkin, 1931 | White wins |
| 24 | Loyd: the first bullet | White, mate in 4 | | | |

## Xiangqi (Chinese chess), experimental

**SHIFT** opens the game menu, the same in both games: **F1 XIANGQI / CHESS** switches games (each keeps its
own, with its clock), **F2 PIECES** the pieces' style, **F3 ZOOM**, **F4 RESIGN**, **F5 DRAW**, **F6 THINK** the thinking
display. Xiangqi has the same search as chess
(the shared `src/search.inc`), the same levels, clock and modes (you vs CPU, 2 players, CPU vs CPU), soft keys and
zoom; moves in WXF notation (C2=5, H8+7). The pieces (**×** or SHIFT F2): the traditional characters (Red
帥仕相傌俥炮兵, Black 將士象馬車砲卒, from Noto Sans CJK, thinned to one-pixel strokes), symbols (crown, shield,
elephant, horse, chariot, cannon, soldier: Red grey, a dithered fill, Black white on the disc), or the WXF letters
K A E H R C P. In chess, **×** shows the pieces as letters.

| Normal (soft keys) | Zoom (+ / −) |
|---|---|
| ![Xiangqi](docs/xiangqi_characters.png) | ![zoom](docs/xiangqi_zoom.png) |
| ![symbols](docs/xiangqi_symbols.png) | ![SHIFT: the game menu](docs/xiangqi_menu.png) |

Soft keys in Xiangqi: page 1 NEW LEVEL FLIP UNDO HINT, page 2 PIECES CLOCK SIDE, page 3 CHESS MODE INFO.

From level 4 the CPU plays from an **opening book** of the classical openings (中炮 central cannon against 屏風馬
screen horses, 順炮 and 列炮, 反宮馬, 飛相 elephant, 仙人指路 pawn, 起馬 horse, 過宮炮), a random line each game.
At level CRAZY the crazy face shows, as in chess.

**SHIFT 7** (七, seven) sets up **七星聚會, the Seven Stars Gathering**: the "king of the endgames", the most famous of
the four great classical compositions (江湖四大名局), as 竹香齋 printed it in 1801. Each side has seven pieces, and
Red moves first. It looks like an easy win for Red, but one wrong move and Black mates. With the best play it is a
draw. The famous line starts 炮二平四 卒5平6 兵四進一 將6進1 俥三進八 (C2=4 P5=6 P4+1 K6+1 R3+8).

![Seven Stars](docs/xiangqi_seven.png)

- The rules: palace, river, the horse's leg and the elephant's eye, the cannon's screen, the facing generals; no
  legal move loses (stalemate too); repetition is a draw (the real perpetual check / chase rules are not modelled);
  60 moves without a capture a draw.
- Checked: perft from the start = the published counts (44, 1 920, 79 666, 3 290 240, 133 312 995), and perft and
  WXF on 120 random positions = Fairy-Stockfish (`make xq-test`, with pyffish: on Arch in a venv,
  `python -m venv ~/opt/venv-xq && ~/opt/venv-xq/bin/pip install pyffish`, then `make xq-test PYTHON=~/opt/venv-xq/bin/python`;
  or without Python modules, perft only, against Pikafish: `make xq-test XQ_ENGINE=~/opt/Pikafish/src/pikafish`).
- Not yet: Xiangqi over USB (Pikafish, Pychess), SAVE / LOAD; the strength not measured (Pikafish matches to come).
- The pieces are made by `tools/xq_pieces.py` (Pillow, Noto Sans CJK, DejaVu Sans) into `src/xq_pieces.h`.

## Keys

| Key | Action |
|---|---|
| **8 / 2 / 4 / 6** (and ▲ ▼) | move the cursor up / down / left / right |
| **7 9 1 3** | move the cursor diagonally |
| **ENTER** or **5** | select a piece / play the move |
| **EXIT** | cancel the selection; while the CPU thinks: *move now* |
| **←** (backspace) | take back (two plies vs the CPU) |
| **F1…F6** | soft keys (3 pages, `>>` switches page) |
| **+** or **−** | zoom: the board the full screen height (30 px squares), the soft keys hidden (they still work); again: the normal view |
| **SHIFT** | the game menu on the soft keys (also in the zoom): F1 XIANGQI / CHESS, F2 PIECES, F3 ZOOM, F4 RESIGN, F5 DRAW, F6 THINK; **SHIFT 7** the Seven Stars (Xiangqi) |
| **×** | the pieces: figures / letters (Xiangqi: characters / symbols / letters) |
| **SHIFT EXIT** | power off. The game is autosaved and resumed at power on |
| **SHIFT 0** | setup: time/date, beep, USB disk, **USB serial console**, **System**, About |
| **SHIFT ←** | resign at once |
| **SHIFT F4** RESIGN | resign (press SHIFT F4 twice). Against the CPU you resign; with 2 players the side to move |
| **SHIFT F5** DRAW | offer a draw. The CPU accepts when it is worse, or from move 20 when it is not better. With 2 players the other side sees **ACCEPT** on F5 on its turn (press twice); a move declines |
| **NEW** in a game | against the CPU an unfinished game counts as resigned: NEW twice (the result shows), NEW again for the next game |
| **SHIFT 4** | **Puzzles 47**: the chess problems ([below](#puzzles-47)); SHIFT 4 or EXIT again: back to your game |
| **SHIFT Σ+** | info screen |
| **SHIFT F6** THINK | the CPU's thinking shown / hidden ([below](#the-thinking-display)) |

Castling: select the king, then press on the **rook**. In classic games you can
also press on the king's destination square. Promotion asks Queen/Rook/Bishop/Knight.

### Soft keys

| Page | F1 | F2 | F3 | F4 | F5 | F6 |
|---|---|---|---|---|---|---|
| 1 | NEW | LEVEL | FLIP | UNDO | HINT | >> |
| 2 | 960 | CLOCK | SIDE | SAVE | LOAD | >> |
| 3 | PGN | MODE | QR | USB | INFO | >> |

* **LEVEL**: CRAZY (random legal moves, with the crazy emoticon), then 1–3 (fixed shallow
  depth plus randomness, the simpler hand-written evaluation) and 4–9 (0.5 s → 30 s per move, the neural network
  and the endgame rules). Levels 4+ use a small opening book. The estimated rating of each level is in
  [Strength](#strength-measured-against-stockfish).
* **960**: type a Chess960 position number 0–959 and press ENTER. ENTER alone picks a random one.
  NEW then deals another random 960 position.
* **CLOCK**: the time control, before the first move; during a game it stops the clock ([below](#the-clock)).
* **MODE** opens a list on the soft keys: **F1** You vs CPU, **F2** 2 players, **F3** CPU vs CPU demo, **F4** You vs USB,
  **F5** CPU vs USB (below); **F6** Cancel (or EXIT). Nothing changes until you choose; the status line shows the
  mode in use. In Xiangqi the list has the first three. **SIDE** swaps colours.
* **CPU vs CPU demo** waits for **ENTER** (or R/S) before the first move: after MODE, NEW, a game resumed or the
  calculator switched on, the status line says *Demo: ENTER to start*. ENTER during the demo pauses it (the move
  being thought about is not played, and the clock stops); ENTER again goes on.

![MODE: the list on the soft keys, then F3: the demo waits for ENTER](docs/mode.png)

*MODE opens the list (the status line shows the mode in use); F3 picks the demo, which waits for ENTER.*
* **SAVE/LOAD**: `/CHESS47/GAME.TXT`. **PGN** writes `/CHESS47/GAME.PGN`
  (with `[Variant "Chess960"]` and `[FEN]` tags when needed).
* **QR**: shows the game as a QR code. Scan it with your phone and paste it into the
  lichess analysis board.
* **USB**: turns the USB serial port on. Every move is sent as UCI text (see below), and every screen as a frame for `tools/dm42view.py` (the screen in your terminal).

### The clock

![CLOCK during a game: the question, then the time used](docs/clock.png)

* **The controls** (minutes + seconds added after each move): OFF, 1+0, 3+2, 5+3, 10+5, 15+10, 25+10, 90+30. 3+2 is
  FIDE's World Blitz control, 15+10 FIDE's World Rapid, 90+30 the usual classical one; 1+0 is bullet. Shown at the
  top left (W / B, or R / B in Xiangqi); under 10 s with tenths; an hour or more as 1:30:00.
* **When it runs**: from the first move (the first move is free), for both sides: the CPU's clock runs while it
  thinks, and it plans its time to fit. It pauses while the calculator is off. A flag that falls loses the game.
* **Before the first move** CLOCK (soft-key page 2) cycles the controls freely.
* **During a game** CLOCK only stops the clock: the first press asks **Stop clock? CLOCK** (the clock keeps
  running; any other key cancels), the second shows **Clock stopped** and turns each side's time left into its
  time used so far, counting up from there. A clock can't be set again or refilled in the same game: CLOCK then
  says **Clock: set at NEW**, as it does when the game is over. Not in the USB modes (there the PC or Lichess keeps
  the time).
* **OFF**: the title until the first move, then each side's **time used**, counting up; nobody loses on time.
  SAVE / LOAD and the autosave keep it.
* **Chess and Xiangqi each keep their own clock** (its control, its times, stopped or not): SHIFT F1 puts one game
  aside with its clock waiting and brings the other back as it was.
* Games saved by v1.1 load with the control at the same place in the list (5+0 becomes 5+3, 10+0 10+5, 30+0
  25+10, 60+0 90+30) and their clocks' time left as it was.

### The thinking display

![level 9 thinking: chess and Xiangqi](docs/thinking.png)

While the CPU thinks (levels 1–9, and HINT), after each depth of its search:

* the status line: the **depth**, its **best move**, the **score** (`d14 e6 +0.30`: pawns, its own point of view;
  `M3` a mate in 3);
* under it, the **expected line**: its move, your reply, its answer … up to 12 moves on two lines (SAN in chess,
  WXF in Xiangqi);
* the **counts**: positions searched, positions a second, time (`8.6M  1.3M/s  6.5s`);
* its **move marked on the board**, with the HINT's frames.

When it has moved, the panel shows the moves again. **SHIFT F6 THINK** hides it (the status line only, as in v1.1)
or shows it again; saved games keep the choice. EXIT, ENTER or 5 still make it move at once.

The line is the search's main line, kept in a small table of its own (`PVE` in `src/engine_common.h`): the search
looks at the same positions and plays the same moves as in v1.1 (`test/bench_chess.txt` unchanged). The counts are
the calculator's own: about 19 000 positions a second on USB power, about half on battery (80 MHz). The pictures
come from the PC simulator, so their counts are a PC's.

### The move list

![the move list with figurines: normal and zoomed](docs/figurines.png)

The panel lists the game's last moves in SAN with **figurines**: the knight, bishop, rook, queen and king are drawn
as small pieces in place of their letters (`♘f3`, `♗xf8`, `e8=♕+`). They are bitmaps of their own (10×13,
`src/figurines.h`), standing on the text's baseline, hollow in White's column and solid in Black's (`♘f3 ♞c6`),
the same on the calculator and in the browser. Everything
else keeps the letters: PGN, the saved games, the USB lines, the status line (**Hint:
Nf3**) and the thinking display's expected line.

## Messages

The status line always shows the game's state first: **CHECK!** (on a black bar) as soon as a king is attacked, even
while the computer thinks. At the end the status line says what happened and the result, on a black bar, and the
board stays in view: **Checkmate 1-0**, **Stalemate 1/2**, **50 moves 1/2**, **No material 1/2**, **Repetition 1/2**,
**Draw agreed 1/2**, **W flag fell 0-1**, **B resigns 1-0**. With USB on, the result also goes to the PC as a
`result 1-0 ...` line.

![checkmate, check, no mating material](docs/messages.png)

The status line also answers the keys: **Clock 15+10** (CLOCK before the first move), **Stop clock? CLOCK**,
**Clock stopped**, **Clock: set at NEW** (CLOCK during a game), **Thinking shown** / **Thinking hidden** (SHIFT F6),
**Level 9**, **Hint: Nf3**, **Book: e5** (an opening book move), **Thinking...** until the first depth is done.

## Strength (measured against Stockfish)

### The levels (v1.6, November 2026)

Each level of the PC build against **Stockfish** (chess) or **Fairy-Stockfish** (Xiangqi) at a fixed `UCI_Elo`, 100 ms
a move, 40 games (Xiangqi 30) per match from random openings with both colours. Each level searched the nodes the
DM42n would search in its time on USB power (~19k nodes/s, an estimate: the network's speed on the calculator is not
measured yet). The rating is the maximum-likelihood fit over the level's matches. Scripts: `test/match.py --level`,
`test/xq_match.py --level`.

**Chess:**

| Level | Search | Nodes/move | Results vs Stockfish (`UCI_Elo`: +W =D −L) | Est. Elo (95%) |
|---|---|---:|---|---:|
| 1 | 1 ply + noise, hand-written eval | — | 1320: +8 =3 −29 | **~1120** (980–1240) |
| 2 | 2 plies + noise, hand-written eval | — | 1320: +16 =6 −18 | **~1300** (1190–1410) |
| 3 | 3 plies + noise, hand-written eval | — | 1320: +32 =3 −5, 1600: +21 =1 −18 | **~1620** (1530–1710) |
| 4 | 5 plies, 0.5 s | 9 500 | 1600: +34 =1 −5, 2000: +27 =4 −9 | **~2100** (2000–2210) |
| 5 | 1 s | 19 000 | 1900: +33 =4 −3, 2300: +26 =5 −9 | **~2400** (2300–2510) |
| 6 | 2.5 s | 47 500 | 2100: +31 =4 −5, 2500: +19 =8 −13 | **~2500** (2400–2590) |
| 7 | 5 s | 95 000 | 2300: +26 =7 −7, 2700: +18 =15 −7 | **~2680** (2590–2780) |
| 8 | 10 s | 190 000 | 2400: +27 =7 −6, 2800: +17 =12 −11, 3000: +4 =9 −27 | **~2770** (2690–2840) |
| 9 | 30 s | 570 000 | 2500: +32 =5 −3, 2900: +12 =14 −14, 3100: +10 =9 −21 | **~2920** (2840–2990) |

**Xiangqi** (on Fairy-Stockfish's scale, which is not a Xiangqi rating: see the notes below the older tables):

| Level | Nodes/move | Results vs Fairy-Stockfish (`UCI_Elo`: +W =D −L) | Est. |
|---|---:|---|---:|
| 1 | — | 900: +13 =0 −17, 1300: +9 =1 −20 | ~980 |
| 2 | — | 1300: +19 =1 −10, 1700: +15 =0 −15 | ~1570 |
| 3 | — | 1700: +20 =0 −10, 2100: +1 =1 −28 | ~1760 |
| 4 | 9 500 | 2000: +26 =0 −4, 2400: +28 =0 −2 | above 2400 |
| 5 | 19 000 | 2200: +30 =0 −0, 2600: +25 =2 −3 | above 2600 |
| 6–9 | 47 500 – 570 000 | 2600–2850: 87–98% each | **above 2850**, its strongest limited setting |

From level 4 the Xiangqi engine wins almost every game even against Fairy-Stockfish's strongest `UCI_Elo` (2850), so
this scale cannot rank levels 4–9 any more.

Read the numbers with care:
* Stockfish's `UCI_Elo` is calibrated at longer time controls; at 100 ms a move it plays below its nominal rating, so
  the chess ratings are probably **optimistic by 100–200 points**.
* The node budgets assume ~19k nodes/s on the DM42n on USB power; on battery (about half the speed) a level plays
  roughly like the level below it.
* 40 games give about ±100 Elo at 95%.

### Earlier measurements (v1.1)

**v1.1 updated (November 2026): a stronger search for both games, and a new Xiangqi evaluation.** Measured against the
first v1.1 with the same
node budget per move (random openings, both colours; `test/match.py --opponent`, `test/xq_match.py --full
--opp-nodes`):

| Change | Game | Nodes/move | Result vs the first v1.1 | Score | ≈ Elo |
|---|---|---:|---|---:|---:|
| reverse futility, futility and late-move pruning (`src/search.inc`) | chess | 30 000 | +65 =21 −14 | 76% | +195 |
| the same | chess | 100 000 | +23 =9 −8 | 69% | +135 |
| new evaluation: mobility, attack on the general, central cannon, cannon/horse by phase | Xiangqi | 30 000 | +71 =15 −14 | 79% | +225 |
| the new evaluation, at equal **time** (it costs 1.36× a node) | Xiangqi | 30 000 vs 41 000 | +62 =13 −25 | 69% | +135 |
| the pruning, on top | Xiangqi | 30 000 | +62 =16 −22 | 70% | +150 |
| **all of it, at equal time** | **Xiangqi** | 30 000 vs 41 000 | **+80 =12 −8** | **86%** | **+310** |

Also fixed: the null move could let a child node write over its parent's move list (a stale offset), a rare
wrong move in both games. The tables below were measured with the first v1.1; the update is stronger in both games.


Chess 47 (PC build, same engine) against **Stockfish 16** with `UCI_LimitStrength`
at a fixed `UCI_Elo` and 100 ms per move. Chess 47 got a **fixed node budget** per move
to imitate the calculator's speed. Each match is 20 games with alternating colours
and varied openings (random start positions for Chess960). Script: `test/run_matches.sh`.

| Imitates on the DM42n | Nodes/move | vs Stockfish | Result | Score | Est. Elo |
|---|---:|---:|---|---:|---:|
| level 6–7, battery (80 MHz) | 25 000 | 1600 | +15 =2 −3 | 80% | ~1840 |
| level 6–7, battery (80 MHz) | 25 000 | 2000 | +5 =4 −11 | 35% | ~1890 |
| level 7–8, USB power (160 MHz) | 100 000 | 2000 | +13 =4 −3 | 75% | ~2190 |
| level 7–8, USB power (160 MHz) | 100 000 | 2400 | +6 =6 −8 | 45% | ~2365 |
| **Chess960**, USB power | 100 000 | 2200 | +4 =7 −9 | 38% | ~2110 |
| level 9 (30 s), USB power | 400 000 | 2400 | +7 =8 −5 | 55% | ~2435 |

**Level 9 again (November 2026, `--level 9`, Stockfish on Arch Linux):**

| Imitates on the DM42n | Nodes/move | vs Stockfish | Result | Score | Est. Elo (95%) |
|---|---:|---:|---|---:|---:|
| level 9, USB power | 400 000 | 2200 | +9 =6 −5 | 60% | ~2270 (2145–2418) |
| level 9, USB power | 400 000 | 2400 | +11 =3 −6 | 62% | ~2489 (2351–2663) |
| level 9, USB power, **60 games** | 400 000 | 2400 | +36 =11 −13 | 69% | ~2540 (2462–2636) |
| **level 9, USB power: all 100 games** | 400 000 | 2200 + 2400 | 66 / 100 | 66% | **~2480 (±75)** |
| level 9, battery | 300 000 | 2200 | +9 =2 −9 | 50% | ~2200 (2046–2354) |
| level 9, **Chess960**, USB power | 400 000 | 2200 | +12 =3 −5 | 68% | ~2330 (2192–2518) |

The combined line is the maximum-likelihood rating over the three matches (100 games). To repeat:
`python3 test/match.py --level 9 --nodes 400000 --elo 2400 --games 60`.

**Xiangqi** (November 2026): the Xiangqi engine (`build/xq-uci`, the DM42n's node budget) against
**Fairy-Stockfish** at a fixed `UCI_Elo`, 100 ms a move, refereed by pyffish (Fairy-Stockfish's rules: perpetual
check and chasing included), 12 openings with both colours. Script: `test/xq_match.py`.

| Imitates on the DM42n | Nodes/move | vs Fairy-Stockfish | Result | Score |
|---|---:|---:|---|---:|
| levels 7–8, USB power | 100 000 | 1600 | +19 =0 −1 | 95% |
| levels 7–8, USB power | 100 000 | 2000 | +10 =2 −8 | 55% |
| levels 7–8, USB power | 100 000 | 2400 | +0 =0 −20 | 0% |
| level 9, USB power | 400 000 | 2000 | +9 =3 −8 | 52% |
| level 9, USB power | 400 000 | 2200 | +1 =0 −19 | 5% |
| level 9, USB power | 400 000 | 2400 | +3 =0 −37 | 8% |

**About 2000 on Fairy-Stockfish's scale, at 100 000 and at 400 000 nodes alike** (maximum likelihood: 100 000
nodes ~2000, 95% 1880–2120; 400 000 nodes ~1940, 95% 1830–2040). Read it with care:
* Fairy-Stockfish's `UCI_Elo` is calibrated for chess. In Xiangqi its scale is far steeper: even at 2000, nearly
  hopeless at 2200. So these are not official Xiangqi ratings, only a place on Fairy-Stockfish's ladder.
* Four times the nodes gained nothing here (in chess about 250 points): the search is not the limit, the simple
  evaluation is (material, a few square bonuses, the guards). Mobility, attacks on the general and the
  cannon/horse coordination are where Xiangqi would get stronger.
* In words: a good club player, as in chess.

To repeat:

```bash
gcc -O2 -o build/xq-uci test/xq_uci.c src/engine.c src/xq_engine.c
python3 test/xq_match.py --fairy ~/opt/Fairy-Stockfish/src/stockfish --nodes 400000 --elo 2000 --games 20
```

Needs pyffish (`python -m venv ~/opt/venv-xq && ~/opt/venv-xq/bin/pip install ~/opt/Fairy-Stockfish`) and
Fairy-Stockfish built with `largeboards=yes`.

**v1.1: roughly 1850 on battery at the middle levels, 2200–2300 on USB power, about 2480 at level 9 on USB power (about 2200 on battery). For v1.6 see [the levels](#the-levels-v16-november-2026).**

Please read these as rough estimates:
* 20 games per match means about ±100 Elo of statistical error.
* Stockfish's `UCI_Elo` is calibrated at longer time controls. At 100 ms per move it plays
  somewhat below its nominal rating, so the absolute numbers are probably **optimistic by
  100–200 points**. Treat it as a strong club player, not a master.
* The DM42n speed (~10k / ~19k nodes/s) is estimated from instruction counts, not measured
  on hardware yet. The calculator's INFO screen shows the real nodes/s after a search.


## Stockfish on Linux over USB (both ways)

MODE (menu page 3) has **You vs USB**: the other side is played by a program on the PC, over the USB serial port
(choosing it in MODE's list switches USB on). SIDE chooses your colour. The calculator sends `newgame <FEN>`, `opponent white|black` and
every move (`e2e4`); the PC answers with its move (`e7e5`), which the calculator checks, plays and sends back as the
confirmation (`illegal ...` / `notyourturn` otherwise). `msg <text>` shows a text in the status line.

```bash
sudo pacman -S stockfish python-chess
python3 tools/usb_stockfish.py --elo 2000 --time 2      # finds the DM42n by name; Stockfish plays the USB side
python3 tools/usb_stockfish.py --manual                  # the old way: you type Stockfish's move ("2 players")
```

### Lichess: the DM42n as your board

`tools/lichess_board.py` connects "You vs USB" to Lichess's **Board API**: you play your moves on the calculator, they
go to Lichess as yours, and your opponent's come back to the board. The PC also sends `newgame white|black [FEN]`
(the calculator starts that game, your side at the bottom), `play <move>` (to catch up a game in progress) and
`msg` lines (the opponent and the clocks). Hints are off in "You vs USB": in games as yourself only you choose the
moves (Lichess fair play; engines play only on BOT accounts).

The screen while you play: only one program can have the port, so the bridge shows it itself (both bridges):

```bash
python3 tools/lichess_board.py --ai 3 --view                  # the screen in this terminal, the moves under it
python3 tools/lichess_board.py --ai 3 --screen /tmp/dm42.png  # a PNG on every change; elsewhere: feh -R 0.5 /tmp/dm42.png
python3 tools/lichess_board.py --ai 3 --view --keys           # and the PC keyboard types on the calculator
```

The bridges wait for the calculator when its port is not there (USB off, the cable out), and when the port closes
during a game they wait for it again (a new /dev/ttyACM* too) and put the game back on the calculator: the Lichess
game and its clock go on meanwhile. Ctrl+C quits.

When the PC starts a game, the calculator's menu goes to page 1 (F4 RESIGN, F5 DRAW). During a USB game the USB key
(page 3) does not switch USB off.

During a game vs USB, menu page 1 has the game's own actions in place of UNDO and HINT (Lichess's rules):

| Key | Action |
|---|---|
| **F4 RESIGN** | resign (press twice); **ABORT** (twice) before each side has moved |
| **F5 DRAW** | offer a draw (**DRAW\*** while it waits; the opponent's move declines it) |
| **F5 ACCEPT** | the opponent offers a draw (a beep): press twice to agree; **BSP** declines, and so does your next move |
| **F5 CLAIM** | the opponent left the game and Lichess lets you claim the win |
| **SHIFT BSP** | resign at once |

Against `usb_stockfish.py` the same keys work: RESIGN and ABORT end the game, and Stockfish agrees to a draw
only when its evaluation is not better than equal. The lines: the calculator sends `resign`, `abort`,
`draw offer|accept|decline`, `claim`; the PC sends `drawoffer`, `drawoffer off`, `drawdeclined`, `claim on|off`
(`test/test_usb_actions.py` checks them in the simulator).

```bash
mkdir -p ~/.config/chess47      # a token with the scope "Play games with the board API" (board:play):
echo 'lip_...' > ~/.config/chess47/lichess.token && chmod 600 ~/.config/chess47/lichess.token
python3 tools/lichess_board.py --ai 3           # against Lichess's computer (levels 1-8)
python3 tools/lichess_board.py --seek           # a casual 15+10 game against a person
python3 tools/lichess_board.py --challenge NAME # a friend
```

### Lichess: Chess 47 as a BOT (the calculator thinks)

**CPU vs USB**: the calculator's own engine plays one side and the USB the other. `lichess_board.py --bot` puts it on
a Lichess **BOT account**: it accepts challenges (or sends one), the calculator thinks every move and the bridge sends
it to Lichess. Before each of its moves the PC sends the game's clock (`clock <ms left> <increment ms>`); the engine
uses about 1/30 of its time, never more than its level's time (level 9: 30 s). The PC also sends `level N`,
`botgame white|black [FEN]` (the engine's side), `play` lines to catch up, `go` (the engine may move) and
`end <reason> <result>` when the game ends on Lichess (resignation, time, abort).

A BOT account is a **new** Lichess account that has never played a game, upgraded once (it can't be undone, so not
your own account), with a token of the scope **bot:play**:

```bash
echo 'lip_...' > ~/.config/chess47/bot.token && chmod 600 ~/.config/chess47/bot.token
curl -d '' https://lichess.org/api/bot/account/upgrade -H "Authorization: Bearer $(cat ~/.config/chess47/bot.token)"
# on the DM42n: Chess 47, USB on (page 3, F4)
python3 tools/lichess_board.py --bot --token ~/.config/chess47/bot.token                  # accept challenges
python3 tools/lichess_board.py --bot --token ~/.config/chess47/bot.token --challenge NAME  # challenge someone
#   --level 0-9 (default 9)   --speeds blitz,rapid,classical,correspondence (the challenges accepted)
```

Keep the DM42n on USB power (the engine is about twice as fast). Bullet is declined by default: the USB and the
network take about a second a move. For a bot without the calculator (the same engine on the PC), use
`build/chess47-uci` with [lichess-bot](https://github.com/lichess-bot-devs/lichess-bot).


## The USB: DMCP5's serial console (DMCP5 3.58 and later)

Chess 47 uses the serial console of DMCP5 3.58 (IFC 3.18, the official SDK headers in `dmcp/`). The .pg5 needs
DMCP5 3.58 or later: an older DMCP5 refuses to load it. The TinyUSB build of v1.1 to v1.6 has been removed.

USB on (F4 USB on menu page 3, or **SHIFT 0 → USB serial console → Serial console**) turns on the console and the
streams you chose, and gives your DMCP settings back when it goes off. While USB is on the calculator sleeps, and a
100 ms timer wakes it to read the PC's lines.
* The moves and the other lines (`newgame`, `opponent`, `result` ...) go on **channel 2**, whole lines, at most
  128 bytes a write (longer or quick writes can lose their ends); the PC's lines come on channel 2 too. The PC tools
  add the byte `0x12` before each line and keep only channel 2 (`tools/dm42port.py`). DMCP has input buffers for
  channels 0 to 3 only, and 0 and 1 are its own.
* The screen: the changed LCD rows on channel 0, as `L yy ` (lower case hex, a space) and 58 bytes; when the PC asks
  for the whole screen (`L`), Chess 47 gets the key code 77 and redraws. The PC's keys (`KPhh` / `KR`) come as real
  keys (`--keys` in the tools).
* **SHIFT 0 → USB serial console** has the console's switches, each with its check box: *Serial console*, *Send
  screen* (on by default: `dm42view.py` and the bridges' `--view` need it), *Send keys*, *Send printf*, *Send IR
  printer*. The choice is kept with the game (AUTO.TXT) and applied whenever USB goes on.
* The calculator shows up on the PC as "STM32 USB Device" by STMicroelectronics, USB ID **0483:5740**, with no
  SwissMicros in its names: the tools find it by name or by that ID (`dm42port.find()`), else take `/dev/ttyACM0`.
  With other STM32 boards plugged in, give the port.
* `src/sercon.c` is the program side; `test/sim/sercon_sim.c` plays the console in the simulator, rows in the
  firmware's form.

`tools/usb_stockfish.py`, `tools/lichess_board.py` and `tools/dm42view.py` read this stream:

```bash
python3 tools/dm42view.py                 # the screen: Braille dots in the terminal
python3 tools/dm42view.py --png shots/    # and a PNG of every screen
```

## In the browser (web/chess47.html)

`web/chess47.html` is Chess 47 in one file for any browser, phone included, offline too: chess and Xiangqi, the
same screen, soft keys, levels, piece styles, zoom and SHIFT game menu (Shift pressed alone, or the SHIFT button),
the same clock and thinking display (SHIFT F6), and the engines of `src/engine.c` and `src/xq_engine.c` ported line
for line to JavaScript (`web/engine.js`,
`web/xq_engine.js`, in a Web Worker so the page stays responsive). SHIFT 7 (or Shift+7) the Seven Stars. Click or tap a piece, then its square; F1-F6 and the keypad keys work
as on the calculator. With **DM42n speed** (on by default) the engine searches as many positions as the DM42n on
USB power would in the same time, so the levels keep the calculator's strength; off, it uses the computer's
full speed. Both games and their clocks are kept in the browser and resumed; PGN downloads the game, FEN copies
the position.
Chess960 and its number 1701 work too.
MODE opens the same list as on the calculator (F1 You vs CPU, F2 2 players, F3 CPU vs CPU, F6 Cancel), and the
demo waits for Enter (Enter or Esc pauses it); `test/test_web_mode.py` checks both.

![web](docs/web.png) ![web: Xiangqi](docs/web_xiangqi.png)

The port is checked against the C: `test/test_web.js` compares perft counts, Zobrist keys, FEN, and fixed-depth
searches (best move, score, node count, with the weak levels' root noise) with `test/jscheck.c`:

```bash
gcc -O2 -o build/jscheck test/jscheck.c src/engine.c && node test/test_web.js
gcc -O2 -o build/xq_jscheck test/xq_jscheck.c src/engine.c src/xq_engine.c && node test/test_web_xq.js
python3 tools/build_web.py      # web/app.html + the engines + app.js + the bitmaps -> web/chess47.html
```

## Build

Requirements: `arm-none-eabi-gcc` (Debian/Ubuntu: `apt install gcc-arm-none-eabi libnewlib-arm-none-eabi`), `make`, `python3`.

```bash
make            # -> build/CHESS47.pg5
make test       # PC: perft (move generator incl. Chess960) + search tests
```

`tools/pg5tool.py` replaces the SDK's bash helpers. It writes the QSPI CRC header,
then packs the `.pg5`: program size word plus SHA1 trailer.

### PC simulator and UCI engine

```bash
# simulator: real main.c + engine.c against a fake DMCP layer, renders the LCD
make sim                    # USB = DMCP's serial console (test/sim/sercon_sim.c)
cd build && ./sim 5 8 8 5 WAIT:2000 SNAP:shot && python3 ../test/sim/render.py shot shot.png
# the USB: ./acm.out (what the calculator sends), ./acm.in (the PC's lines; ACM_FREE=1: whenever asked);
# HOSTL in the key script = the PC sends L (the whole screen)
python3 tools/dm42view.py acm.out --once --png .
# the README's screenshots that show the move list (figurines, messages, zoom, screens, puzzles), made again:
python3 tools/docs_shots.py          # in build/shots/; --docs writes them into docs/

# UCI engine (for cutechess, Arena, or the Elo test)
gcc -O2 -o build/chess47-uci test/uci.c src/engine.c
GAMES=20 test/run_matches.sh
```

## Inside

| | |
|---|---|
| Board | 0x88, copy-make, Zobrist hashing |
| Moves | fully legal, en passant, promotions, **Chess960 castling** (X-FEN/Shredder-FEN), perft-verified |
| Search | iterative deepening, PVS alpha-beta with aspiration windows, transposition table (2-entry buckets), null move, reverse futility / futility / late-move pruning, table-based LMR, check extension, killers + history with penalties, quiescence with the hash table, delta pruning and losing captures skipped, mate distance pruning, repetition/50-move detection |
| Eval | NNUE: (12 × 64 inputs → 128) × 2 sides → 1, int16, updated incrementally (Xiangqi: 14 × 90 inputs). Endgames: king and pawn against king from a 24 KB table, mating rules for queen, rook, bishop + knight against a bare king, unwinnable material scored as a draw. Levels 1–3: material + piece-square tables (tapered), mobility, pawn structure, rooks on open files, bishop pair, development, king pawn shield |
| Memory | 4.1 KB of the 8 KB static RAM. Everything else (engine tables, hash table sized from free heap, 33 KB of network accumulators per game, game history) is on the heap; the network weights stay in flash |
| Speed | about 5,000 instructions per node, so an estimated ~10k nodes/s on battery (80 MHz) and ~19k nodes/s on USB power (160 MHz) |

Files: `src/engine.c` (portable engine), `src/main.c` (DMCP5 UI), `src/xq_engine.c` and `src/xq_ui.c` (Xiangqi),
`src/puzzle.c` (Puzzles 47), `src/sercon.c` (DMCP5's serial console), `src/pieces.h`, `src/letters.h` and
`src/figurines.h` (bitmaps), `web/` (the browser version), `test/` (perft, simulator, UCI, match, the screen tests),
`tools/` (pg5 packer, web builder, USB-Stockfish and Lichess bridges, the screen viewer, the docs screenshots).

## License

Written with the help of AI. See `AI_ASSISTANCE.md` for how it was used and checked.

GPL-3.0-or-later © 2026 Victor Valdes. `dmcp/` and `stm32_program.ld` are from the SwissMicros
DMCP5 SDK (BSD-3, released "NOMAS": not manufacturer supported). Please don't
contact SwissMicros about this program.
