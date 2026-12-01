#!/usr/bin/env python3
"""test_demo_menu.py - in the PC simulator (make sim): CPU vs CPU waits for ENTER (MODE, NEW, a resumed game), ENTER
pauses it again; SHIFT 0 > USB serial console switches the console and DMCP's streams (the screen rows on channel 0
stop when Send screen is off) and the choice is kept in AUTO.TXT.
    make sim && python3 test/test_demo_menu.py"""
import glob
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(ROOT, 'build', 'sim')
DEMO = ['F6', 'F6', 'F2', 'F3']                       # menu page 3: MODE, F3 DEMO -> CPU vs CPU
SAVE = ['F6', 'F6', 'F4']                             # from page 3: page 1, then page 2's SAVE
bad = 0


def run(keys, d=None):
    d = d or tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'simdisk'), exist_ok=True)
    r = subprocess.run([SIM] + keys, cwd=d, capture_output=True, text=True, timeout=300)
    return d, r.stderr


def texts(d, snap):
    return [l.rstrip('\n').split('\t')[4] for l in open(os.path.join(d, snap + '.txt')) if l.count('\t') >= 4]


def saved_moves(d, name='GAME.TXT'):
    f = glob.glob(os.path.join(d, 'simdisk', '*', name))
    if not f:
        return None
    return len(open(f[0]).read().split('\n', 4)[4].split())


def check(ok, what):
    global bad
    print('  %s  %s' % ('ok  ' if ok else 'FAIL', what))
    bad += not ok


d, _ = run(DEMO + ['WAIT:3000'] * 4 + ['SNAP:held'] + SAVE)
check('Demo: ENTER to start' in texts(d, 'held'), 'MODE -> CPU vs CPU: the status says ENTER to start')
check(saved_moves(d) == 0, 'CPU vs CPU after MODE: no move played (%s)' % saved_moves(d))

# clock OFF, White has used 0:00 (the sim's time stands still): the demo must not end on time (fixed in v1.7)
d, _ = run(['5', '8', '8', '5'] + ['WAIT:3000'] * 3 + DEMO + ['WAIT:3000', 'SNAP:off'])
check(not any('flag fell' in t for t in texts(d, 'off')), 'clock OFF: no "flag fell" at 0:00 used')

# PAUSE (real time) while it plays: WAIT would wait for a sleep that a running demo never takes
d, _ = run(DEMO + ['ENTER', 'PAUSE:100', 'ENTER', 'WAIT:3000', 'SNAP:paused', 'WAIT:3000', 'WAIT:3000', 'SNAP:later'] + SAVE)
n = saved_moves(d)
check(n is not None and n >= 2, 'ENTER starts the demo (%s moves)' % n)
check(texts(d, 'paused') == texts(d, 'later'), 'ENTER again pauses it: no move in 6 s')

# NEW (page 1) while the demo plays: the key stops the search, the new game waits
d, _ = run(DEMO + ['F6', 'ENTER', 'PAUSE:100', 'F1', 'WAIT:3000', 'WAIT:3000', 'F6', 'F4'])
check(saved_moves(d) == 0, 'NEW in the demo: the new game waits too (%s moves)' % saved_moves(d))

# MODE opens the list: nothing changes until F1-F5; F6 or EXIT leave the mode as it was
d, _ = run(['F6', 'F6', 'F2', 'SNAP:list', 'F6', 'SNAP:cancel', 'F2', 'EXIT', 'SNAP:exit', 'F2', 'F4', 'SNAP:usb'])
t = texts(d, 'list')
check(all(k in t for k in ('vs CPU', '2 PLAY', 'DEMO', 'vs USB', 'CPU-USB', 'Cancel')), 'MODE: the list on the soft keys')
check('Mode? now You vs CPU' in t, 'MODE: the status line asks, with the current mode')
check('Mode unchanged' in texts(d, 'cancel') and 'You vs CPU' not in texts(d, 'cancel') and 'L4  You:White' in texts(d, 'cancel'), 'F6 cancels: no change')
check('Mode unchanged' in texts(d, 'exit'), 'EXIT cancels')
check('You vs USB' in texts(d, 'usb') and os.path.exists(os.path.join(d, 'acm.out')), 'F4: You vs USB, the USB on')
d, _ = run(['SHIFT', 'F1', 'F6', 'F6', 'F2', 'SNAP:xlist', 'F4', 'SNAP:xnone', 'F2', 'F2', 'SNAP:xtwo'])
check('2 PLAY' in texts(d, 'xlist') and 'vs USB' not in texts(d, 'xlist'), 'Xiangqi: the list has the first three modes')
check('Mode unchanged' in texts(d, 'xnone'), 'Xiangqi: F4 (no mode) changes nothing')
check('2 players' in texts(d, 'xtwo'), 'Xiangqi: F2 -> 2 players')

# SHIFT 0: line 6 is "USB serial console >"; in it 1 Serial console, 2 Send screen, 3 Send keys
d, err = run(['SHIFT', '0', 'MENU:6', 'MENU:1', 'MENU:0', 'MENU:0', 'WAIT:500', 'SNAP:on',
              'SHIFT', '0', 'MENU:6', 'MENU:2', 'MENU:3', 'MENU:0', 'MENU:0', 'F1', 'WAIT:500',
              'SHIFT', 'EXIT'])
menus = [l for l in err.splitlines() if l.startswith('menu ')]
check(any('USB serial console >' in l for l in menus if l.startswith('menu Chess 47 Setup')), 'SETUP has USB serial console >')
usb = [l for l in menus if l.startswith('menu USB serial console')]
check(usb and 'Serial console [ ]' in usb[0] and 'Send screen [x]' in usb[0], 'at first: console off, screen on')
check(any('Serial console [x]' in l for l in usb), 'Serial console switches the console on')
check(any('Send screen [ ]' in l and 'Send keys [x]' in l for l in usb), 'Send screen off, Send keys on')
out = open(os.path.join(d, 'acm.out'), 'rb').read() if os.path.exists(os.path.join(d, 'acm.out')) else b''
check(b'\x10L ' in out, 'screen rows on channel 0 while Send screen is on')
check(b'L ef ' in out or b'L e' in out, 'the rows in the firmware form "L yy "')
auto = glob.glob(os.path.join(d, 'simdisk', '*', 'AUTO.TXT'))
nums = open(auto[0]).read().split('\n')[2].split() if auto else []
check(len(nums) >= 9 and int(nums[8]) == 2, 'AUTO.TXT keeps the streams (%s)' % (nums[8] if len(nums) >= 9 else '-'))

print('ALL PASSED' if not bad else '%d FAILED' % bad)
sys.exit(1 if bad else 0)
