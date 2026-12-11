# agentmedia.py: receives, stores and cleans the pictures given with a message (agent rules 62-64): --image paths are checked and copied into X/agent/media/ (a one-shot: a folder of its own, taken away at the end), the history entry points to the copy by "media", and a copy no message points to any more goes at the next save; a mixin of agent.Agent.
import hashlib, os, shutil, tempfile

import aoslib as L
from agentbase import MEDIA_MAX_BYTES, MEDIA_MAX_COUNT

EXT = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/gif': 'gif', 'image/webp': 'webp'}


def sniff(b):
    """The picture's mime by the first bytes of the file (not its name): png, jpeg, gif, webp; None for anything else."""
    if b.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if b.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if b[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        return 'image/webp'
    return None


def media_mark(m):
    """What `history ls` puts before the words for one picture: [image png 97B red.png]."""
    name = str(m.get('name') or '').replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')
    bits = ['image', str(m.get('mime', '')).split('/')[-1]] + ([f'{m["bytes"]}B'] if 'bytes' in m else []) + ([name] if name else [])
    return '[' + ' '.join(bits) + ']'


def check_one(p):
    """One --image path -> (0, mime, bytes) or (exit code, English). Only absolute paths of files; no URLs."""
    bad = L.path_check('--image', p, 'this version takes no URLs, only the absolute path of a file')
    if bad:
        return 2, bad[1]
    try:
        if not os.path.isfile(p):
            return 2, f'--image: "{p}" is not a file'
        size = os.path.getsize(p)
        if size > MEDIA_MAX_BYTES:
            return 2, f'--image: image too large: {size} bytes, limit {MEDIA_MAX_BYTES} ("{p}")'
        with open(p, 'rb') as fh:
            b = fh.read(MEDIA_MAX_BYTES + 1)
    except OSError as e:
        return 2, f'--image: cannot read "{p}": {e.strerror or e}'
    if len(b) > MEDIA_MAX_BYTES:
        return 2, f'--image: image too large: more than {MEDIA_MAX_BYTES} bytes ("{p}")'
    mime = sniff(b)
    if not mime:
        return 2, f'--image: "{p}" is not a png, jpeg, gif or webp picture (the first bytes of the file say so, not its name)'
    return 0, mime, b


class MediaMixin:
    """the pictures given with a message (agent rules 62-64): a mixin of agent.Agent."""

    def media_dir(self):
        if self.proc:
            d = os.path.join(self.proc, 'agent', 'media')
        else:
            if not self.media_tmp:
                self.media_tmp = tempfile.mkdtemp(prefix='aos-media-')
            d = self.media_tmp
        os.makedirs(d, exist_ok=True)
        return d

    def media_take(self, paths):
        """Check every path first (one that is not right: the whole message is not taken, nothing is written), then copy.
        -> (0, [media item, ...]) with each copy held (it is not cleaned until media_release), or (exit code, English)."""
        if len(paths) > MEDIA_MAX_COUNT:
            return 2, f'--image: too many pictures: {len(paths)}, limit {MEDIA_MAX_COUNT}'
        got = []
        for p in paths:
            r = check_one(p)
            if r[0]:
                return r
            got.append((p, r[1], r[2]))
        items = []
        with self.cv:      # the copies and the hold on them go in under the lock the clean-up runs under
            d = self.media_dir()
            try:
                for p, mime, b in got:
                    name = hashlib.sha256(b).hexdigest()[:16] + '.' + EXT[mime]
                    f = os.path.join(d, name)
                    if not os.path.exists(f):
                        tmp = os.path.join(d, '.' + name + '.tmp')      # a name and half a picture never stay together
                        with open(tmp, 'wb') as fh:
                            fh.write(b)
                        os.chmod(tmp, 0o444)
                        os.replace(tmp, f)
                    self.media_pending[name] = self.media_pending.get(name, 0) + 1
                    items.append({'type': 'image', 'mime': mime, 'path': f, 'name': os.path.basename(p), 'bytes': len(b)})
            except OSError as e:
                self.media_release(items)
                return 1, f'--image: cannot keep a copy of the picture: {e.strerror or e}'
        return 0, items

    def media_release(self, items):
        """Let go of the hold media_take put on these (the message is in the inbox or the history now, or was turned away)."""
        with self.cv:
            for m in items or []:
                n = os.path.basename(m['path'])
                if self.media_pending.get(n, 0) <= 1:
                    self.media_pending.pop(n, None)
                else:
                    self.media_pending[n] -= 1

    def media_gc(self):
        """Take away the copies in X/agent/media/ that no history entry, no message in the inbox and no message being taken
        in points to (nor a half-written one left by a stop). Under self.cv."""
        if not self.proc:
            return
        d = os.path.join(self.proc, 'agent', 'media')
        with self.cv:
            refs = {n for n, k in self.media_pending.items() if k > 0}
            for e in list(self.history) + list(self.inbox):
                refs.update(os.path.basename(m.get('path', '')) for m in e.get('media') or [] if isinstance(m, dict))
            try:
                names = os.listdir(d)
            except OSError:
                return
            for n in names:
                if n not in refs:
                    try:
                        os.unlink(os.path.join(d, n))
                    except OSError:
                        pass

    def media_cleanup(self):
        """A one-shot: its folder of pictures goes when the ask is over."""
        if self.media_tmp:
            shutil.rmtree(self.media_tmp, ignore_errors=True)
            self.media_tmp = None
