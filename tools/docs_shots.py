#!/usr/bin/env python3
"""docs_shots.py - the README screenshots that show the chess move list, made again in the PC simulator.
GPL-3.0-or-later.

    make sim && python3 tools/docs_shots.py            # the PNGs in build/shots/ (docs/ untouched)
    python3 tools/docs_shots.py --docs                 # and write them into docs/

Each screen is a simulator run (build/sim, test/sim/render.py: 800 x 480). The position is set up by an AUTO.TXT
written to the run's simdisk before it starts (the calculator resumes it), and a game's last move is played live with
the cursor keys, as a player would. Made:

    docs/figurines.png   the move list with figurines, normal and zoomed (side by side, 8 px dark gap)
    docs/messages.png    checkmate, check, no mating material (stacked, 10 px white gaps)
    docs/zoom.png        the zoom (+ / -), a game over
    docs/screens.png     its top screen (L4 against the CPU, 15+10); the other three are kept
    docs/puzzles.png     its right screen (the Opera Game solved); the left one is kept

Needs python-chess and PIL (the system python3 has both). The pictures come from the simulator's fixed-width text
drawn with DejaVu Sans Mono, not the calculator's own font."""
import argparse, os, subprocess, sys, tempfile

import chess
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, 'build', 'sim')
RENDER = os.path.join(ROOT, 'test', 'sim', 'render.py')
START = chess.STARTING_FEN
DARK, WHITE = (52, 56, 52), (255, 255, 255)
# AUTO.TXT's third line: pos960 level mode human flip tc c960 think streams (src/main.c serialize / deserialize).
# mode 0 You vs CPU, 1 2 players; tc 0 OFF, 5 15+10
HH = '-1 4 1 0 0 0 0 1 1'
L4_RAPID = '-1 4 0 0 0 5 0 1 1'


class Cursor:
    """the cursor's key presses on a board that is not flipped (it starts on e2); '5' picks a square"""
    KEYS = {(1, 1): '9', (-1, 1): '7', (1, -1): '3', (-1, -1): '1', (1, 0): '6', (-1, 0): '4', (0, 1): '8', (0, -1): '2'}

    def __init__(self):
        self.sq = chess.E2

    def go(self, sq):
        dx = chess.square_file(sq) - chess.square_file(self.sq)
        dy = chess.square_rank(sq) - chess.square_rank(self.sq)
        keys = []
        while dx or dy:
            sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
            keys.append(self.KEYS[(sx, sy)])
            dx -= sx
            dy -= sy
        self.sq = sq
        return keys

    def move(self, uci):
        m = chess.Move.from_uci(uci)
        return self.go(m.from_square) + ['5'] + self.go(m.to_square) + ['5']


def shot(out, name, keys, fen=None, cfg=HH, clocks='0 0', sans=()):
    """one simulator run: AUTO.TXT (when fen is given) with the SAN moves played, then the keys; returns the PNG"""
    d = tempfile.mkdtemp(prefix='shot-')
    if fen:
        b = chess.Board(fen)
        ucis = [b.push_san(s).uci() for s in sans]
        os.makedirs(os.path.join(d, 'simdisk', 'CHESS47'))
        with open(os.path.join(d, 'simdisk', 'CHESS47', 'AUTO.TXT'), 'w') as f:
            f.write('CHESS47 1\n%s\n%s\n%s\n%s\n' % (fen, cfg, clocks, ' '.join(ucis)))
    else:
        os.makedirs(os.path.join(d, 'simdisk'))
    subprocess.run([SIM] + keys + ['SNAP:s'], cwd=d, capture_output=True, timeout=120, check=True)
    png = os.path.join(out, name + '.png')
    subprocess.run([sys.executable, RENDER, os.path.join(d, 's'), png], check=True)
    return Image.open(png)


def tile(ims, cols, gap, colour):
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    img = Image.new('RGB', (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), colour)
    for i, im in enumerate(ims):
        img.paste(im, ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--docs', action='store_true', help='write the images into docs/ (else only build/shots/)')
    a = ap.parse_args()
    if not os.path.exists(SIM):
        sys.exit('make sim first')
    out = os.path.join(ROOT, 'build', 'shots')
    os.makedirs(out, exist_ok=True)

    # the move list with figurines (a Ruy Lopez, all five pieces), normal and zoomed (SHIFT F3)
    ruy = ('e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6 c3 O-O h3 Na5 Bc2 c5 d4 Qc7 Nbd2 Bd7 Nf1 Rfe8 Ng3 g6 '
           'Bh6 Kh8 Qd2 Bf8 Bxf8 Rxf8').split()
    ruy_n = shot(out, 'ruy', ['WAIT:200'], START, sans=ruy)
    ruy_z = shot(out, 'ruy_zoom', ['WAIT:200', 'SHIFT', 'F3', 'WAIT:200'], START, sans=ruy)
    figurines = tile([ruy_n, ruy_z], 2, 8, DARK)

    # the game's end on the status line: the fool's mate (played live), check, no mating material (played live)
    mate = shot(out, 'mate', ['WAIT:100', 'F6'] + Cursor().move('d8h4') + ['WAIT:300'], START, sans='f3 e5 g4'.split())
    check = shot(out, 'check', ['WAIT:100', 'F6'], START, sans='e4 f6 Qh5+'.split())
    draw = shot(out, 'draw', ['WAIT:100', 'F6'] + Cursor().move('d2d3') + ['WAIT:300'], '7k/8/8/8/8/3n4/3K4/8 w - - 0 1')
    messages = tile([mate, check, draw], 1, 10, WHITE)

    zoom = shot(out, 'zoom', ['WAIT:100', 'SHIFT', 'F3', 'WAIT:100'], START, sans='f3 e5 g4 Qh4#'.split())

    # screens.png's first screen: level 4, 15+10 (the clocks as saved); F6 x3 goes round the soft keys, which
    # clears "Game resumed"
    rapid = shot(out, 'rapid', ['WAIT:100', 'F6', 'F6', 'F6'], START, L4_RAPID, '910000 897000',
                 'e4 e5 Nf3 Nc6 Bb5 Nf6'.split())

    # puzzles.png's second screen: puzzle 7 (Morphy, the Opera Game) solved, 16.Qb8+ Nxb8 17.Rd8#
    c = Cursor()
    opera = shot(out, 'opera', ['SHIFT', '4'] + ['F2'] * 6 + c.move('b3b8') + ['PAUSE:2500'] + c.move('d1d8') +
                 ['PAUSE:2500'])

    docs = os.path.join(ROOT, 'docs')
    screens = Image.open(os.path.join(docs, 'screens.png')).convert('RGB')
    screens.paste(rapid, (0, 0))
    puzzles = Image.open(os.path.join(docs, 'puzzles.png')).convert('RGB')
    puzzles.paste(opera, (puzzles.size[0] - opera.size[0], 0))

    made = {'figurines': figurines, 'messages': messages, 'zoom': zoom, 'screens': screens, 'puzzles': puzzles}
    for n, im in made.items():
        im.save(os.path.join(out, 'docs_' + n + '.png'))
        if a.docs:
            im.save(os.path.join(docs, n + '.png'))
    print('%s: %s' % ('docs' if a.docs else 'build/shots', ' '.join(n + '.png' for n in made)))


if __name__ == '__main__':
    main()
