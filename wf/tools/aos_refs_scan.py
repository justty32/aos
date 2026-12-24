# aos_refs_scan.py: the finding half of aos-refs: every place in a tree, outside it and in /proc that names a proc's path.
import json
import os
import re
import shlex
import stat
import subprocess
import sys

sys.dont_write_bytecode = True

CLASSES = ('llm', 'link', 'hand', 'restart', 'via', 'content', 'unknown')
BIG = 20 * 1024 * 1024
PLACES = 'crontab:~/aos/watch:~/aos/peer:~/repo/aos:~/repo/aos-comp-wsl:~/repo/aos-private:~/repo/llm_proxy'
HOME = os.path.expanduser('~')
ID = r'A-Za-z0-9_.\-'      # the characters of a proc id
END = r'(?!\.*[A-Za-z0-9_\-])'      # the id ends here: "sol" is not "sol2" nor "sol.x"; a full stop after it is no part of it
LEFT = re.compile(r'(?:\$\{\w+\}|[A-Za-z0-9_.\-/~$+@%\\])*$')      # the path word to the left of a tail
ASSIGN = re.compile(r'^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$')
CONTENT = re.compile(r'(^|/)(mail|mail_copy|history|ledger|logs?|attention|webchat|steps)(/|\.|$)|ledger|\.(log|jsonl|out|err)$'
                     r'|^agent/status$|^eca/mcp\.json$|settings[^/]*\.json$|leave\.json$')
CONTENT_OUTSIDE = re.compile(r'\.(log|jsonl)$')
HAND_STORES = {'agent/timer/list.json': 'agent timer rm and add it again', 'llm/window.json': 'edit the file',
               'peer/conf.json': 'edit the file'}


def note(text):
    print(f'aos-refs: note: {text}', file=sys.stderr)


def top_of(kernel):
    """The top root above the kernel at kernel: up while the path is exactly <X>/kernel/procs/<id>;
    ValueError when what is found has no kernel/ folder."""
    top = os.path.abspath(kernel)
    while m := re.match(r'(.*)/kernel/procs/[^/]+$', top):
        top = m[1] or '/'
    if not os.path.isdir(os.path.join(top, 'kernel')):
        raise ValueError(f'the top root above {kernel} is {top}, which has no kernel/ folder, so there is no tree there')
    return top


def default_root():
    """$AOS_REFS_ROOT, else the top root above $AOS_KERNEL, else ~/aos/run/root or ~/aos/run; ValueError when there is no
    tree above $AOS_KERNEL, or when that last default is asked for and $AOS_HOME is another install than ~/aos/home."""
    root, kernel = os.environ.get('AOS_REFS_ROOT'), os.environ.get('AOS_KERNEL')
    if not root and kernel:
        root = top_of(kernel)
    if not root:
        if os.path.realpath(aos_home()) != os.path.realpath(os.path.join(HOME, 'aos', 'home')):
            raise ValueError(f'$AOS_HOME is {aos_home()}, another install than ~/aos/home, so the tree must be named: give --root')
        root = os.path.join(HOME, 'aos', 'run', 'root')
        if not os.path.isdir(os.path.join(root, 'kernel')):
            root = os.path.dirname(root)
    return os.path.abspath(root)


def outside_places(text=None):
    """text (--outside), else $AOS_REFS_OUTSIDE, else PLACES -> the places; "none" is none; ValueError for an empty one."""
    if text is None:
        text = os.environ.get('AOS_REFS_OUTSIDE', PLACES)
    listed = [] if text == 'none' else text.split(':')
    if '' in listed:
        raise ValueError(f'an empty place in the list of outside places {json.dumps(text)}; nothing changed')
    return [p if p == 'crontab' else os.path.abspath(os.path.expanduser(p)) for p in listed]


def under(path, top):
    return path == top or path.startswith(top.rstrip('/') + '/')


def real_folder(path):
    """path with its folder part realpath'd (the last name is kept: it may be a link, or gone)."""
    return os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path))


def aos_home():
    return os.path.normpath(os.environ.get('AOS_HOME') or os.path.join(HOME, 'aos', 'home'))


def unfold(s):
    return aos_home() + s[len('$AOS_HOME'):] if isinstance(s, str) and s.startswith('$AOS_HOME/') else s


def expand(word, names):
    """~, $HOME and the NAME=value lines of a crontab, as far as they are known."""
    if word == '~' or word.startswith('~/'):
        word = HOME + word[1:]
    known = dict({'HOME': HOME}, **names)
    for _ in range(3):
        word = re.sub(r'\$\{(\w+)\}|\$(\w+)', lambda m: known.get(m.group(1) or m.group(2), m.group(0)), word)
    return word


def clip(s, n=200):
    """One line, at most n characters."""
    s = ''.join(c if c.isprintable() else repr(c)[1:-1] for c in s)
    return s if len(s) <= n else s[:n - 3] + '...'


class Want:
    """The spellings of some paths, and how a text is matched against them."""

    def __init__(self, paths, root):
        self.root = root
        self.roots = {root, os.path.realpath(root)}
        self.spell, self.tails = [], []
        for p in paths:
            forms = [p, real_folder(p)]
            if under(p, aos_home()) and p != aos_home():
                forms.append('$AOS_HOME' + p[len(aos_home()):])
            for s in forms:
                if s not in self.spell:
                    self.spell.append(s)
                for r in self.roots:
                    t = s[len(r) + 1:]
                    if s.startswith(r + '/') and t.startswith('kernel/') and t not in self.tails:
                        self.tails.append(t)
        homed = ['~' + s[len(HOME):] for s in self.spell if s.startswith(HOME + '/')]
        homed += ['$HOME' + s[1:] for s in homed]
        self.rx = self._rx(self.spell)
        self.rx_out = self._rx(self.spell + homed)
        self.rx_tails = [re.compile(rf'(?:(?<![{ID}])|(?<=\\[ntr])){re.escape(t)}{END}') for t in self.tails]
        self.needles = [n.encode() for n in (self.tails or self.spell + homed)]

    @staticmethod
    def _rx(words):
        if not words:
            return None
        alt = '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))
        return re.compile(rf'(?:(?<![{ID}/])|(?<=\\[ntr]))(?:{alt}){END}')

    def whole(self, word):
        """word is one of the paths, or a path below one -> (spelling, rest); else None."""
        for s in self.spell:
            if word == s or word.startswith(s + '/'):
                return s, word[len(s):]
        return None

    def inside(self, text):
        return len(self.rx.findall(text)) if self.rx else 0

    def maybe(self, data):
        return any(n in data for n in self.needles)

    def outside(self, text, names=None):
        """-> [(line number, the path as spelled, a note)] for a text outside the tree."""
        out = []
        for n, line in enumerate(text.split('\n'), 1):
            if not self.tails:
                out += [(n, m.group(0), '') for m in (self.rx_out.finditer(line) if self.rx_out else ())]
                continue
            for rx in self.rx_tails:
                for m in rx.finditer(line):
                    word = re.split(r'\\[ntr]', LEFT.search(line[max(0, m.start() - 500):m.start()]).group(0))[-1]
                    why = self._prefix(word, names or {})
                    if why is not None:
                        out.append((n, word + m.group(0), why))
        return out

    def _prefix(self, word, names):
        """The word to the left of a tail -> None (another proc or tree) or a note ('' = this tree)."""
        if word and not word.endswith('/'):
            return None
        pre = expand(word.rstrip('/'), names)
        if pre and (os.path.normpath(pre) in self.roots):
            return ''
        if 'kernel/procs/' in pre + '/':
            return None      # a deeper, different proc
        if not pre or '$' in pre:
            return ''
        if not pre.startswith('/'):
            return '' if any(r.endswith('/' + pre) for r in self.roots) else None
        if os.path.exists(pre):
            return '' if os.path.realpath(pre) in self.roots else None
        return "another machine's spelling?"


def read_bytes(path):
    """The bytes of a regular file of at most BIG bytes; None for anything else (a big one is named on stderr)."""
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode):
            return None
        if st.st_size > BIG:
            note(f'skipped, over 20 MB: {path}')
            return None
        with open(path, 'rb') as fh:
            return fh.read()
    except OSError as e:
        note(f'skipped, cannot read {path}: {e.strerror}')
        return None


def parse(data):
    try:
        return json.loads(data)
    except ValueError:
        return None


def strings(v, key):
    """(dotted key, string) of every string in a JSON value."""
    if isinstance(v, str):
        yield key, v
    elif isinstance(v, (dict, list)):
        for k, x in v.items() if isinstance(v, dict) else enumerate(v):
            yield from strings(x, f'{key}.{k}' if key else str(k))


def walk(top):
    """-> (links, other paths) at or below top; links are not followed, .git is not entered."""
    links, files = [], []
    if os.path.islink(top):
        return [top], []
    if not os.path.isdir(top):
        return [], [top]
    for d, dirs, names in os.walk(top):
        dirs.sort()
        for n in sorted(dirs + names):
            p = os.path.join(d, n)
            if os.path.islink(p):
                links.append(p)
            elif n in names:
                files.append(p)
        dirs[:] = [n for n in dirs if n != '.git']
    return links, files


class Scan:
    def __init__(self, root, old, places, history):
        self.root, self.old, self.places, self.history = root, old, places, history
        self.direct = Want([old], root)
        self.hits, self.counts, self.sources, self.leading = [], {}, [], []
        self.names, self.watched, self.cron = {}, {}, None
        m = re.match(r'^(.*)/kernel/procs/([^/]+)$', old)
        self.kernel, self.id = (os.path.realpath(m.group(1)), m.group(2)) if m else (None, None)

    def add(self, cls, do, holder, file, key, detail, how='', **extra):
        self.hits.append(dict(cls=cls, do=do, holder=holder, file=file, key=key, detail=clip(detail, 300), how=how, **extra))

    def count(self, holder, where, n):
        if n:
            c = self.counts.setdefault((holder, where), [0, 0])
            c[0] += n
            c[1] += 1

    def run(self):
        self.read_crontab()
        links, files = walk(self.root)
        for f in files:
            if f.endswith('/kernel/registry.json'):
                self.find_sources(f)
        walked, git, seen = [], [], []
        for p in self.places + self.sources:
            if p == 'crontab':
                continue
            if not os.path.lexists(p):
                note(f'not there, skipped: {p}')
                continue
            r = os.path.realpath(p)
            if under(r, os.path.realpath(self.root)) or any(under(r, s) for s in seen):
                continue
            seen.append(r)
            if os.path.exists(os.path.join(p, '.git')):
                git.append(p)
            else:
                walked.append(walk(p))
        for path in links:
            self.tree_link(path)
        for more, _ in walked:
            for path in more:
                self.outer_link(path)
        self.via = Want(self.leading, self.root)
        for f in files:
            self.tree_file(f)
        for _, more in walked:
            for f in more:
                self.outer_file(f, None)
        for place in git:
            self.git_place(place)
        self.crontab_hits()
        self.processes()
        for (holder, where), (n, files_) in sorted(self.counts.items()):
            self.add('content', 'none', holder, where, '', f'{n} mention(s) in {files_} file(s); history, mail, logs: tell whom it concerns')
        self.hits.sort(key=lambda h: (CLASSES.index(h['cls']), h['holder'], h['file']))
        return self.hits

    # ----- links -----
    def target_of(self, path):
        """-> (the link's text, the path it names, does that lead to the old path)."""
        raw = os.readlink(path)
        to = os.path.normpath(os.path.join(os.path.dirname(path), raw))
        for t in (to, real_folder(to)):
            if self.direct.whole(t):
                return raw, t, True
        return raw, to, False

    def tree_link(self, path):
        raw, to, leads = self.target_of(path)
        if not leads or (self.direct.whole(path) and not os.path.isabs(raw)):      # moves with it
            return
        folder = os.path.dirname(path)
        holder, file = self.holder(path)
        if folder.endswith('/kernel/procs'):
            self.add('link', 'no', holder, file, '', f'a "kernel add" link to {raw}: kernel rm and add', 'kernel rm it, then kernel add', link=path)
        else:
            self.leading.append(path)
            self.add('unknown', 'no', holder, file, '', f'link to {raw}: look at it',
                     "if the kernel's links.json names it, edit that and run aos-link; else make the link again by hand", link=path)

    def outer_link(self, path):
        raw, to, leads = self.target_of(path)
        if leads:
            self.leading.append(path)
            self.add('link', 'yes', '-', path, '', f'link to {raw}', link=path, raw=raw, to=to)

    # ----- the tree -----
    def holder(self, path):
        """-> (the proc root path is in, path below it)."""
        parts = os.path.relpath(path, self.root).split('/')
        i = 0
        while len(parts) > i + 3 and parts[i:i + 2] == ['kernel', 'procs']:
            i += 3
        return os.path.join(self.root, *parts[:i]) if i else self.root, '/'.join(parts[i:])

    def find_sources(self, path):
        d = parse(read_bytes(path) or b'')
        for e in d.values() if isinstance(d, dict) else ():
            t = unfold(e.get('target')) if isinstance(e, dict) else None
            if isinstance(t, str) and t.startswith('/') and os.path.isdir(t):
                r = os.path.realpath(t)
                if not under(r, os.path.realpath(aos_home())) and not under(r, os.path.realpath(self.root)) and t not in self.sources:
                    self.sources.append(t)

    def tree_file(self, path):
        data = read_bytes(path)
        if data is None:
            return
        holder, rel = self.holder(path)
        known = rel in HAND_STORES or rel in ('agent/save.json', 'kernel/registry.json', 'eca/slot', 'ns/list.json')
        if not known and not self.direct.maybe(data) and not self.via.maybe(data):
            return
        d = parse(data) if known else None
        if isinstance(d, dict) and rel == 'agent/save.json':
            self.save_json(holder, rel, d)
        elif isinstance(d, dict) and rel == 'kernel/registry.json':
            self.registry(holder, rel, d)
        elif isinstance(d, dict) and rel == 'eca/slot':
            self.slot(holder, rel, d)
        elif d is not None and rel in HAND_STORES:
            for key, s in strings(d, ''):
                self.stored(holder, rel, key, s, HAND_STORES[rel])
        else:
            text = data.decode('utf-8', 'replace')
            n = self.direct.inside(text)
            if rel == 'ns/list.json' and n:
                self.add('restart', 'no', holder, rel, '', 'its sandbox list holds the old path until it is restarted', 'restart this proc')
            elif CONTENT.search(rel):
                self.count(holder, '-', n)
            else:
                rx = self.direct.rx if n else self.via.rx
                m = rx.search(text) if rx else None
                if not m:
                    return
                line = text.count('\n', 0, m.start()) + 1
                if n:
                    self.add('unknown', 'no', holder, rel, f'line {line}', f'{n} mention(s): look at the file and change it by hand', 'change it by hand')
                else:
                    self.add('via', 'none', holder, rel, f'line {line}', 'names a link that leads there')

    def stored(self, holder, rel, key, s, how):
        s = unfold(s)
        m = self.direct.rx.search(s)
        if m:
            self.add('hand', 'no', holder, rel, key, f'names {m.group(0)}: {how}', how)
        elif self.via.inside(s):
            self.add('via', 'none', holder, rel, key, 'names a link that leads there')

    def save_json(self, holder, rel, d):
        for name, v in d.items():
            if name == 'llm' and isinstance(v, list):
                for i, w in enumerate(v):
                    if not isinstance(w, str):
                        continue
                    w = unfold(w) if i == 0 else w
                    if self.direct.whole(w):
                        self.add('llm', 'yes', holder, rel, f'llm word {i + 1}', w, word=w)
                    else:
                        self.stored(holder, rel, f'llm word {i + 1}', w, 'a path inside a longer word: agent llm set the whole line by hand')
            elif name in ('hooks', 'tools', 'cwd_set'):
                how = {'hooks': 'agent hook rm and add it again', 'tools': 'agent tools rm and add it again', 'cwd_set': 'agent cwd set it again'}[name]
                for key, s in strings(v, name):
                    self.stored(holder, rel, key, s, how)
            else:
                self.count(holder, '-', sum(self.direct.inside(s) for _, s in strings(v, name)))

    def registry(self, holder, rel, d):
        for pid, e in d.items():
            if not isinstance(e, dict):
                continue
            for k in ('target', 'args', 'cwd', 'nsopt'):
                for key, s in strings(e.get(k), f'{pid}.{k}'):
                    self.stored(holder, rel, key, s, f'exec the proc again with a new {k}')
            env = e.get('env')
            for name, v in env.items() if isinstance(env, dict) else ():
                if isinstance(v, str):      # the value is never kept or printed
                    how = f'exec the proc again with --env {name}=...'
                    if self.direct.inside(v):
                        self.add('hand', 'no', holder, rel, f'{pid}.env.{name}', f'env {name}: {how}', how)
                    elif self.via.inside(v):
                        self.add('via', 'none', holder, rel, f'{pid}.env.{name}', f'env {name} names a link that leads there')

    def slot(self, holder, rel, d):
        k = d.get('kernel')
        if not isinstance(k, str) or not self.direct.inside(k):
            if isinstance(k, str) and self.via.inside(k):
                self.add('via', 'none', holder, rel, 'kernel', 'names a link that leads there')
            return
        try:
            with open(f'/proc/{int(d.get("pid"))}/stat') as fh:
                alive = d.get('start') in (None, fh.read().rsplit(')', 1)[1].split()[19])
        except (OSError, ValueError, TypeError, IndexError):
            alive = False
        if alive:
            self.add('restart', 'no', holder, rel, 'kernel', f'slot of the running pid {d.get("pid")}: it ends with that run', 'let the run end, or restart it')
        else:
            self.add('restart', 'none', holder, rel, 'kernel', 'stale, harmless')

    # ----- outside the tree -----
    def outer_file(self, path, repo):
        data = read_bytes(path)
        if data is None or path.endswith('.state.json') and b'"' in data and self.is_policy(path[:-len('.state.json')]):
            return
        d = parse(data) if path.endswith('.json') else None
        if isinstance(d, dict) and d.get('format') == 'watch.policy/1':
            self.policy(path, d)
        if not self.direct.maybe(data) and not self.via.maybe(data):
            return
        text = data.decode('utf-8', 'replace')
        found = self.direct.outside(text, self.names)
        history = repo and os.path.relpath(path, repo).startswith(tuple(self.history))
        if history or CONTENT_OUTSIDE.search(path):
            self.count('-', repo or os.path.dirname(path), len(found))
            return
        for line, spelled, why in found:
            self.add('hand', 'no', '-', path, f'line {line}', f'names {spelled}{": " + why if why else ""}; edit the file', 'edit the file',
                     spelled=spelled)
        if not found:
            for line, spelled, _ in self.via.outside(text, self.names):
                self.add('via', 'none', '-', path, f'line {line}', f'names {spelled}, a link that leads there')

    def git_place(self, place):
        needles = self.direct.needles + self.via.needles
        cmd = ['git', '-C', place, 'grep', '-z', '-l', '-I', '-F']
        for n in needles:
            cmd += ['-e', n.decode()]
        r = subprocess.run(cmd, capture_output=True, text=True, errors='surrogateescape')
        if r.returncode > 1:
            note(f'git grep failed in {place}: {r.stderr.strip()[:200]}')
        for name in filter(None, r.stdout.split('\0')):
            self.outer_file(os.path.join(place, name), place)

    # ----- crontab and the watch policies -----
    def read_crontab(self):
        if 'crontab' not in self.places:
            return
        try:
            r = subprocess.run(['crontab', '-l'], capture_output=True, text=True, errors='replace')
        except OSError as e:
            note(f'crontab: {e.strerror}')
            return
        if r.returncode:
            note(f'crontab -l: {r.stderr.strip()[:200]}')
            return
        self.cron = r.stdout
        for line in self.cron.split('\n'):
            m = ASSIGN.match(line)
            if m:
                self.names[m.group(1)] = expand(m.group(2).strip('"\''), self.names)
                continue
            if line.lstrip().startswith('#'):
                continue
            try:
                words = shlex.split(expand(line, self.names))
            except ValueError:
                continue
            for i, w in enumerate(words[:-2]):
                if os.path.basename(w) == 'aos-watch':
                    self.watched[os.path.realpath(words[i + 2])] = os.path.realpath(words[i + 1])

    def crontab_hits(self):
        if self.cron is None:
            return
        live = '\n'.join('' if ln.lstrip().startswith('#') else ln for ln in self.cron.split('\n'))
        for line, spelled, why in self.direct.outside(live, self.names):
            self.add('hand', 'no', '-', 'crontab', f'line {line}', f'names {spelled}{": " + why if why else ""}; crontab -e', 'crontab -e',
                     spelled=spelled)
        if not self.direct.outside(live, self.names):
            for line, spelled, _ in self.via.outside(live, self.names):
                self.add('via', 'none', '-', 'crontab', f'line {line}', f'names {spelled}, a link that leads there')

    def is_policy(self, path):
        d = parse(read_bytes(path) or b'') if os.path.isfile(path) else None
        return isinstance(d, dict) and d.get('format') == 'watch.policy/1'

    def policy(self, path, d):
        if not self.id or not isinstance(d.get('procs'), dict) or self.id not in d['procs']:
            return
        kernel = self.watched.get(os.path.realpath(path))
        if kernel is not None and kernel != self.kernel:
            return
        why = 'its kernel is not known' if kernel is None else 'it watches this proc by id'
        self.add('hand', 'no', '-', path, f'procs.{self.id}', f'{why}: edit the policy and its crontab line', 'edit the policy and its crontab line')

    # ----- running processes -----
    def processes(self):
        skip, pid = set(), os.getpid()
        while pid > 1 and pid not in skip:
            skip.add(pid)
            try:
                with open(f'/proc/{pid}/stat') as fh:
                    pid = int(fh.read().rsplit(')', 1)[1].split()[1])
            except (OSError, ValueError, IndexError):
                break
        for name in sorted(filter(str.isdigit, os.listdir('/proc')), key=int):
            if int(name) in skip:
                continue
            try:
                if os.stat(f'/proc/{name}').st_uid != os.getuid():
                    continue
                with open(f'/proc/{name}/cmdline', 'rb') as fh:
                    argv = fh.read().decode('utf-8', 'replace').split('\0')
                with open(f'/proc/{name}/environ', 'rb') as fh:
                    env = dict(kv.split('=', 1) for kv in fh.read().decode('utf-8', 'replace').split('\0') if '=' in kv)
            except OSError:
                continue
            args = any(self.direct.inside(a) for a in argv)
            names = sorted(k for k, v in env.items() if self.direct.inside(v))
            if not args and not names:
                continue
            what = ([f'cmdline ({os.path.basename(argv[0])})'] if args else []) + ([f'env {", ".join(names)}'] if names else [])
            if any(self.direct.whole(env.get(k, '')) for k in ('AOS_PROC_SELF', 'AOS_AGENT_SELF')):
                what.insert(0, 'part of OLD')
            self.add('restart', 'no', '-', f'/proc/{name}', '', f'{"; ".join(what)}; restart it', 'restart it')
