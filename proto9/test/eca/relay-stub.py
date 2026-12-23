#!/usr/bin/env python3
"""relay-stub.py: the stub claude of harness eca-relay (never a real CLI): a small input box in raw mode, a /usage panel, and "!cmd" to run a command in its pane."""
import os, select, signal, subprocess, sys, termios, tty

D = os.path.dirname(os.path.realpath(__file__))
hist, buf, panel, winch = [], '', False, [True]
signal.signal(signal.SIGWINCH, lambda *_: winch.append(True))
if os.isatty(0):
    tty.setraw(0, termios.TCSANOW)


def draw():
    s = os.get_terminal_size(1)
    rows = ['stub screen size %dx%d' % (s.lines, s.columns)] + hist[-8:]
    if panel:
        rows += ['Settings: Usage', '', 'Current session', '##### 12% used', 'Resets 5pm (Asia/Taipei)', '', 'Current week', '## 34% used', 'Resets Dec 30']
    else:
        rule = '\u2500' * 40
        rows += [rule, '\u276f ' + buf, rule, '? for shortcuts']
    os.write(1, ('\x1b[2J\x1b[H' + '\r\n'.join(rows)).encode())


while True:
    if winch:
        winch.clear()
        draw()
    if not select.select([0], [], [], 0.1)[0]:
        continue
    data = os.read(0, 4096)
    if not data:
        break
    if data.startswith(b'\x1b'):      # Escape closes the panel; other sequences are dropped
        if data == b'\x1b':
            panel = False
            draw()
        continue
    for ch in data.decode('utf-8', 'replace'):
        if ch in '\r\n':
            line, buf = buf, ''
            if line == '/usage':
                panel = not os.path.exists(os.path.join(D, 'nopanel'))
            elif line.startswith('!'):
                rc = subprocess.run(line[1:], shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
                hist.append('ran rc=%d' % rc)
            elif line:
                hist.append('got:' + line)
        elif ch in '\x7f\x08':
            buf = buf[:-1]
        elif ch >= ' ':
            buf += ch
    draw()
