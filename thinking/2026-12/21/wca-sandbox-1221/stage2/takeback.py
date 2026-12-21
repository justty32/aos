# takeback.py <commit C> <work>/<job> <quarantine dir> <path-prefix>...
# Run: python3 -I takeback.py ...     (cwd must NOT be the work folder; never run it on a live, non-idle wca)
# Stage 2 take-back. Walks <work>/<job> without following links (openat style, O_NOFOLLOW), accepts only plain
# regular text files (nlink 1, < 1 MiB) under the given prefixes, copies their bytes (read from the opened fd) into
# the quarantine folder, prints an escaped unified diff against C, and lists everything refused. Git runs in
# ~/repo/aos only. Exit 0 only if nothing was refused; else 1 (accepted files are still in quarantine).
import difflib, os, stat, subprocess, sys, unicodedata

REPO = os.path.expanduser('~/repo/aos')
MAXSIZE = 1 << 20            # a file must be smaller than this
MAXENTRIES = 20000
MAXDEPTH = 40
MAXTOTAL = 32 << 20
BAD_PREFIXES = ('.ls', '.stat', '.read', '.remove', '.write', '.exec', '.sock', '.decl', '.git')
BAD_NAMES = ('meta.json',)
BIDI_ZW = set('\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200b\u200c\u200d\ufeff')
NOFOLLOW = os.O_NOFOLLOW | os.O_CLOEXEC

def esc(s):
    """Printable text only: everything else (ESC, bidi, zero-width, C1, invalid utf-8) as \\x.. \\u.. escapes."""
    if isinstance(s, bytes):
        s = s.decode('utf-8', 'surrogateescape')
    out = []
    for ch in s:
        o = ord(ch)
        if ch == '\t': out.append(ch)
        elif ch == '\r': out.append('\\r')
        elif ch == '\n': out.append('\\n')
        elif 0xdc80 <= o <= 0xdcff: out.append('\\x%02x' % (o - 0xdc00))      # undecodable byte
        elif o < 0x20 or o == 0x7f or unicodedata.category(ch)[0] in 'CZ' and ch != ' ' or ch in BIDI_ZW:
            out.append('\\x%02x' % o if o < 0x100 else '\\u%04x' % o if o <= 0xffff else '\\U%08x' % o)
        else: out.append(ch)
    return ''.join(out)

def bad_chars(s, allow_ws):
    """First suspicious character in s (name, or content when allow_ws) or None."""
    for i, ch in enumerate(s):
        o = ord(ch)
        if allow_ws and ch in '\t\n\r': continue
        if o < 0x20 or o == 0x7f or 0x80 <= o <= 0x9f: return i, ch
        if ch in BIDI_ZW or unicodedata.category(ch) in ('Cf', 'Cs', 'Zl', 'Zp', 'Co', 'Cn'): return i, ch
        if not allow_ws and ch == '/': return i, ch
    return None

def name_problem(name):
    try:
        name.encode('utf-8')
    except UnicodeEncodeError:
        return 'name is not valid UTF-8'
    b = bad_chars(name, False)
    if b: return 'name has control/bidi/zero-width character U+%04X at %d' % (ord(b[1]), b[0])
    low = name.lower()
    if low in BAD_NAMES: return 'name %s' % low
    for p in BAD_PREFIXES:
        if low.startswith(p): return 'name starts with %s' % p
    return None

def git(*args, check=True):
    env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': os.environ.get('HOME', '/'), 'LC_ALL': 'C.UTF-8',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_TERMINAL_PROMPT': '0'}
    r = subprocess.run(['git', '--literal-pathspecs', '-C', REPO] + list(args), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env, cwd='/')
    if check and r.returncode:
        sys.exit('takeback: git %s failed: %s' % (' '.join(args[:2]), r.stderr.decode('utf-8', 'replace').strip()))
    return r

def main(argv):
    if len(argv) < 5:
        sys.exit('usage: python3 -I takeback.py <commit C> <work>/<job> <quarantine dir> <path-prefix>...')
    c, job, quar, prefixes = argv[1], argv[2].rstrip('/'), argv[3].rstrip('/'), argv[4:]
    if c.startswith('-') or not c: sys.exit('takeback: bad commit')
    C = git('rev-parse', '--verify', '--quiet', c + '^{commit}').stdout.decode().strip()
    pre = []
    for p in prefixes:
        q = p.strip('/')
        parts = q.split('/')
        if not q or '' in parts or '.' in parts or '..' in parts or any(ch in q for ch in '*?[\\:\n') or p.startswith('/'):
            sys.exit('takeback: bad prefix %r' % p)
        pre.append(q)
    jreal, qreal = os.path.realpath(job), os.path.realpath(quar)
    cwd = os.path.realpath(os.getcwd())
    for a, b, why in ((cwd, jreal, 'cwd is inside the job folder'), (qreal, jreal, 'quarantine is inside the job folder'),
                      (jreal, qreal, 'job folder is inside the quarantine')):
        if a == b or a.startswith(b + os.sep): sys.exit('takeback: ' + why)
    # base: every regular file of C under the prefixes
    base = {}
    out = git('ls-tree', '-r', '-z', C, '--', *pre).stdout
    for rec in out.split(b'\0'):
        if not rec: continue
        meta, _, path = rec.partition(b'\t')
        mode, typ, sha = meta.decode().split()
        path = path.decode('utf-8', 'surrogateescape')
        if any(path == p or path.startswith(p + '/') for p in pre): base[path] = (mode, sha)
    def under(r): return any(r == p or r.startswith(p + '/') for p in pre)
    def above(r): return any(p.startswith(r + '/') for p in pre)

    try: jfd = os.open(job, os.O_RDONLY | os.O_DIRECTORY | NOFOLLOW)   # a link (or non-folder) as the job folder is refused here
    except OSError as e: sys.exit('takeback: cannot open job folder without following links: %s' % e.strerror)
    # quarantine folder (must be new or empty, not a link)
    try:
        st = os.lstat(quar)
        if not stat.S_ISDIR(st.st_mode) or os.listdir(quar): sys.exit('takeback: quarantine exists and is not an empty folder')
    except FileNotFoundError:
        os.mkdir(quar, 0o755)
    qfd = os.open(quar, os.O_RDONLY | os.O_DIRECTORY | NOFOLLOW)

    refused, accepted, seen, deleted = [], [], set(), []
    state = {'entries': 0, 'bytes': 0, 'abort': False}

    def refuse(rel, why): refused.append((rel, why))

    def qwrite(rel, data, mode):
        parts = rel.split('/')
        cur = os.dup(qfd)
        try:
            for d in parts[:-1]:
                try: os.mkdir(d, 0o755, dir_fd=cur)
                except FileExistsError: pass
                nxt = os.open(d, os.O_RDONLY | os.O_DIRECTORY | NOFOLLOW, dir_fd=cur)
                os.close(cur); cur = nxt
            fd = os.open(parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | NOFOLLOW, 0o600, dir_fd=cur)
            try:
                os.write(fd, data) if len(data) < 1 << 16 else [os.write(fd, data[i:i + (1 << 16)]) for i in range(0, len(data), 1 << 16)]
                os.fchmod(fd, mode)
            finally: os.close(fd)
        finally: os.close(cur)

    def handle_file(dfd, name, rel, lst):
        if not under(rel): return refuse(rel, 'regular file outside the handed-in prefixes')
        if lst.st_nlink != 1: return refuse(rel, 'hard-linked file (nlink=%d)' % lst.st_nlink)
        if lst.st_size >= MAXSIZE: return refuse(rel, 'size %d >= 1 MiB' % lst.st_size)
        if rel in base and base[rel][0] not in ('100644', '100755'): return refuse(rel, 'C has a non-regular entry here')
        try:
            fd = os.open(name, os.O_RDONLY | NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY, dir_fd=dfd)
        except OSError as e: return refuse(rel, 'cannot open: %s' % e.strerror)
        try:
            fst = os.fstat(fd)
            if not stat.S_ISREG(fst.st_mode) or (fst.st_dev, fst.st_ino) != (lst.st_dev, lst.st_ino) or fst.st_nlink != 1 or fst.st_size >= MAXSIZE:
                return refuse(rel, 'changed while reading (not the file first seen)')
            chunks, n = [], 0
            while True:
                b = os.read(fd, 1 << 16)
                if not b: break
                chunks.append(b); n += len(b)
                if n >= MAXSIZE: return refuse(rel, 'grew past 1 MiB while reading')
            data = b''.join(chunks)
        finally: os.close(fd)
        try: text = data.decode('utf-8')
        except UnicodeDecodeError as e: return refuse(rel, 'content is not valid UTF-8 (byte %d)' % e.start)
        b = bad_chars(text, True)
        if b:
            ln = text.count('\n', 0, b[0]) + 1
            return refuse(rel, 'content has U+%04X (%s) at line %d' % (ord(b[1]), 'ESC' if b[1] == '\x1b' else 'control/bidi/zero-width', ln))
        seen.add(rel)
        state['bytes'] += n
        if state['bytes'] > MAXTOTAL: state['abort'] = True; return refuse(rel, 'total size over %d MiB, aborting' % (MAXTOTAL >> 20))
        if rel in base:
            mode = 0o755 if base[rel][0] == '100755' else 0o644
            old = git('cat-file', 'blob', base[rel][1]).stdout   # same blob `git show C:path` gives
            status = 'unchanged' if old == data else 'changed'
        else: mode, old, status = 0o644, b'', 'new'
        if status != 'unchanged': qwrite(rel, data, mode)
        accepted.append((rel, status, mode, old, data))

    def walk(dfd, rel, depth):
        if depth > MAXDEPTH: return refuse(rel or '.', 'nested deeper than %d' % MAXDEPTH)
        for name in sorted(os.listdir(dfd)):
            if state['abort']: return
            state['entries'] += 1
            r = rel + '/' + name if rel else name
            if state['entries'] > MAXENTRIES:
                state['abort'] = True; return refuse(r, 'more than %d entries, walk aborted' % MAXENTRIES)
            why = name_problem(name)
            if why: refuse(r, why); continue
            try: lst = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except OSError as e: refuse(r, 'cannot stat: %s' % e.strerror); continue
            m = lst.st_mode
            if stat.S_ISLNK(m):
                try: tgt = esc(os.readlink(name, dir_fd=dfd))
                except OSError: tgt = '?'
                refuse(r, 'symlink -> %s' % tgt)
            elif stat.S_ISDIR(m):
                if not (under(r) or above(r)): refuse(r, 'folder outside the handed-in prefixes (not entered)'); continue
                try: nfd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | NOFOLLOW, dir_fd=dfd)
                except OSError as e: refuse(r, 'cannot open folder: %s' % e.strerror); continue
                try:
                    fst = os.fstat(nfd)
                    if (fst.st_dev, fst.st_ino) != (lst.st_dev, lst.st_ino): refuse(r, 'folder changed while walking')
                    else: walk(nfd, r, depth + 1)
                finally: os.close(nfd)
            elif stat.S_ISREG(m): handle_file(dfd, name, r, lst)
            else:
                kind = 'FIFO' if stat.S_ISFIFO(m) else 'socket' if stat.S_ISSOCK(m) else 'character device' if stat.S_ISCHR(m) else 'block device' if stat.S_ISBLK(m) else 'special file'
                refuse(r, kind + ' (not opened)')
    walk(jfd, '', 0)
    os.close(jfd); os.close(qfd)

    for p in sorted(base):
        if p not in seen and not any(p == r for r, _ in refused) and not any(p.startswith(r + '/') for r, _ in refused):
            deleted.append(p)
    # files changed in HEAD (or the repo's working tree) since C, for every path we looked at
    paths = sorted({a[0] for a in accepted} | {r for r, _ in refused if r in base})
    stale = []
    if paths:
        stale = [x.decode('utf-8', 'surrogateescape') for x in git('diff', '--name-only', '-z', C, 'HEAD', '--', *paths).stdout.split(b'\0') if x]
        dirty = [x[3:].decode('utf-8', 'surrogateescape') for x in git('status', '--porcelain', '--', *paths).stdout.split(b'\n') if x]
    else: dirty = []
    stale_acc = [s for s in stale if s in {a[0] for a in accepted}]
    for s in stale_acc: refused.append((s, 'changed in HEAD since %s: redo on the new base' % C[:12]))

    print('== takeback: base C=%s job=%s quarantine=%s' % (C[:12], esc(job), esc(quar)))
    print('== prefixes: ' + ' '.join(esc(p) for p in pre))
    print('== ACCEPTED (%d; copied to quarantine unless unchanged):' % len(accepted))
    for rel, status, mode, old, data in accepted: print('   %-9s %04o %s' % (status, mode, esc(rel)))
    print('== REFUSED (%d):' % len(refused))
    for rel, why in refused: print('   %s  <- %s' % (esc(rel), esc(why)))
    if deleted:
        print('== ABSENT from job: files of C under the prefixes not in the job (never handed in, or deleted by the wca; not copied, judge by hand): %d' % len(deleted))
        for p in deleted[:30]: print('   ' + esc(p))
        if len(deleted) > 30: print('   ... %d more' % (len(deleted) - 30))
    if dirty: print('== WARN repo working tree has uncommitted changes at: ' + ', '.join(esc(d) for d in dirty))
    print('== CHANGED IN HEAD since C (accepted paths; redo on the new base): %s' % (', '.join(esc(s) for s in stale_acc) or 'none'))
    for rel, status, mode, old, data in accepted:
        if status == 'unchanged': continue
        def lines(b):
            t = b.decode('utf-8', 'backslashreplace')
            ls = t.split('\n')
            if ls and ls[-1] == '': ls.pop()
            elif ls: ls[-1] += ' [no newline at EOF]'
            return ls
        print('\n== DIFF %s %s (escaped; backslash sequences are not literal)' % (status, esc(rel)))
        for ln in difflib.unified_diff(lines(old), lines(data), 'C:' + rel, 'job:' + rel, lineterm='', n=3):
            print(esc(ln))
    return 1 if refused else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
