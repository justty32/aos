# agentmedia.py: receives, stores and cleans the pictures given with a message (aos-spec/agent/image); a mixin of agent.Agent.
# --image paths are checked (refused at the door when image is not carried) and copied into X/agent/media/ (a one-shot:
# a folder of its own, taken away at the end), the history entry points to the copy by "media", "ext rm image" turns
# every picture into its mark, and a copy no message points to any more goes at the next save.
import hashlib, os, shutil, struct, tempfile

import aoslib as L
from agentbase import MEDIA_MAX_BYTES, MEDIA_MAX_COUNT, log

EXT = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/gif': 'gif', 'image/webp': 'webp'}
MEDIA_MAX_PIXELS = 25_000_000    # "Attaching images" in aos-spec/agent/image (the limits are ours): width x height at most 25 million (5000 x 5000);
                                 # a model takes a picture of 8000 x 8000 (64 million) in, then refuses the call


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


# Only what surely cannot go is turned away: no width and height in the headers, or too many pixels. An odd end (no IEND,
# no FF D9, no ";", bytes after it) is let through: a decoder takes most of those, and turning away a good picture is
# worse than letting one bad one reach the model, whose refusal llm/openai-image explains.
def _png(b):
    if len(b) < 24 or b[12:16] != b'IHDR':
        return 'no IHDR header at the start'
    return struct.unpack('>II', b[16:24])


SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _jpeg(b):
    i = 2
    while i + 1 < len(b):
        if b[i] != 0xFF:
            return f'no marker at byte {i} before its frame header'
        mk = b[i + 1]
        if mk == 0xFF:              # fill bytes before a marker are allowed
            i += 1
            continue
        if mk == 0x01 or 0xD0 <= mk <= 0xD7:      # markers with no length
            i += 2
            continue
        if mk in (0xD9, 0xDA):
            return 'no frame header (SOF) before the picture data'
        if mk in SOF:
            if i + 9 > len(b):
                break
            h, w = struct.unpack('>HH', b[i + 5:i + 9])
            return w, h
        if i + 4 > len(b):
            break
        i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    return 'cut short before its frame header (SOF)'


def _gif(b):
    return struct.unpack('<HH', b[6:10]) if len(b) >= 13 else 'cut short (shorter than its 13-byte header)'


def _webp(b):
    k = b[12:16]
    if k == b'VP8X' and len(b) >= 30:
        return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
    if k == b'VP8L' and len(b) >= 25 and b[20] == 0x2F:
        v = int.from_bytes(b[21:25], 'little')
        return 1 + (v & 0x3FFF), 1 + ((v >> 14) & 0x3FFF)
    if k == b'VP8 ' and len(b) >= 30 and b[23:26] == b'\x9d\x01\x2a':
        return struct.unpack('<H', b[26:28])[0] & 0x3FFF, struct.unpack('<H', b[28:30])[0] & 0x3FFF
    return 'no readable VP8, VP8L or VP8X header'


def size_of(b, mime):
    """The picture's (width, height) read from its headers, or why they cannot be read: no decoding."""
    try:
        return {'image/png': _png, 'image/jpeg': _jpeg, 'image/gif': _gif, 'image/webp': _webp}[mime](b)
    except (struct.error, IndexError):
        return 'cut short (a header is not whole)'


def media_mark(m):
    """What `history ls` puts before the words for one picture: [image png 97B red.png]."""
    name = str(m.get('name') or '').replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')
    bits = ['image', str(m.get('mime', '')).split('/')[-1]] + ([f'{m["bytes"]}B'] if 'bytes' in m else []) + ([name] if name else [])
    return '[' + ' '.join(bits) + ']'


def check_one(p):
    """One --image path -> (0, mime, bytes) or (exit code, English). Only absolute paths of files; no URLs; a picture
    with no readable width and height, or larger than MEDIA_MAX_PIXELS, is turned away here, before a model refuses it."""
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
    wh = size_of(b, mime)
    if isinstance(wh, str):
        return 2, f'--image: "{p}" is a broken {EXT[mime]} picture: {wh}'
    if wh[0] < 1 or wh[1] < 1 or wh[0] * wh[1] > MEDIA_MAX_PIXELS:
        return 2, (f'--image: picture too large: {wh[0]} x {wh[1]} pixels, limit {MEDIA_MAX_PIXELS} pixels in all '
                   f'("{p}"; make it smaller first)')
    return 0, mime, b


def to_marks(e):
    """One entry or message without its pictures: "media" goes, one mark a picture before its words (the kind history ls
    prints; "Removing image clears the images" in aos-spec/agent/image). Changed in place -> how many pictures it had."""
    if 'media' not in e:
        return 0
    ms = [m for m in e.pop('media') or [] if isinstance(m, dict)]
    if ms:
        e['text'] = ' '.join(media_mark(m) for m in ms) + (' ' + e['text'] if e.get('text') else '')
    return len(ms)


class MediaMixin:
    """the pictures given with a message ("Giving images" in aos-spec/agent/image): a mixin of agent.Agent."""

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
        -> (0, [media item, ...]) with each copy held (it is not cleaned until media_release), or (exit code, English).
        Without image ("Without image" in aos-spec/agent/image): exit 2 at the door, no file is read."""
        if not self.has_ext('image'):
            return 2, self.image_missing()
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

    def image_missing(self):
        """The --image of an agent without image: what it lacks and how to take it on (a one-shot goes by S's list)."""
        if self.oneshot:
            return ('--image: this agent does not carry the extension image (a one-shot "S agent ask" goes by the source\'s '
                    'list: add "image" to "ext" in S/agent/meta.json, or ask a running agent that has "X agent ext add '
                    'image"); nothing taken')
        X = self.root()
        return (f'--image: this agent does not carry the extension image ("{X} agent ext ls" has no image; '
                f'"{X} agent ext add image" takes it on); nothing taken')

    def media_strip(self):
        """"Removing image clears the images" in aos-spec/agent/image: every picture in the history and in the messages
        not taken in yet goes, the words stay with one mark a picture before them (the kind history ls prints); the
        entries are changed in place (a round in progress holds the same ones: its next model call has no pictures). The
        copies go at the next save (media_gc). Under self.cv. -> (pictures, entries, of those pictures drawn by the model:
        the ones on assistant entries)."""
        n = k = drawn = 0
        with self.cv:
            for e in list(self.history) + list(self.inbox):
                c = to_marks(e)
                if c:
                    n, k = n + c, k + 1
                    drawn += c if e.get('role') == 'assistant' else 0
        return n, k, drawn

    def media_left(self):
        """How many history entries and messages not taken in yet carry pictures."""
        with self.cv:
            return sum(1 for e in list(self.history) + list(self.inbox) if e.get('media'))

    def image_start_warn(self):
        """At start ("image when X stops and starts again" in aos-spec/agent/image): image was taken off the list by hand
        while stopped and the history still has pictures. They are kept and still sent; one warning (status and log)."""
        k = self.media_left()
        if k and not self.has_ext('image'):
            X = self.root()
            w = (f'the history has pictures ({k} entr{"ies" if k != 1 else "y"}) but this agent does not carry the '
                 'extension image (taken off its list while stopped): they are kept and still sent to the model; '
                 f'"{X} agent ext add image" to take pictures again, or "{X} agent ext rm image" to turn them into marks')
            log('warning: ' + w)
            self.image_warn = w
            self.warn(w)

    def image_unwarn(self):
        """ext add image or ext rm image settled it: the start's warning (image_start_warn) leaves status."""
        with self.cv:
            w, self.image_warn = getattr(self, 'image_warn', None), None
            if w in self.warnings:
                self.warnings.remove(w)
        if w:
            self.update_state()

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
