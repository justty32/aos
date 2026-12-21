#!/usr/bin/env python3
# cmd-shell-words.py: checks "Target and prompt", "Overridden words" and "No forwarding" of base/cmd shell with aos on a pty:
# the prefix and its star, cwd as target, the nine words, no forwarding.
# Usage: cmd-shell-words.py AOS (AOS is the aos executable). Exit 0: all hold; 1: the first that fails (named on stderr). Works only in its own temp folder.
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmdterm import *

H = os.path.join(TMP, 'home'); A = os.path.join(H, 'a'); B = os.path.join(A, 'b'); C = os.path.join(B, 'c'); P = os.path.join(TMP, 'plain'); S = os.path.join(TMP, 'sock')
for d in (C, P, S):
    os.makedirs(d)
open(os.path.join(P, 'plainfile'), 'w').close()
# the user's rc: a theme that sets the prompt at every precmd, an alias for rm, a function for touch, a function of the user that calls ls (defined before aos overrides)
put(os.path.join(H, '.zshrc'), 'precmd() { PROMPT="TH> " }\nalias rm="print user-rm"\ntouch() { print user-touch }\nmyls() { ls }\n')
for op, word in (('read', 'ls'), ('remove', 'rm'), ('wstat', 'mv'), ('create', 'mkdir'), ('stat', 'stat'), ('exec', 'exec')):
    sh(os.path.join(A, '.' + op), 'echo "meta-%s $AOS_OBJ"' % op)
t = Term(env_of(H), A).ready()
def prompt():
    out, _ = t.run('print -rP -- "$PROMPT"'); return out.split('\n')[0]

# the prefix: [aos <last two levels>] as %2~ gives it, the star when the folder has a metatable, kept over the theme (TH> after it)
for d in (H, A, C, '/etc'):
    t.run('cd %s' % d); want = subprocess.run(['zsh', '-fc', 'cd %s; print -P "%%2~"' % d], capture_output=True, text=True, env=dict(os.environ, HOME=H)).stdout.strip()
    star = '*' if d == A else ''
    got = prompt(); check(got == '[aos%s %s] TH> ' % (star, want), 'the prompt in %s is %r, expected the prefix %r' % (d, got, '[aos%s %s]' % (star, want)))

# ls and stat without a path: the target is cwd, wherever you cd; with a metatable aos runs it (AOS_OBJ is that folder), without one the user's word
t.run('cd %s' % A); out, _ = t.run('ls'); check(out.startswith('meta-read ') and out.split()[1].rstrip('/').endswith('/a'), 'ls in a folder with a read metatable: %r' % out)
out, _ = t.run('stat'); check(out.startswith('meta-stat '), 'stat in a folder with a stat metatable: %r' % out)
t.run('cd %s' % P); out, _ = t.run('ls'); check(out == 'plainfile\n', 'ls in a folder without metatables: %r' % out)
out, _ = t.run('stat -c %n plainfile'); check(out == 'plainfile\n', 'stat of a path: %r' % out)
t.run('cd %s' % A)

# the seven words: with a metatable aos wins over the user's alias; exec through a metatable is a new process, the shell stays; without one the user's alias, function or the ordinary command
out, rc = t.run('rm x; mkdir x; mv x y; ls; exec . q; print -r -- alive')
got = [l.split()[0] for l in out.strip().split('\n')]
check(got == ['meta-remove', 'meta-create', 'meta-wstat', 'meta-read', 'meta-exec', 'alive'], 'the words with metatables: %r' % out)
t.run('cd %s' % P)
out, _ = t.run('rm nothing; touch z; mkdir mk; mv mk mk2; stat -c %F mk2; ls -1; command rm -r mk2')
check(out == "user-rm nothing\nuser-touch\ndirectory\nmk2\nplainfile\n", 'the user words and the ordinary commands without metatables: %r' % out)
# functions already defined keep the original words; command ls and builtin exec; the words that are not overridden
t.run('cd %s' % A); out, _ = t.run('myls; command ls -1'); check('meta-' not in out and out.count('\n') >= 2, "myls (a function of the user's rc) or command ls went through the metatable: %r" % out)
out, _ = t.run('whence -w ls rm mv mkdir touch stat exec req call cat read write cd which')
w = dict(l.split(': ') for l in out.strip().split('\n'))
check(all(w[k] == 'alias' for k in ('ls', 'rm', 'mv', 'mkdir', 'stat', 'exec')) and w['touch'] == 'alias', 'the seven words are not aliases: %r' % w)
check(w['req'] == 'function' and w['call'] == 'function', 'req and call are not added: %r' % w)
check(all(w[k] != 'alias' for k in ('cat', 'read', 'write', 'cd', 'which')), 'cat, read, write, cd or which became an alias: %r' % w)
# req and call are aos req and aos call: A has no sock (127), only a program (call runs it)
out, rc = t.run('req . help'); check(rc == 127, 'req . in a folder without a sock: %d %r' % (rc, out))
out, rc = t.run('call . x'); check(rc == 0 and out.startswith('meta-exec '), 'call . (only the exec side): %d %r' % (rc, out))
# exec >file only changes that command; builtin exec >file changes the whole shell
f = os.path.join(TMP, 'redir'); t.run('cd %s' % P)
t.run('exec >%s' % f); out, _ = t.run('print -r -- still-here'); check(out == 'still-here\n', 'exec >file changed the whole shell: %r' % out)
t.send('builtin exec >%s; print -r -- in-file; builtin exec >/dev/tty\n' % f); time.sleep(0.5)
t.run('true'); check('in-file' in open(f).read(), 'builtin exec >file did not change the whole shell')

# no forwarding and no completion: an unknown word is zsh's command-not-found; Tab sends nothing and runs nothing, in a folder that has a sock and a program
sock = os.path.join(S, '.sock'); log = os.path.join(TMP, 'sock.log'); rep = os.path.join(TMP, 'rep'); open(rep, 'w').write('o 2\nokx 0\n')
sh(os.path.join(S, '.exec'), 'touch "%s/ran"' % TMP)
ep = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'req', 'test', 'fakeep.py'), 'unix', sock, rep, log]); KIDS.append(ep.pid)
for _ in range(50):
    if os.path.exists(sock):
        break
    time.sleep(0.1)
t.run('cd %s' % S); out, rc = t.run('w2cmdword status 2>&1'); check(rc == 127 and 'not found' in out, 'an unknown word: %d %r' % (rc, out))
t.send('req . st\t\x15'); time.sleep(0.8); t.send('ls -\t\t\x15'); time.sleep(0.8)
check(not os.path.exists(log + '.hits') and not os.path.exists(os.path.join(TMP, 'ran')), 'a word or Tab reached the sock or ran the program')
cleanup()
