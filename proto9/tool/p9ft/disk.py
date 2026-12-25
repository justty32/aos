# disk.py: how p9ft reads the real aos tree; reads only, calls nothing.
# Links are followed by hand so nothing ever leads back into its own mount; also the procs under a kernel,
# a node's registration, whether it fits an interface and its aspect folders.
"""Why by hand: p9ft answers its mount on one thread. Had it asked the OS to follow a link that leads into that mount
(`kernel add $PWD` run inside it stores such a link), the OS would ask p9ft and p9ft would wait on itself forever. So
real() follows every link step by step and looks at each step's text before touching it: a step that is a p9ft mount
point or inside one ends the walk (None), nothing there is ever looked at. Every path read below goes through real().

Every p9ft mount, not only our own: two p9ft whose trees link into each other would wait on each other forever. The
mount table (mntinfo.Mounts, asked before each lstat) is enough, without a lock between processes. Two p9ft can only
wait on each other when each looks into the other. A p9ft looks into another only when that one was mounted after it
last read the table, and it reads the table while serving, so after it was mounted itself: for A->B and B->A (or a
longer ring) each would have to be mounted after the other. So one that slips in between the check and the lstat
answers us, late at worst. The text of a link is followed without touching the other mount, so a one-way link into
another p9ft mount is left out too.

Fits (user paragraph 354: registration first, then the folder, nothing called):
    registered: X/meta.json, the running thing's register ("The list in the instance" in aos-spec/base/ext: its place is fixed, no .aosm read),
        is a JSON object whose "ext" list holds the name. Read through real() like everything else.
    not registered (no X/meta.json, not readable, not a JSON object, not listed): by the folder --
        kernel: X/kernel/procs is a folder ("Instances are in X/kernel/procs" in aos-spec/proc/kernel: X/kernel/procs/<id> is each proc's runtime body)
        any other name N: X/N is a folder ("Each domain says where it accepts requests" in aos-spec/base/req: a domain's calls live in X/<domain>/).
    a plain folder for tidying ("folder" registered: aos-spec/other/folder), and what is right in one: registered only. Its
        subfolders are its children, whatever their names (a child named agent makes no agent of it), and a bare mailbox in
        it (just agent/mail/..., no program) is no agent; a thing that ever ran has its register.

Aspect folders (aspects(); draft thinking/2026-12/18/ext-facet-1218, 06; "What an aspect folder is" in
aos-spec/base/ext/aspect, as aos's aos_aspect.py): the names N in the "ext" list of X/meta.json when that object has the
key "ext-original" (only a running thing's own list has it; a source folder's does not), that are plain names (plain())
and for which X/N is a folder (links followed through real()); for each, which of X/N/.exec and X/N/.sock are there
(anything named so, a link too, as for X/.sock). Nothing else of X/N is looked at. Fits above reads the list without
"ext-original" asked (registration, not aspects)."""
import json, os, stat

import mntinfo

MAXLINKS = 40           # as the OS: more links than this on one path is a loop (ELOOP)
JSON_MAX = 1 << 20      # as ifacekind: a meta over 1 MiB is not read
FILE_MAX = 1 << 16      # @state is served from memory: at most this much of it (meta.json: whole or not at all)
ASPECT_LINKS = ('.exec', '.sock')


def plain(n):
    """Is n a name an aspect folder may have: a non-empty string with no "/" (nor NUL), not starting with "." or "@"
    (no ".", "..", no names of the node folder's own hidden entries), not "meta.json"? Others are skipped silently."""
    if not (isinstance(n, str) and n != '' and '/' not in n and '\0' not in n and not n.startswith(('.', '@'))
            and n != 'meta.json'):
        return False
    try:
        os.fsencode(n)          # a lone surrogate from the JSON ("\\ud800") is no file name
    except UnicodeEncodeError:
        return False
    return True


class Disk:
    def __init__(self, mnt=None, log=None):
        """mnt: our mount point; its real path is taken here, before mounting (after it, that would ask ourselves)."""
        self.mnt = os.path.realpath(mnt) if mnt else None
        self.mounts = mntinfo.Mounts()
        self.log, self.warned = log, set()

    def inside(self, p):
        """Is p our mount point or a p9ft mount point as the table is now, or below one?"""
        m = self.mnt
        if m is not None and (p == m or p.startswith(m + '/')):
            return True
        for m in self.mounts.now():
            if p == m or p.startswith(m + '/'):
                return True
        return False

    def real(self, path, base='/'):
        """path (absolute, or relative to base: a real path already) with every link followed; None when the walk
        reaches a p9ft mount or goes round. A step that is not there ends the walk: the rest is kept as written (it cannot
        be there either, so looking at it later just fails)."""
        todo = [c for c in path.split('/') if c][::-1]
        cur, links = ('/' if path.startswith('/') else base), 0
        while todo:
            c = todo.pop()
            if c == '.':
                continue
            if c == '..':
                cur = os.path.dirname(cur)
                continue
            nxt = os.path.join(cur, c)
            if self.inside(nxt):
                return None
            try:
                st = os.lstat(nxt)
            except OSError:
                return os.path.join(nxt, *todo[::-1])
            if not stat.S_ISLNK(st.st_mode):
                cur = nxt
                continue
            links += 1
            try:
                t = os.readlink(nxt)
            except OSError:
                return None
            if links > MAXLINKS:
                return None
            if t.startswith('/'):
                cur = '/'
            todo.extend([x for x in t.split('/') if x][::-1])
        return cur

    def isdir(self, rx, rel):
        r = self.real(rel, rx)
        return r is not None and os.path.isdir(r)

    def filedir(self, rx, name):
        """Is rx/name, links followed (through real()), a plain file or a folder?"""
        r = self.real(name, rx)
        return r is not None and (os.path.isfile(r) or os.path.isdir(r))

    def lexists(self, rx, name):
        """Is there anything (a link too) named name in the real folder rx?"""
        p = os.path.join(rx, name)
        return not self.inside(p) and os.path.lexists(p)

    def is_folder(self, rx):
        """Is the node at rx a plain folder for tidying (aos-spec/other/folder)? Only when registered as one."""
        return self.registered(rx, 'folder')

    def procs(self, rx, plain=False):
        """[(id, real path)] of the procs under the kernel at rx (sorted by id): the folders in rx/kernel/procs, links
        followed; plain (rx is_folder()): the folders right in rx. Left out: names starting with "." or "@", anything
        that is not a folder (a plain file, a link to nothing), and a link leading into a p9ft mount (logged once)."""
        d = rx if plain else self.real('kernel/procs', rx)
        if d is None or self.inside(d):
            return []
        try:
            names = sorted(os.listdir(d))
        except OSError:
            return []
        out = []
        for n in names:
            if n.startswith(('.', '@')):
                continue
            r = self.real(n, d)
            if r is None:
                if (d, n) not in self.warned and self.log:
                    self.warned.add((d, n))
                    self.log(f'warning: left out {os.path.join(d, n)}: it leads into a p9ft mount or goes round')
                continue
            if os.path.isdir(r):
                out.append((n, r))
        return out

    def read(self, path, limit, base='/', whole=False):
        """The bytes of a plain file (at most limit + 1 of them), or None (not there, not a plain file, into a mount).
        whole: None too, and nothing read, when the file says it is over limit bytes."""
        r = self.real(path, base)
        if r is None:
            return None
        try:
            if not stat.S_ISREG(os.stat(r).st_mode):      # a FIFO is never opened
                return None
            with open(r, 'rb') as fh:
                if whole and os.fstat(fh.fileno()).st_size > limit:
                    return None
                return fh.read(limit + 1)
        except OSError:
            return None

    def read_json(self, path, base):
        raw = self.read(path, JSON_MAX, base, whole=True)
        if raw is None or len(raw) > JSON_MAX:
            return None
        try:
            d = json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, ValueError, RecursionError):      # RecursionError: nested too deep
            return None
        return d if isinstance(d, dict) else None

    def ext_list(self, rx, own=False):
        """The "ext" list of rx/meta.json ("The list in the instance" in aos-spec/base/ext), read now; [] when it is not there or not read.
        own: only a running thing's own list, with the key "ext-original" (aspects; a source folder's has none)."""
        d = self.read_json('meta.json', rx)
        lst = d.get('ext') if d and (not own or 'ext-original' in d) else None
        return lst if isinstance(lst, list) else []

    def registered(self, rx, name):
        """Is name in the "ext" list of rx/meta.json? False when it is not there or not read."""
        return name in self.ext_list(rx)

    def aspects(self, rx):
        """name -> the names of ASPECT_LINKS there, for each aspect folder of the node at rx (the module says which)."""
        out = {}
        for n in self.ext_list(rx, own=True):
            if not plain(n) or n in out:
                continue
            r = self.real(n, rx)
            if r is None or not os.path.isdir(r):
                continue
            out[n] = tuple(m for m in ASPECT_LINKS if self.lexists(r, m))
        return out

    def fits(self, rx, spec_name, in_folder=False):
        """in_folder: the node at rx is right in a plain folder (is_folder())."""
        ext = self.ext_list(rx)
        if spec_name in ext:
            return True
        if in_folder or 'folder' in ext:
            return False
        return self.isdir(rx, 'kernel/procs' if spec_name == 'kernel' else spec_name)

    def keep(self, rx, rule, in_folder=False):
        """rule = (have, nohave): fits every one in have and none in nohave."""
        have, nohave = rule
        return all(self.fits(rx, i, in_folder) for i in have) and not any(self.fits(rx, i, in_folder) for i in nohave)
