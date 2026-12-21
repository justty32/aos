#!/usr/bin/env python3
# cmd-shell-enter.py: checks "Entering and leaving special mode" and "Settings read in special mode" of base/cmd shell with aos on a pty:
# enter, exit codes, nesting, ZDOTDIR, rc files, no zsh.
# Usage: cmd-shell-enter.py AOS (AOS is the aos executable). Exit 0: all hold; 1: the first that fails (named on stderr). Works only in its own temp folder.
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmdterm import *

H = os.path.join(TMP, 'home'); ZD = os.path.join(TMP, 'zd'); ZD2 = os.path.join(TMP, 'zd2'); W = os.path.join(TMP, 'w'); os.makedirs(W)
FILES = {os.path.join(H, '.zshrc'): None, os.path.join(ZD, '.zshrc'): None, os.path.join(ZD2, '.zshrc'): None, os.path.join(H, '.zshenv'): None}
put(os.path.join(H, '.zshrc'), 'echo HOME-RC > $HOME/seen\n')
put(os.path.join(ZD, '.zshrc'), 'export FROM_RC=zd-rc; HISTFILE=%s/hist; ls %s > %s/tmpseen\n' % (TMP, os.path.join(TMP, 'tmpdir'), TMP))
put(os.path.join(ZD2, '.zshrc'), 'FROM_RC=zd2-rc\n')
put(os.path.join(H, '.zshenv'), '')
def sums():
    return {p: (hashlib.md5(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None) for p in FILES}
before = sums()

# 1. ZDOTDIR set and exported: its .zshrc is read (not HOME's), ZDOTDIR is the same and still exported, the temp folder was gone before the rc ran; exit N is aos's exit code
t = Term(env_of(H, ZDOTDIR=ZD), W).ready()
out, rc = t.run('print -r -- "rc=$FROM_RC zd=$ZDOTDIR"; typeset -p ZDOTDIR; env | grep -c "^_aos\\|^AOS_"')
check('rc=zd-rc zd=%s' % ZD in out and 'export' in out, 'ZDOTDIR or the user rc: %r' % out)
check(not os.path.exists(os.path.join(H, 'seen')), "HOME's .zshrc was read though ZDOTDIR was set")
check(open(os.path.join(TMP, 'tmpseen')).read().strip() == '', 'a temp file of aos was still there when the user rc ran: %r' % open(os.path.join(TMP, 'tmpseen')).read())
out, rc = t.run('print -r -- "hist=$HISTFILE"; env | grep "^_aos\\|^ZDOTDIR=" | wc -l')
check('hist=%s/hist' % TMP in out, 'the history file is not the user own: %r' % out)
out, rc = t.run('aos; print -r -- "after=$?"; print -rP -- "$PROMPT"')
check('already inside' in out or 'aos: ' in out, 'no line for a nested aos: %r' % out)
check(out.count('\n') <= 4 and 'after=0' in out and out.count('[aos') == 1, 'nested aos went deeper or did not exit 0: %r' % out)
check(t.leave('exit 7\n') == 7, 'aos did not exit with the code of the zsh (7)')

# 2. no ZDOTDIR: HOME's .zshrc; Ctrl-D leaves with 0
t = Term(env_of(H), W).ready()
out, rc = t.run('print -r -- "z=${+ZDOTDIR}"; cat $HOME/seen')
check('z=0' in out and 'HOME-RC' in out, 'no ZDOTDIR: %r' % out)
check(t.leave('\x04') == 0, 'Ctrl-D did not leave with 0')

# 3. ZDOTDIR set (not exported) by the user's .zshenv: same inside, not exported, that folder's .zshrc is read
put(os.path.join(H, '.zshenv'), 'ZDOTDIR=%s\n' % ZD2)
t = Term(env_of(H), W).ready()
out, rc = t.run('print -r -- "rc=$FROM_RC zd=$ZDOTDIR t=${(t)ZDOTDIR}"')
check('rc=zd2-rc zd=%s t=scalar\n' % ZD2 in out, 'ZDOTDIR set by .zshenv: %r' % out)
check(t.leave('exit\n') == 0, 'exit did not end with 0')
put(os.path.join(H, '.zshenv'), '')
check(sums() == before, 'the user settings files changed')

# 4. words that are not a terminal: usage, exit 2 (a pipe on stdout); no zsh on PATH: one English line, 127; a zsh that cannot start: 126
import subprocess
r = subprocess.run([AOS], stdin=subprocess.DEVNULL, capture_output=True, text=True)
check(r.returncode == 2 and r.stdout == '' and r.stderr.strip() != '', 'aos on no terminal: exit %d' % r.returncode)
B = os.path.join(TMP, 'bin'); os.makedirs(B); os.symlink(shutil.which('python3'), os.path.join(B, 'python3'))
t = Term(env_of(H, PATH=B), W); out, _ = t.read_until(r'\n'); check(t.finish(what='exit 4') == 127 and out.startswith('aos: '), 'no zsh on PATH: %r' % out)
sh(os.path.join(B, 'zsh'), 'exit 0'); os.chmod(os.path.join(B, 'zsh'), 0o755)
put(os.path.join(B, 'zsh'), '#!/nonexistent-w2-cmd\n', 0o755)
t = Term(env_of(H, PATH=B), W); out, _ = t.read_until(r'\n'); check(t.finish(what='exit 5') == 126 and out.startswith('aos: '), 'a zsh that cannot start: %r' % out)
cleanup()
