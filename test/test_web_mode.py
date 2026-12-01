#!/usr/bin/env python3
"""MODE's list and the held demo in the web version (web/chess47.html), headless Chrome (Playwright), as on the DM42n
(test/test_demo_menu.py): MODE opens F1-F3 + Cancel and changes nothing until a mode is chosen; CPU vs CPU waits for
Enter, Enter pauses it; the same in Xiangqi. Read from what the page saves (localStorage chess47.cfg, .auto, .xq).

    python3 test/test_web_mode.py [shots_dir]"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
bad = 0


def ok(cond, what, got=None):
    global bad
    bad += not cond
    print('  %s  %s%s' % ('ok  ' if cond else 'FAIL', what, '' if cond else '   got: %r' % (got,)))


def main():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(ROOT, 'web'))
    httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = 'http://127.0.0.1:%d/chess47.html' % httpd.server_address[1]
    with sync_playwright() as pw:
        chrome = next((c for c in ('/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium')
                       if os.path.exists(c)), None)
        b = pw.chromium.launch(executable_path=chrome, args=['--no-sandbox'])
        page = b.new_context(viewport={'width': 1100, 'height': 900}).new_page()
        page.goto(url)
        page.wait_for_timeout(300)

        def keys(ks):
            for k in ks:
                page.keyboard.press(k)

        def saved(name):
            return json.loads(page.evaluate("localStorage.getItem('chess47.%s')" % name) or 'null')

        def moves(name='auto'):
            g = saved(name)
            return len(g['moves']) if g else 0

        def shot(name):
            if SHOTS:
                page.locator('canvas').first.screenshot(path=os.path.join(SHOTS, name + '.png'))

        print('== web: MODE opens a list')
        keys(['F6', 'F6', 'F2'])
        shot('mode_list')
        keys(['F6'])
        ok(saved('cfg')['mode'] == 0, 'F6 cancels: still You vs CPU', saved('cfg')['mode'])
        keys(['F2', 'Escape'])
        ok(saved('cfg')['mode'] == 0, 'Esc cancels too', saved('cfg')['mode'])
        keys(['F2', 'F2'])
        ok(saved('cfg')['mode'] == 1, 'F2: 2 players', saved('cfg')['mode'])

        print('== web: the demo waits for Enter')
        keys(['F2', 'F3'])
        page.wait_for_timeout(2500)
        shot('demo_held')
        ok(saved('cfg')['mode'] == 2 and moves() == 0, 'F3: CPU vs CPU, no move before Enter', moves())
        keys(['Enter'])
        page.wait_for_timeout(4000)
        n1 = moves()
        ok(n1 >= 2, 'Enter starts it', n1)
        keys(['Enter'])
        page.wait_for_timeout(300)
        n2 = moves()
        page.wait_for_timeout(3000)
        ok(moves() == n2, 'Enter pauses it: no move in 3 s', (n2, moves()))
        keys(['Enter'])
        page.wait_for_timeout(3000)
        ok(moves() > n2, 'Enter again goes on', (n2, moves()))
        keys(['F6', 'F1'])                              # page 1: NEW
        page.wait_for_timeout(2500)
        ok(moves() == 0, 'NEW in the demo: the new game waits', moves())

        print('== web: Xiangqi')
        page.keyboard.down('Shift'); page.keyboard.press('F1'); page.keyboard.up('Shift')   # SHIFT F1: Xiangqi
        page.wait_for_timeout(300)
        keys(['F6', 'F6', 'F2'])                        # page 1 -> 3: MODE
        shot('xq_list')
        keys(['F4'])
        ok(saved('cfg')['mode'] == 2, 'F4 (no fourth mode): unchanged', saved('cfg')['mode'])
        keys(['F2', 'F3'])
        page.wait_for_timeout(2500)
        ok(moves('xq') == 0, 'Xiangqi demo: no move before Enter', moves('xq'))
        keys(['Enter'])
        page.wait_for_timeout(4000)
        ok(moves('xq') >= 2, 'Enter starts it', moves('xq'))
        keys(['Enter', 'F2', 'F1'])
        ok(saved('cfg')['mode'] == 0, 'F1: You vs CPU', saved('cfg')['mode'])
        b.close()
    print('ALL PASSED' if not bad else '%d FAILED' % bad)
    sys.exit(1 if bad else 0)


main()
