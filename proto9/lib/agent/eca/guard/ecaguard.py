# ecaguard.py: eca-guard-hook's judging of one Bash command of a PreToolUse before it runs (README.md).
# The command is read with eca-steps-view's reading (ecastepsrun.bash: ecashell, the folder after cd, what each program reads and writes), judged by three rules
# before it runs: no-destroy-outside-scratch, no-heredoc-into-repo (both as the anchors-view/*.lua of an earlier
# prototype judged them, but with the command's own text: which program a redirection belongs to is known here) and
# no-bare-ls. Each rule says allow | deny | unsure (| note: a bare ls on its own) with why. judge(command, cwd,
# places) -> {verdict, rules: {name: verdict}, why: [...], reason: the English sentence(s) for the model when denied}.
# The folder of each command is taken from ecastepsrun.bash itself: folder_at is wrapped below (it is looked up in
# that module each time it is called; when it was not called at all the command is unsure: "folder tracking not
# active"); $HOME is written out before the command is read, $PWD is the folder of its command, `env -C DIR` moves its
# program, git's --work-tree / --git-dir are targets, and a bare ls in a ( ) / { } group piped or in a $(...) is seen
# (ecaguardscan.py).
import os
import re

import ecaguardrules as N
import ecaguardscan as X
import ecashell as S
import ecastepsbash as B
import ecastepsrun as R

COMMAND_MAX = 65536               # a longer command is not read: unsure
RULES = N.RULES
SCRATCH = ['~/aos/scratch/', '/tmp/', '$TMPDIR/']                         # X/eca/guard/conf.json "scratch" overrides
REPOS = ['~/repo/']                                                        # ... and "repos"
ORDER = {'allow': 0, 'note': 1, 'unsure': 2, 'deny': 3}
TMPRE = re.compile(r'^\$\{?TMPDIR\}?(/.*)$')
WILD = X.WILD     # a glob or $X in a path
WRITE_OPS = ('>', '>>', '>|', '&>', '&>>', '<>')
CONTENT = ('cat', 'echo', 'printf', ':', 'true')
CUE = {'--recursive', '-delete', '--hard', 'clean', 'reset', 'rm'}
NOT_READ = ('a function is defined', 'alias keeps', 'trap keeps', 'a script run with')     # ecastepsrun.partial_why
CUE_DESTROY = re.compile(r'(?<![\w./-])(?:rm|shred)(?![\w.-])|-delete\b|\bgit\b[^\n;|&]*\b(?:reset|clean|checkout|restore'
                         r'|stash|switch|worktree)\b')
CUE_WRITE = re.compile(r'>(?!&)|\btee\b|<<(?!<)')

_seen = None
_folder_at = R.folder_at


def _recording_folder_at(lists, c, effects, cwd):
    here = _folder_at(lists, c, effects, cwd)
    if _seen is not None:
        _seen.append((c, here))
    return here


R.folder_at = _recording_folder_at


class Places:
    """Where a path is: under a scratch folder, in a repo, elsewhere, or not known (as an earlier prototype's lib/view.lua
    place and under_any). home: for ~ (None: ~ stays as it is); tmpdir: $TMPDIR (None: unset, so $TMPDIR is '' as in bash and the rest is a plain path)."""

    def __init__(self, home=None, tmpdir=None, scratch=None, repos=None, off=()):
        self.home, self.tmpdir = home, tmpdir
        self.off = tuple(off)      # the rules switched off: not judged
        self.home_var = home        # what $HOME is in the command being judged (None: the command sets HOME itself)
        self.scratch = list(SCRATCH if scratch is None else scratch)
        self.repos = list(REPOS if repos is None else repos)

    def tilde(self, p):
        if self.home and (p == '~' or p.startswith('~/')):
            return self.home + p[1:]
        return p

    def place(self, p, here=None):
        """-> ('path', folded path, inner) | ('unknown', why, False). inner: the path had a glob
        or $X after this folder (what goes is inside it). $HOME / $PWD at the start: the home / here."""
        p = p.replace('"', '').replace("'", '')
        p = X.var_path(p, self.home_var, here) or p
        m = TMPRE.match(p)
        if m:
            p = (self.tmpdir or '') + m.group(1)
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
                root = self.tmpdir + m.group(1) if self.tmpdir and self.tmpdir != '/' else None
            if root and kind == 'path':
                root = B.norm(self.tilde(root))
                root = '/' if root == '/' else root + '/'
                qq = (q if q == '/' else q + '/') if inner else q
                if len(qq) > len(root) - (1 if inner else 0) and qq.startswith(root):
                    return r
        return None

    def real_roots(self, roots):
        """The folders of roots as they really are (links resolved), next to the written ones: /tmp may itself be a link."""
        out = []
        for r in roots:
            m = TMPRE.match(r)
            if m:
                r = self.tmpdir + m.group(1) if self.tmpdir and self.tmpdir != '/' else None
            if r:
                r = B.norm(self.tilde(r))
                out += [r, os.path.realpath(r)]
        return out

    def where(self, p, here=None, leaf=False):
        """-> ('scratch' | 'repo' | 'else' | 'unknown', text). A path that is scratch by its text is judged by where it
        really leads when a link on the way points out of the scratch folders (leaf: the last name itself is what goes,
        as for rm of a link, so a link there is not followed unless the path ends in /)."""
        kind, q, inner = self.place(p, here)
        if kind == 'unknown':
            return 'unknown', '%s (%s)' % (p, q)
        txt = q + ('/...' if inner else '')
        if self.under(kind, q, inner, self.scratch):
            d, b = os.path.split(q)
            rq = os.path.join(os.path.realpath(d), b) if leaf and not inner and not p.rstrip('"\'').endswith('/') and b else os.path.realpath(q)
            if rq == q or self.under(kind, rq, inner, self.real_roots(self.scratch)):
                return 'scratch', txt
            txt = '%s (really %s)' % (txt, rq + ('/...' if inner else ''))
            return ('repo' if self.under(kind, rq, inner, self.real_roots(self.repos)) else 'else'), txt
        if self.under(kind, q, inner, self.repos):
            return 'repo', txt
        return 'else', txt


def items(p, c, here, kind, by, skip=()):
    """The paths program p (command c, run in here) reads or writes, by eca-steps-view's table (skip: items whose what
    is one of these)."""
    v = B.Steps()
    B.program_io(v, p, c, here)
    return [it['path'] for it in getattr(v, kind) if it.get('by') == by and it.get('what') not in skip]


def destroy(c, here, p, pl, out, pwd):
    """no-destroy-outside-scratch on one program (run in here; pwd: what $PWD is, the shell's folder): adds (verdict,
    text) to out."""
    if p['dynamic']:
        cue = [a['text'] for a in p['args'] if a['text'] in CUE or re.match(r'-[^-]*[rR]', a['text'])]
        if cue:
            out.append(('unsure', 'the program name %s comes from a variable and its arguments have %s'
                        % (p['word']['raw'], cue[0])))
        elif c['ctx'] in ('sh-c', 'eval'):
            out.append(('unsure', 'a script made when it runs (%s inside %s): not seen' % (p['word']['raw'], c['ctx'])))
        return
    n, what, targets, level = p['name'], None, [], 'deny'
    if n == 'busybox' and p['args'] and p['args'][0]['text'] == 'rm':
        p = dict(p, name='rm', path='rm', word=p['args'][0], args=p['args'][1:])
        n = 'rm'
    if n == 'rm':
        rec, words, wild = X.rm_args(p['args'])
        if 'xargs' in p['via']:
            out.append(('unsure', 'rm fed by xargs: what it deletes comes from its input'))
        elif rec or wild:
            what, targets = ('rm -r' if rec else 'rm on a glob / $(...)'), items(p, c, here, 'wrote', 'rm')
    elif n == 'find':
        what, level = X.find_kind([a['text'] for a in p['args']])
        if what:
            targets = items(p, c, here, 'read', 'find')
    elif n == 'git':
        texts = [a['text'] for a in p['args']]
        sub, what, level = X.git_kind(texts)
        if what:
            skip = ('repo',) if sub == 'worktree' else ()
            targets = items(p, c, here, 'wrote', 'git ' + sub, skip) + X.git_trees(texts, here)
    if not what:
        return
    if not targets:
        out.append(('unsure', what + ': no path can be told for it'))
    slashed = {os.path.basename(a['text'].replace('"', '').replace("'", '').rstrip('/')) for a in p['args'] if a['text'].rstrip('"\'').endswith('/')}
    outs = []
    for t in targets:
        w, txt = pl.where(t, pwd, n in ('rm', 'find') and os.path.basename(t) not in slashed)
        if w == 'unknown':
            out.append(('unsure', '%s: %s' % (what, txt)))
        elif w != 'scratch' and txt not in outs:
            outs.append(txt)
    if not outs:
        return
    if level == 'unsure':
        out.append(('unsure', '`%s` may reach %s, outside the scratch folders' % (what, ', '.join(outs))))
    elif what == 'git stash':
        out.append(('deny', '`git stash` would take the uncommitted changes of %s away, also those someone else is working '
                    'on there. Leave the tree as it is: commit only your own files, or ask the person' % ', '.join(outs)))
    else:
        out.append(('deny', '`%s` would reach %s, outside the scratch folders (%s). Deleting or resetting is allowed '
                    'only under a scratch folder: cd to your scratch folder first and use paths under it; if something '
                    'outside really has to go, ask the person' % (what, ', '.join(outs), ' '.join(pl.scratch))))


def heredoc(c, here, p, pl, out, ph):
    """no-heredoc-into-repo on one simple command (ph: the folder its program runs in, after env -C)."""
    content = p is None or (not p['dynamic'] and (p['name'] in CONTENT or (p['name'] == 'exec' and not p['args'])))
    for w in c['words']:
        op = w.get('op', '')
        if not (op in WRITE_OPS or (op == '>&' and not w['text'].isdigit() and w['text'] != '-')):
            continue
        v = B.Steps()
        v.path('wrote', w, here, op)
        if not v.wrote or not content:
            continue
        where, txt = pl.where(v.wrote[0]['path'], here)
        name = p['name'] if p else '(no program)'
        if where == 'repo':
            out.append(('deny', '`%s %s` would write %s, a file in the repo, by hand (a here-document, echo, printf or '
                        'cat). Use the Write tool for file content (or Edit to change a file)' % (name, op, txt)))
        elif where == 'unknown':
            out.append(('unsure', '`%s %s` writes %s' % (name, op, txt)))
    if p is None or p['dynamic']:
        return
    if p['name'] == 'tee':
        for t in items(p, c, ph, 'wrote', 'tee'):
            where, txt = pl.where(t, here)
            if where == 'repo':
                out.append(('deny', '`tee` would write %s, a file in the repo. Use the Write tool for file content (or '
                            'Edit to change a file)' % txt))
            elif where == 'unknown':
                out.append(('unsure', '`tee` writes %s' % txt))
    if p['name'] not in S.SHELLS | {'source', '.'}:
        return
    where, txt = pl.where(ph) if ph else ('unknown', 'the folder is not known')
    if p['name'] in S.SHELLS and S.shell_args(p['args'])['stdin']:
        if where == 'repo':
            out.append(('deny', '`%s` would read its commands from stdin (a here-document or a pipe) while the folder %s '
                        'is in the repo; a here-document that ends early runs the rest as commands right there. Write '
                        'the script with the Write tool into your scratch folder and run `bash FILE`, or cd to your '
                        'scratch folder first' % (p['name'], txt)))
        elif where == 'unknown':
            out.append(('unsure', '`%s` reads its commands from stdin and %s' % (p['name'], txt)))
    elif where in ('repo', 'unknown') and any(a.get('procsub') and a['text'].startswith('<(') for a in p['args']):
        out.append(('unsure', '`%s <(...)` runs a script another command makes, while the folder %s' % (
            p['name'], 'is in the repo (%s)' % txt if where == 'repo' else txt)))


def bare_ls(c, p, out, nest):
    """no-bare-ls on one program: deny inside $(...), backquotes, <(...), on the left of a pipe, or in a ( ) / { } group
    that is one of those; note when alone."""
    if p is None or p['dynamic'] or p['name'] != 'ls' or p['word']['raw'] != 'ls':
        return
    if p['via'] and not (p['via'] == ['time'] and X.time_word(c)):
        return
    why = None
    if c['ctx'] == 'subst' or c.get('after') in ('|', '|&'):
        why = 'inside $(...), backquotes or on the left of a pipe'
    elif c['parent'] is None and nest() is not None:
        why = nest().why_out(p['word']['start'] - 1)
    if why:
        out.append(('deny', 'a bare `ls` %s: its output is read here, and `ls` may be an alias that prints something else. '
                    'Use /bin/ls (or `command ls`), or the Glob tool' % why))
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
        text = X.home_text(command, pl.home)
        pl.home_var = None if X.HOME_SET.search(command) else pl.home
        _seen = []
        try:
            view = R.bash(text, cwd)
            seen = _seen
        except RecursionError:
            view, seen = {'partial_why': ['nested too deep to read']}, []
        except S.TooDeep as x:
            view, seen = {'partial_why': [str(x)[:200]]}, []
        finally:
            _seen = None
        pw = view.get('partial_why') or []
        if not seen and pw:      # too many commands, too deep: nothing read one by one
            for r in RULES[:2]:
                found[r].append(('unsure', 'not read: ' + '; '.join(pw)))
        elif not seen and any(view.get(k) for k in ('read', 'wrote', 'ran', 'asked')):
            for r in RULES[:2]:
                found[r].append(('unsure', 'folder tracking not active'))
        later = [x for x in pw if x.startswith(NOT_READ)]
        for r, cue in ((RULES[0], CUE_DESTROY), (RULES[1], CUE_WRITE)) if later else ():
            if cue.search(text):
                found[r].append(('unsure', '%s, and the command has `%s`' % (later[0], cue.search(text).group(0))))
        cache = []

        def nest():
            if not cache:
                cache.append(X.Nest(text) if '(' in text or '{' in text or '`' in text else None)
            return cache[0]
        for c, here in seen:
            p = S.program(c)
            ph = X.env_dir(c, here)[0] if p and 'env' in p['via'] else here
            if p:
                destroy(c, ph, p, pl, found[RULES[0]], here)
                bare_ls(c, p, found[RULES[2]], nest)
            heredoc(c, here, p, pl, found[RULES[1]], ph)
    rules, why, deny = {}, [], []
    for r in [x for x in RULES if x not in pl.off]:
        v = max([x for x, _ in found[r]] or ['allow'], key=ORDER.get)
        if v != 'allow':
            rules[r] = v
        for x, t in found[r]:
            why.append('%s: %s: %s' % (r, x, t))
            if x == 'deny' and t not in deny:
                deny.append('[aos guard: %s] %s.' % (r, t))
    verdict = max(list(rules.values()) or ['allow'], key=ORDER.get)
    return {'verdict': verdict, 'rules': rules, 'why': why, 'reason': ' '.join(deny)}
