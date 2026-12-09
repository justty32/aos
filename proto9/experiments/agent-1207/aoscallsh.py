#!/usr/bin/env python3
# aoscallsh: the interactive side of a bare `aoscall` (tool pack, user 12-09 para 282-283) -- enter() execs a child zsh that reads the user's own zsh setup first (a temporary ZDOTDIR that removes itself) and then sources aoscall-shell.zsh; as a program, "words DIR [W]" lists what can come next at DIR (for Tab) and "has DIR WORD" says whether DIR's aos side knows WORD (for command_not_found_handler), both without calling anything but an argv-less usage probe.
"""usage: aoscallsh.py words DIR [WORD]    one candidate per line (Tab completion)
       aoscallsh.py has DIR WORD         exit 0 = an aos entry of DIR, 1 = not ours, 3 = DIR itself takes any word (send it)

Candidates come from two places, nothing is hard-coded: the names under DIR (or DIR/WORD) that call rule 4 can reach,
and, when DIR (or DIR/WORD) answers over .sock / .in.out, the first line of its reply to an empty argv ("usage: a|b|c ...",
which every aos server answers without doing anything). A .exec is never probed (an empty argv could do something there)."""
import os, re, shlex, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import aoslib as L     # noqa: E402

AOSCALL = os.path.join(HERE, 'aoscall')
SHELL_ZSH = os.path.join(HERE, 'aoscall-shell.zsh')
_WORD = re.compile(r'^[a-z][a-z0-9_-]*$')


# ----- entering: exec a child zsh -----

def _zshenv(tmp, orig, global_compinit):
    """The temporary .zshenv: put the user's ZDOTDIR back, read their .zshenv, remember what it left, point ZDOTDIR at us
    again (or zsh would read their .zshrc and skip ours)."""
    lines = [f'typeset -g _aos_tmp={shlex.quote(tmp)}',
             'unset ZDOTDIR' if orig is None else f'export ZDOTDIR={shlex.quote(orig)}']
    lines += [
        '[[ -r ${ZDOTDIR:-$HOME}/.zshenv ]] && source ${ZDOTDIR:-$HOME}/.zshenv',
        'if (( ${+ZDOTDIR} )); then typeset -g _aos_real=$ZDOTDIR; [[ ${(t)ZDOTDIR} == *export* ]] && typeset -g _aos_realx=1; fi',
        'ZDOTDIR=$_aos_tmp',
    ]
    if global_compinit:     # Ubuntu's /etc/zsh/zshrc runs compinit before our .zshrc: its dump would land in the temp folder
        lines.append('[[ -z ${skip_global_compinit-} ]] && { typeset -g _aos_gci=1; skip_global_compinit=1 }')
    return '\n'.join(lines) + '\n'


def _zshrc():
    return '\n'.join([
        'if (( ${+_aos_real} )); then ZDOTDIR=$_aos_real; (( ${+_aos_realx} )) && export ZDOTDIR; else unset ZDOTDIR; fi',
        'command rm -rf -- $_aos_tmp',      # gone before anything of the user's runs (even an "exec tmux" in their .zshrc)
        '(( ${+_aos_gci} )) && { unset skip_global_compinit _aos_gci; autoload -Uz compinit && compinit }',
        '[[ -r ${ZDOTDIR:-$HOME}/.zshrc ]] && source ${ZDOTDIR:-$HOME}/.zshrc',
        f'typeset -g _aos_call={shlex.quote(AOSCALL)}',
        f'typeset -ga _aos_py=({shlex.quote(sys.executable)} {shlex.quote(os.path.realpath(__file__))})',
        f'source {shlex.quote(SHELL_ZSH)}',
        'unset _aos_tmp _aos_real _aos_realx',
    ]) + '\n'


def enter():
    """A bare aoscall on a terminal: exec `zsh -i` with a temporary ZDOTDIR. Never returns (exit 127 without zsh)."""
    zsh = shutil.which('zsh')
    if not zsh:
        print('error: aoscall: zsh not found (the interactive shell needs zsh; "aoscall ROOT [argv...]" works without it)')
        sys.exit(127)
    try:
        gci = 'skip_global_compinit' in open('/etc/zsh/zshrc', encoding='utf-8', errors='replace').read()
    except OSError:
        gci = False
    tmp = tempfile.mkdtemp(prefix='aoscall-zsh-')
    try:
        with open(os.path.join(tmp, '.zshenv'), 'w', encoding='utf-8') as f:
            f.write(_zshenv(tmp, os.environ.get('ZDOTDIR'), gci))
        with open(os.path.join(tmp, '.zshrc'), 'w', encoding='utf-8') as f:
            f.write(_zshrc())
        env = dict(os.environ, ZDOTDIR=tmp)
        sys.stdout.flush()
        os.execve(zsh, ['zsh', '-i'], env)
    except OSError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f'error: aoscall: cannot start zsh: {e}')
        sys.exit(126)


# ----- what can come next -----

def parse_usage(line, prefix):
    """The words a usage line offers: [(word, more)] -- more when the word is followed by "..." (it has words of its own).
    None when the line is not "usage: ..." (after an optional "error: ")."""
    line = (line or '').strip()
    if line.startswith('error: '):
        line = line[len('error: '):]
    if not line.startswith('usage: '):
        return None
    s = line[len('usage: '):]
    for p in prefix:
        if s.split(' ', 1)[0] == p:
            s = s.split(' ', 1)[1] if ' ' in s else ''
    out, seen = [], set()
    for seg in s.split('|'):
        toks = seg.split()
        if not toks or not _WORD.match(toks[0]) or toks[0] in seen:
            continue
        seen.add(toks[0])
        out.append((toks[0], len(toks) > 1 and toks[1] == '...'))
    return out


def probe(root, prefix):
    """Ask root (a .sock / .in.out answerer) for its usage with argv = prefix: [(word, more)], 'dead' (126), or None."""
    try:
        p = subprocess.run([sys.executable, AOSCALL, root] + list(prefix), stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode == 126:
        return 'dead'
    first = p.stdout.decode('utf-8', 'replace').split('\n', 1)[0]
    return parse_usage(first, prefix)


def _answers(p):
    m = L.method(p)
    return bool(m) and m[0] in ('sock', 'inout')


def fs_children(d):
    """Names under d that call rule 4 reaches (x.sock and x.in+x.out count as x); dot names are skipped."""
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    out = []
    for n in names:
        if n.startswith('.'):
            continue
        if n.endswith('.sock') and L.is_sock(os.path.join(d, n)):
            n = n[:-len('.sock')]
        elif n.endswith('.in') and L.is_fifo(os.path.join(d, n[:-3] + '.out')):
            n = n[:-len('.in')]
        elif n.endswith('.out') and L.is_fifo(os.path.join(d, n[:-4] + '.in')):
            continue
        if n in out or not L._name_ok(n):
            continue
        if L.resolve(d, [n]) is not None:
            out.append(n)
    return out


def words(d, w=None):
    d = os.path.abspath(d)
    if w is None:
        out = fs_children(d)
        if _answers(d):
            r = probe(d, [])
            out += [x for x, _ in r] if isinstance(r, list) else []
    else:
        sub = os.path.join(d, w)
        out = fs_children(sub) if L._name_ok(w) and os.path.isdir(sub) else []
        r = None
        if L._name_ok(w) and _answers(sub):
            r = probe(d, [w])
        elif _answers(d):
            top = probe(d, [])
            if isinstance(top, list) and (w, True) in top:
                r = probe(d, [w])
        out += [x for x, _ in r] if isinstance(r, list) else []
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def has(d, word):
    """0: an aos entry of d; 1: not ours (let the user's handler have it); 3: d itself takes any word (send it, say so)."""
    d = os.path.abspath(d)
    if not L._name_ok(word):
        return 1
    r = L.resolve(d, [word])
    if r is None:
        return 1
    kind, _target, rest = r
    if not rest:
        return 0
    if kind == 'exec':
        return 3
    u = probe(d, [])
    if u == 'dead':
        return 1
    if u is None:
        return 3
    return 0 if word in [x for x, _ in u] else 1


def main(argv):
    if len(argv) >= 2 and argv[0] == 'words' and len(argv) <= 3:
        for x in words(argv[1], argv[2] if len(argv) == 3 else None):
            print(x)
        return 0
    if len(argv) == 3 and argv[0] == 'has':
        return has(argv[1], argv[2])
    print('error: usage: aoscallsh.py words DIR [WORD] | has DIR WORD')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
