# agentmedia.py: receives, stores and cleans the pictures given with a message (aos-spec/agent/image); a mixin of agent.Agent.
# --image paths are checked (by aos_pic; refused at the door when image is not carried) and copied into X/agent/media/ (a one-shot:
# a folder of its own, taken away at the end), the history entry points to the copy by "media", "ext rm image" turns
# every picture into its mark, and a copy no message points to any more goes at the next save.
import hashlib, os, shutil, tempfile

import aos_lib as L
import aos_pic
from agentbase import log
from aos_pic import EXT, MAX_COUNT

def media_mark(m):
    """What `history ls` puts before the words for one picture: [image png 97B red.png]."""
    name = str(m.get('name') or '').replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')
    bits = ['image', str(m.get('mime', '')).split('/')[-1]] + ([f'{m["bytes"]}B'] if 'bytes' in m else []) + ([name] if name else [])
    return '[' + ' '.join(bits) + ']'


def check_one(p):
    """One --image path -> (0, mime, bytes) or (exit code, English). Only absolute paths of files; no URLs; what the file
    itself must be is aos_pic.load: a picture it cannot take is turned away here, before a model refuses it."""
    bad = L.path_check('--image', p, 'this version takes no URLs, only the absolute path of a file')
    if bad:
        return 2, bad[1]
    try:
        mime, b = aos_pic.load(p)
    except aos_pic.PicBad as e:
        return 2, f'--image: {e}'
    return 0, mime, b


def media_line(m, note=''):
    """The line after an answer for one picture the model returned: [image png 998404B /abs/path.png], or with a note
    ([image png 998404B /tmp/a.png not kept: ...]). The size is the item's, else the file's; none when neither is known."""
    m = m if isinstance(m, dict) else {}
    p, n = m.get('path'), m.get('bytes')
    if not isinstance(n, int):
        try:
            n = os.path.getsize(p) if isinstance(p, str) else None
        except (OSError, TypeError, ValueError, OverflowError):
            n = None
    bits = ['image', str(m.get('mime') or m.get('type') or '?').split('/')[-1]] + ([f'{n}B'] if n is not None else []) + [str(p or '?')]
    return '[' + ' '.join(bits) + (' ' + note if note else '') + ']'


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
        if len(paths) > MAX_COUNT:
            return 2, f'--image: too many pictures: {len(paths)}, limit {MAX_COUNT}'
        got = []
        for p in paths:
            r = check_one(p)
            if r[0]:
                return r
            got.append((p, r[1], r[2]))
        rc, items = self.media_copy([(mime, b, os.path.basename(p)) for p, mime, b in got])
        return (rc, items) if not rc else (1, f'--image: cannot keep a copy of the picture: {items}')

    def media_copy(self, got):
        """Copy pictures into X/agent/media/. got = [(mime, bytes, name or None), ...] -> (0, items), each copy held (it is not
        cleaned until media_release), or (1, why). The copies and the hold go in under the lock the clean-up runs under."""
        items = []
        with self.cv:
            try:
                d = self.media_dir()
                for mime, b, name in got:
                    fn = hashlib.sha256(b).hexdigest()[:16] + '.' + EXT[mime]
                    f = os.path.join(d, fn)
                    if not os.path.exists(f):
                        tmp = os.path.join(d, '.' + fn + '.tmp')      # a name and half a picture never stay together
                        with open(tmp, 'wb') as fh:
                            fh.write(b)
                        os.chmod(tmp, 0o444)
                        os.replace(tmp, f)
                    self.media_pending[fn] = self.media_pending.get(fn, 0) + 1
                    items.append({'type': 'image', 'mime': mime, 'path': f, **({'name': name} if name else {}), 'bytes': len(b)})
            except OSError as e:
                self.media_release(items)
                return 1, e.strerror or str(e)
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

    # ----- the pictures the model returns ("Taking in images returned by the model" in aos-spec/agent/image/image-gen) -----
    media_notes = None      # {id(entry): (entry, [line, ...])}: the "not kept" lines of the reply an entry holds, until the round is answered

    def media_reply(self, reply):
        """The reply's "media" -> (items for the assistant entry, lines to print after the answer, why the reply is turned away).
        Every picture is checked as --image is; only when all pass are they copied (held: media_release once the entry is in the
        history); a one-shot has no instance, so it only checks and records the llm's own paths. Without image nothing is
        copied or recorded, and each picture gets a "not kept" line (X/log too)."""
        if "media" not in reply or reply.get("media") == []:
            return [], [], None
        ms = reply.get('media')
        if not isinstance(ms, list):
            return None, [], 'the llm reply has "media" that is not a list'
        if not self.has_ext('image'):
            where = ('add "image" to "ext" in the source\'s agent/meta.json' if self.oneshot else f'"{self.root()} agent ext add image"')
            lines = [media_line(m, 'not kept: this agent does not carry the extension image (' + where + ' takes it on); '
                                   'the file stays there at least one hour') for m in ms]
            for ln in lines:
                log(ln)
            return [], lines, None
        if len(ms) > MAX_COUNT:
            return None, [], f'the llm\'s reply has too many images: {len(ms)}, limit {MAX_COUNT} (its files are left where they are)'
        got = []
        for n, m in enumerate(ms, 1):
            p = m.get('path') if isinstance(m, dict) else None
            r = check_one(p) if isinstance(p, str) and p.startswith('/') else (2, f'--image: the path {p!r} is not the absolute path of a file')
            if r[0]:
                return None, [], f'the llm\'s reply image {n}: {r[1].replace("--image: ", "", 1)} (the llm\'s files are left where they are)'
            got.append((p, r[1], r[2]))
        if self.oneshot or not self.proc:
            return [{'type': 'image', 'mime': mime, 'path': p, 'bytes': len(b)} for p, mime, b in got], [], None
        rc, items = self.media_copy([(mime, b, None) for p, mime, b in got])
        return (items, [], None) if not rc else (None, [], f'the llm\'s reply images could not be kept: {items}')

    def media_note(self, entry, lines):
        """Remember the "not kept" lines of the reply this assistant entry holds; the ones of entries no longer in the history go."""
        with self.cv:
            live = {id(e) for e in self.history}
            self.media_notes = {k: v for k, v in (self.media_notes or {}).items() if k in live}
            self.media_notes[id(entry)] = (entry, lines)

    def media_round(self, r):
        """What a round that is answered returns: (the pictures taken in this round, the lines after its answer). They are read from
        the assistant entries the round added, so a round that stopped and went on (also merged with the next one) keeps them."""
        items, lines = [], []
        with self.cv:
            live = {id(x) for x in self.history}
            for e in r['added']:
                notes = (self.media_notes or {}).pop(id(e), (None, []))[1]
                if id(e) in live and e.get('role') == 'assistant':
                    ms = [m for m in e.get('media') or [] if isinstance(m, dict)]
                    items += ms
                    lines += [media_line(m) for m in ms] + notes
        return items, lines
