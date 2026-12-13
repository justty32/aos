# ecaguardscan.py: the helpers of ecaguard.py (12-13, line alt-guard-1213b; split off for the 300-line limit) -- what
# ecashell / ecastepsrun do not keep and the guard needs: $HOME written out before the command is read (home_text),
# the folder `env -C DIR` runs its program in (env_dir), the folders git is pointed at with --work-tree / --git-dir
# (git_trees), and the nesting of ( ), { }, $( ), `...` and <( ) in the command's own text (Nest: is a word inside a
# $(...) or inside a group whose output goes to a pipe); and the word tables of the first and third rules (rm_args,
# git_kind, find_kind, time_word). None of it runs anything.
import re

import ecashell as S
import ecastepsbash as B

STASH_KEEP = set('drop clear list show pop apply branch create store'.split())
GIT_OPT_ARG = {'-C', '-c', '--git-dir', '--work-tree', '--namespace'}
FIND_EXEC = ('-exec', '-execdir', '-ok', '-okdir')
FIND_WRAP = {'env', 'sudo', 'command', 'nice', 'nohup', 'busybox'}
RM_WORD = re.compile(r'(?<![\w./-])rm(?![\w.-])')
WILD = re.compile(r'[*?\[$`]')
HOME_VAR = re.compile(r'(?<!\\)\$(?:\{HOME\}|HOME(?![A-Za-z0-9_]))')
HOME_SET = re.compile(r'(?:^|[\s;&|(])(?:export\s+|local\s+|declare\s+)?HOME=')
SAFE_HOME = re.compile(r'^/[A-Za-z0-9._/+-]*$')
VAR = re.compile(r'^\$(?:\{(HOME|PWD)\}|(HOME|PWD)(?![A-Za-z0-9_]))')
PIPED = re.compile(r'[ \t]*(?:\d*(?:[<>]+|&>>?)&?[ \t]*[^\s|;&()<>]*[ \t]*)*\|(?!\|)')
HEREDOC = re.compile(r'<<(-?)[ \t]*(["\']?)([^\s;&|()<>"\']+)\2')
WORD_END = ' \t\n;&|()<>'


def home_text(command, home):
    """$HOME and ${HOME} in the command written out as the home folder (as ~ is), unless the command sets HOME itself or
    the home is not a plain path. A $HOME in single quotes is written out too: the guard may then be stricter, never
    looser."""
    if not home or not SAFE_HOME.match(home) or '$' not in command or HOME_SET.search(command):
        return command
    return HOME_VAR.sub(home.rstrip('/') or '/', command)


def var_path(p, home, here):
    """A path that starts with $HOME / ${HOME} / $PWD / ${PWD} -> written out (PWD: the folder of its command), or None."""
    m = VAR.match(p)
    if not m:
        return None
    base = home if (m.group(1) or m.group(2)) == 'HOME' else here
    return base + p[m.end():] if base else None


def env_dir(c, here):
    """The folder the program of command c runs in when an `env -C DIR` / `env --chdir=DIR` launches it: -> (folder or
    None when not known, found)."""
    ws = [w for w in c['words'] if not w.get('redir')]
    for k, w in enumerate(ws):
        if w['quoted'] or w['text'].rsplit('/', 1)[-1] != 'env':
            continue
        j = k + 1
        while j < len(ws) and ws[j]['text'].startswith('-'):
            t, d = ws[j]['text'], None
            if t == '-C' and j + 1 < len(ws):
                d, j = ws[j + 1], j + 1
            elif t.startswith('-C') and len(t) > 2:
                d = dict(ws[j], text=t[2:])
            elif t.startswith('--chdir='):
                d = dict(ws[j], text=t.split('=', 1)[1])
            if d is not None:
                if d['subst'] or (here is None and not d['text'].startswith(('/', '~'))):
                    return None, True
                return B.join(here, d['text']), True
            j += 2 if t in ('-u', '-S') else 1
        return here, False
    return here, False


def git_trees(texts, here):
    """git's global options -> the folders --work-tree and --git-dir point at (a git dir named .git: the folder it is
    in), each as written (a relative one joined to the folder of -C / the command)."""
    d, out, i = here, [], 0
    while i < len(texts) and texts[i].startswith('-'):
        t = texts[i]
        name, val = (t.split('=', 1) + [None])[:2] if t.startswith('--') else (t, None)
        if name in ('-C', '--work-tree', '--git-dir') and val is None and i + 1 < len(texts):
            val, i = texts[i + 1], i + 1
        if name == '-C' and val is not None:
            d = B.join(d, val) if (d or val.startswith(('/', '~'))) and '$' not in val else None
        elif name in ('--work-tree', '--git-dir') and val is not None:
            if name == '--git-dir' and val.rstrip('/').endswith('/.git'):
                val = val.rstrip('/')[:-5] or '/'
            out.append(val if val.startswith(('/', '~', '$')) or d is None else B.join(d, val))
        i += 1
    return out


class Nest:
    """The ( ), { }, $( ), `...`, <( ) of a command's text, by a small scan (quotes, comments and here-documents
    skipped; a case pattern's ")" may close a group early). Offsets are UTF-8 bytes counted from 0, as ecashell's start
    - 1."""

    def __init__(self, command):
        s = command.encode('utf-8', 'surrogatepass').decode('latin-1')
        self.s, self.spans = s, []
        stack, i, n, dq, pending = [], 0, len(s), False, []
        while i < n:
            ch, prev = s[i], s[i - 1] if i else ' '
            if ch == '\\':
                i += 2
                continue
            if ch == '`':
                if stack and stack[-1][0] == 'B':
                    k, o, dq = stack.pop()
                    self.spans.append(('B', o, i))
                else:
                    stack.append(('B', i, dq))
                    dq = False
            elif dq:
                if ch == '"':
                    dq = False
                elif ch == '$' and s[i + 1:i + 2] == '(':
                    stack.append(('A' if s[i + 2:i + 3] == '(' else 'S', i, True))
                    dq, i = False, i + 1
            elif ch == '"':
                dq = True
            elif ch == "'":
                j = i + 1
                while j < n and s[j] != "'":
                    j += 2 if prev == '$' and s[j] == '\\' else 1
                i = j
            elif ch == '#' and prev in WORD_END:
                j = s.find('\n', i)
                i = (n if j < 0 else j) - 1
            elif ch == '<' and s[i + 1:i + 2] == '<' and s[i + 2:i + 3] != '<':
                m = HEREDOC.match(s, i)
                if m:
                    pending.append((m.group(3), m.group(1) == '-'))
                    i = m.end() - 1
            elif ch == '\n' and pending:
                i = self._bodies(s, i + 1, pending) - 1
                pending = []
            elif ch == '(':
                kind = 'A' if prev == '$' and s[i + 1:i + 2] == '(' else 'S' if prev in '$<>' else \
                    'P' if stack and stack[-1][0] == 'A' else 'G'
                stack.append((kind, i - (prev == '$'), dq))
            elif ch == ')' and stack and stack[-1][0] in 'ASPG':
                k, o, dq = stack.pop()
                self.spans.append((k, o, i))
            elif ch == '{' and prev in WORD_END + '{' and s[i + 1:i + 2] in ('', ' ', '\t', '\n'):
                stack.append(('C', i, dq))
            elif ch == '}' and prev in ' \t\n;&' and s[i + 1:i + 2] in ('',) + tuple(WORD_END) and stack \
                    and stack[-1][0] == 'C':
                k, o, dq = stack.pop()
                self.spans.append((k, o, i))
            i += 1

    @staticmethod
    def _bodies(s, i, pending):
        for delim, strip in pending:
            while i < len(s):
                e = s.find('\n', i)
                e = len(s) if e < 0 else e
                line = s[i:e].lstrip('\t') if strip else s[i:e]
                i = e + 1
                if line == delim:
                    break
        return i

    def why_out(self, pos):
        """-> why the output of the word at pos goes to a pipe or into a $(...), or None."""
        for k, o, e in sorted((x for x in self.spans if x[1] < pos < x[2]), key=lambda x: -x[1]):
            if k in 'SAB':
                return 'inside $(...), backquotes or <(...)'
            if k in 'GC' and PIPED.match(self.s, e + 1):
                return 'in a %s group whose output goes to a pipe' % ('( )' if k == 'G' else '{ }')
        return None


def rm_args(args):
    rec, words, wild, ended = False, [], False, False
    for a in args:
        t = a['text']
        if not ended and t == '--':
            ended = True
        elif not ended and t.startswith('--'):
            rec = rec or t == '--recursive'
        elif not ended and t.startswith('-') and len(t) > 1:
            rec = rec or 'r' in t or 'R' in t
        else:
            words.append(a)
            wild = wild or a['subst'] or bool(WILD.search(t))
    return rec, words, wild


def git_kind(texts):
    """git's arguments -> (sub, what it destroys, deny | unsure) or (None, None, None)."""
    i = 0
    while i < len(texts) and texts[i].startswith('-'):
        i += 2 if texts[i] in GIT_OPT_ARG else 1
    if i >= len(texts):
        return None, None, None
    sub, rest = texts[i], texts[i + 1:]
    opts = rest[:rest.index('--')] if '--' in rest else rest
    short = ''.join(x[1:] for x in opts if x[:1] == '-' and x[1:2] not in ('-', ''))
    if sub == 'reset' and '--hard' in opts:
        return sub, 'git reset --hard', 'deny'
    if sub == 'reset' and ({'--merge', '--keep'} & set(opts)):
        return sub, 'git reset %s' % ('--merge' if '--merge' in opts else '--keep'), 'unsure'
    if sub == 'clean' and ('--force' in opts or 'f' in short) and not ('--dry-run' in opts or 'n' in short):
        return sub, 'git clean -f', 'deny'
    if sub in ('checkout', 'restore') and any(x in ('.', './', ':/', '*') for x in rest):
        if sub == 'restore' and ({'--staged', '-S'} & set(rest)) and not ({'--worktree', '-W'} & set(rest)):
            return None, None, None
        return sub, 'git %s of the whole tree' % sub, 'deny'
    if sub == 'checkout' and ('--force' in opts or 'f' in short):
        return sub, 'git checkout -f', 'deny'
    if sub == 'switch' and ({'--discard-changes', '--force'} & set(opts) or 'f' in short):
        return sub, 'git switch --discard-changes', 'deny'
    if sub == 'rm' and ('r' in short or '--recursive' in opts) and '--cached' not in opts:
        return sub, 'git rm -r', 'deny'
    if sub == 'worktree' and rest[:1] == ['remove'] and ('--force' in opts or 'f' in short):
        return sub, 'git worktree remove --force', 'deny'
    if sub == 'stash' and (rest[0] if rest else '') not in STASH_KEEP:
        return sub, 'git stash', 'deny'
    return None, None, None


def find_kind(t):
    """find's arguments -> (what it destroys, deny | unsure) or (None, None)."""
    if '-delete' in t:
        return 'find -delete', 'deny'
    got = None, None
    for k, x in enumerate(t):
        if x not in FIND_EXEC:
            continue
        j = k + 1
        while j < len(t) and (S.basename(t[j]) in FIND_WRAP or (j > k + 1 and t[j].startswith('-'))):
            j += 1
        b = S.basename(t[j]) if j < len(t) else ''
        if b == 'rm':
            return 'find -exec rm', 'deny'
        if b in S.SHELLS and any(RM_WORD.search(y) for y in t[j + 1:]):
            got = 'find -exec %s -c ... rm' % b, 'unsure'
    return got


def time_word(c):
    """The command starts with bash's own `time` (after assignments and !): the alias of the next word still counts."""
    for w in c['words']:
        if w.get('redir') or (not w['quoted'] and w['text'] in S.KEYWORD) or S.ASSIGN.match(w['raw']):
            continue
        return w['raw'] == 'time'
    return False
