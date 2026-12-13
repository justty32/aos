# ecaguard.py: eca-guard-hook's judging (12-13, line alt-guard-1213; README.md "護欄（guard）") -- one Bash command of a
# PreToolUse, read with eca-steps-view's reading (ecastepsrun.bash: ecashell, the folder after cd, what each program
# reads and writes), judged by three rules before it runs: no-destroy-outside-scratch, no-heredoc-into-repo (both as
# anchor-1213's anchors-view/*.lua judge them, but with the command's own text: which program a redirection belongs to
# is known here) and no-bare-ls. Each rule says allow | deny | unsure (| note: a bare ls on its own) with why.
# judge(command, cwd, places) -> {verdict, rules: {name: verdict}, why: [...], reason: the English sentence(s) for the
# model when denied}. The folder of each command is taken from ecastepsrun.bash itself: folder_at is wrapped below (it
# is looked up in that module each time it is called); tests/34m-guard.sh pins that this still works.
import re

import ecashell as S
import ecastepsbash as B
import ecastepsrun as R

COMMAND_MAX = 65536               # a longer command is not read: unsure
RULES = ('no-destroy-outside-scratch', 'no-heredoc-into-repo', 'no-bare-ls')
SCRATCH = ['~/.aos/scratch/', '~/aos9/scratch/', '/tmp/', '$TMPDIR/']      # X/eca/guard/conf.json "scratch" overrides
REPOS = ['~/repo/']                                                        # ... and "repos"
ORDER = {'allow': 0, 'note': 1, 'unsure': 2, 'deny': 3}
TMPRE = re.compile(r'^\$\{?TMPDIR\}?(/.*)$')
WILD = re.compile(r'[*?\[$`]')
WRITE_OPS = ('>', '>>', '>|', '&>', '&>>', '<>')
CONTENT = ('cat', 'echo', 'printf')
STASH_KEEP = set('drop clear list show pop apply branch create store'.split())
GIT_OPT_ARG = {'-C', '-c', '--git-dir', '--work-tree', '--namespace'}
CUE = {'--recursive', '-delete', '--hard', 'clean', 'reset', 'rm'}
FIND_EXEC = ('-exec', '-execdir', '-ok', '-okdir')

_seen = None
_folder_at = R.folder_at


def _recording_folder_at(lists, c, effects, cwd):
    here = _folder_at(lists, c, effects, cwd)
    if _seen is not None:
        _seen.append((c, here))
    return here


R.folder_at = _recording_folder_at


class Places:
    """Where a path is: under a scratch folder, in a repo, elsewhere, or not known (anchor-1213 lib/view.lua's place and
    under_any). home: for ~ (None: ~ stays as it is); tmpdir: $TMPDIR (None: a path saying $TMPDIR counts as scratch)."""

    def __init__(self, home=None, tmpdir=None, scratch=None, repos=None):
        self.home, self.tmpdir = home, tmpdir
        self.scratch = list(SCRATCH if scratch is None else scratch)
        self.repos = list(REPOS if repos is None else repos)

    def tilde(self, p):
        if self.home and (p == '~' or p.startswith('~/')):
            return self.home + p[1:]
        return p

    def place(self, p):
        """-> ('path', folded path, inner) | ('tmpdir', p, False) | ('unknown', why, False). inner: the path had a glob
        or $X after this folder (what goes is inside it)."""
        p = p.replace('"', '').replace("'", '')
        m = TMPRE.match(p)
        if m:
            if not self.tmpdir:
                return 'tmpdir', p, False
            p = self.tmpdir + m.group(1)
        inner = False
        w = WILD.search(p)
        if w:
            cut = w.start()
            if p[cut] in '$`' and (cut == 0 or p[cut - 1] == '/'):
                return 'unknown', 'comes from a variable or $(...)', False
            head = p[:cut]
            if '/' not in head:
                return 'unknown', 'a glob with no folder before it', False
            p, inner = head.rsplit('/', 1)[0] or '/', True
        if not p.startswith(('/', '~')):
            return 'unknown', 'a relative path with no known folder', False
        return 'path', B.norm(self.tilde(p)), inner

    def under(self, kind, q, inner, roots):
        for r in roots:
            root, m = r, TMPRE.match(r)
            if m:
                if kind == 'tmpdir':
                    return r
                root = self.tmpdir + m.group(1) if self.tmpdir else None
            if root and kind == 'path':
                root = B.norm(self.tilde(root))
                root = '/' if root == '/' else root + '/'
                qq = (q if q == '/' else q + '/') if inner else q
                if len(qq) > len(root) - (1 if inner else 0) and qq.startswith(root):
                    return r
        return None

    def where(self, p):
        """-> ('scratch' | 'repo' | 'else' | 'unknown', text)."""
        kind, q, inner = self.place(p)
        if kind == 'unknown':
            return 'unknown', '%s (%s)' % (p, q)
        txt = q + ('/...' if inner else '')
        if self.under(kind, q, inner, self.scratch):
            return 'scratch', txt
        if self.under(kind, q, inner, self.repos):
            return 'repo', txt
        return 'else', txt


def items(p, c, here, kind, by):
    """The paths program p (command c, run in here) reads or writes, by eca-steps-view's table."""
    v = B.Steps()
    B.program_io(v, p, c, here)
    return [it['path'] for it in getattr(v, kind) if it.get('by') == by]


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
    """git's arguments -> (sub, what it destroys) or (None, None)."""
    i = 0
    while i < len(texts) and texts[i].startswith('-'):
        i += 2 if texts[i] in GIT_OPT_ARG else 1
    if i >= len(texts):
        return None, None
    sub, rest = texts[i], texts[i + 1:]
    if sub == 'reset' and '--hard' in rest:
        return sub, 'git reset --hard'
    if sub == 'clean' and any(x == '--force' or (x[:1] == '-' and x[1:2] != '-' and 'f' in x) for x in rest):
        return sub, 'git clean -f'
    if sub in ('checkout', 'restore') and any(x in ('.', './', ':/', '*') for x in rest):
        if sub == 'restore' and ({'--staged', '-S'} & set(rest)) and not ({'--worktree', '-W'} & set(rest)):
            return None, None
        return sub, 'git %s of the whole tree' % sub
    if sub == 'stash' and (rest[0] if rest else '') not in STASH_KEEP:
        return sub, 'git stash'
    return None, None


def destroy(c, here, p, pl, out):
    """no-destroy-outside-scratch on one program: adds (verdict, text) to out."""
    if p['dynamic']:
        cue = [a['text'] for a in p['args'] if a['text'] in CUE or re.match(r'-[^-]*[rR]', a['text'])]
        if cue:
            out.append(('unsure', 'the program name %s comes from a variable and its arguments have %s'
                        % (p['word']['raw'], cue[0])))
        elif c['ctx'] in ('sh-c', 'eval'):
            out.append(('unsure', 'a script made when it runs (%s inside %s): not seen' % (p['word']['raw'], c['ctx'])))
        return
    n, what, targets = p['name'], None, []
    if n == 'rm':
        rec, words, wild = rm_args(p['args'])
        if 'xargs' in p['via']:
            out.append(('unsure', 'rm fed by xargs: what it deletes comes from its input'))
        elif rec or wild:
            what, targets = ('rm -r' if rec else 'rm on a glob / $(...)'), items(p, c, here, 'wrote', 'rm')
    elif n == 'find':
        t = [a['text'] for a in p['args']]
        exec_rm = any(x in FIND_EXEC and k + 1 < len(t) and S.basename(t[k + 1]) == 'rm' for k, x in enumerate(t))
        if '-delete' in t or exec_rm:
            what = 'find -delete' if '-delete' in t else 'find -exec rm'
            targets = items(p, c, here, 'read', 'find')
    elif n == 'git':
        sub, what = git_kind([a['text'] for a in p['args']])
        if what:
            targets = items(p, c, here, 'wrote', 'git ' + sub)
    if not what:
        return
    if not targets:
        out.append(('unsure', what + ': no path can be told for it'))
    outs = []
    for t in targets:
        w, txt = pl.where(t)
        if w == 'unknown':
            out.append(('unsure', '%s: %s' % (what, txt)))
        elif w != 'scratch':
            outs.append(txt)
    if outs:
        out.append(('deny', '`%s` would reach %s, outside the scratch folders (%s). Deleting or resetting is allowed '
                    'only under a scratch folder: cd to your scratch folder first and use paths under it; if something '
                    'outside really has to go, ask the person' % (what, ', '.join(outs), ' '.join(pl.scratch))))


def heredoc(c, here, p, pl, out):
    """no-heredoc-into-repo on one simple command."""
    content = p is None or (not p['dynamic'] and p['name'] in CONTENT)
    for w in c['words']:
        op = w.get('op', '')
        if not (op in WRITE_OPS or (op == '>&' and not w['text'].isdigit() and w['text'] != '-')):
            continue
        v = B.Steps()
        v.path('wrote', w, here, op)
        if not v.wrote or not content:
            continue
        where, txt = pl.where(v.wrote[0]['path'])
        name = p['name'] if p else '(no program)'
        if where == 'repo':
            out.append(('deny', '`%s %s` would write %s, a file in the repo, by hand (a here-document, echo, printf or '
                        'cat). Use the Write tool for file content (or Edit to change a file)' % (name, op, txt)))
        elif where == 'unknown':
            out.append(('unsure', '`%s %s` writes %s' % (name, op, txt)))
    if p is None or p['dynamic']:
        return
    if p['name'] == 'tee':
        for t in items(p, c, here, 'wrote', 'tee'):
            where, txt = pl.where(t)
            if where == 'repo':
                out.append(('deny', '`tee` would write %s, a file in the repo. Use the Write tool for file content (or '
                            'Edit to change a file)' % txt))
            elif where == 'unknown':
                out.append(('unsure', '`tee` writes %s' % txt))
    if p['name'] in S.SHELLS and S.shell_args(p['args'])['stdin']:
        where, txt = pl.where(here) if here else ('unknown', 'the folder is not known')
        if where == 'repo':
            out.append(('deny', '`%s` would read its commands from stdin (a here-document or a pipe) while the folder %s '
                        'is in the repo; a here-document that ends early runs the rest as commands right there. Write '
                        'the script with the Write tool into your scratch folder and run `bash FILE`, or cd to your '
                        'scratch folder first' % (p['name'], txt)))
        elif where == 'unknown':
            out.append(('unsure', '`%s` reads its commands from stdin and %s' % (p['name'], txt)))


def bare_ls(c, p, out):
    """no-bare-ls on one program: deny inside $(...), backquotes, <(...) or on the left of a pipe; note when alone."""
    if p is None or p['dynamic'] or p['name'] != 'ls' or p['word']['raw'] != 'ls' or p['via']:
        return
    if c['ctx'] == 'subst' or c.get('after') in ('|', '|&'):
        out.append(('deny', 'a bare `ls` inside $(...), backquotes or on the left of a pipe: on this machine `ls` is an '
                    'alias of eza, which has hung there and not come back. Use /bin/ls (or `command ls`), or the Glob '
                    'tool'))
    else:
        out.append(('note', 'a bare `ls` on its own'))


def judge(command, cwd, pl):
    found = {r: [] for r in RULES}
    global _seen
    if not isinstance(command, str):
        found[RULES[0]].append(('unsure', 'Bash without a command string'))
    elif len(command) > COMMAND_MAX:
        for r in RULES[:2]:
            found[r].append(('unsure', 'the command is longer than %d characters: not read' % COMMAND_MAX))
    else:
        _seen = []
        try:
            view = R.bash(command, cwd)
            seen = _seen
        except RecursionError:
            view, seen = {'partial_why': ['nested too deep to read']}, []
        except S.TooDeep as x:
            view, seen = {'partial_why': [str(x)[:200]]}, []
        finally:
            _seen = None
        if not seen and view.get('partial_why'):      # too many commands, too deep: nothing read one by one
            for r in RULES[:2]:
                found[r].append(('unsure', 'not read: ' + '; '.join(view.get('partial_why') or ['no command'])))
        for c, here in seen:
            p = S.program(c)
            if p:
                destroy(c, here, p, pl, found[RULES[0]])
                bare_ls(c, p, found[RULES[2]])
            heredoc(c, here, p, pl, found[RULES[1]])
    rules, why, deny = {}, [], []
    for r in RULES:
        v = max([x for x, _ in found[r]] or ['allow'], key=ORDER.get)
        if v != 'allow':
            rules[r] = v
        for x, t in found[r]:
            why.append('%s: %s: %s' % (r, x, t))
            if x == 'deny' and t not in deny:
                deny.append('[aos guard: %s] %s.' % (r, t))
    verdict = max(list(rules.values()) or ['allow'], key=ORDER.get)
    return {'verdict': verdict, 'rules': rules, 'why': why, 'reason': ' '.join(deny)}
