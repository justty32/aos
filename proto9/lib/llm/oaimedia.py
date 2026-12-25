# oaimedia.py: images in for the OpenAI-format llms (aos-spec/llm/media.md): a user message's "media" read from its files
# and sent as data URLs (contents gives the media function of oailib.to_messages), what to say when they cannot go
# (refused: which message, which image, why; exit 2, nothing sent) and the note added when a call carrying images fails.
# Used by llm/openai-image (through oaicli) and llm-kernel (a model with "openai" recorded as taking images). Also the images
# out (aos-spec/llm/image-gen.md): save_image writes a returned image as a finished file in a folder of the system's temporary
# folder (llm/openai-image-gen, llm/fake-llm), and deletes what is older than an hour.
# Every image is judged as opened (aos_pic.load), in the two uses alike: contents (sent by us) and why_not (its path passed on).
import base64, hashlib, os, stat, tempfile, time

import aos_pic
from aos_pic import EXT
from oailib import MediaError

KEEP = 3600       # s a returned image's file stays ("Returned images are files written by the llm" in aos-spec/llm/image-gen.md)
MIMES = tuple(EXT)       # the four kinds (aos-spec/llm/media.md, details)
CALL_MAX = 64 << 20      # ours: the image files of one call, all together ("Images" in aos-spec/llm/kernel/impl/call); the limits of one image are aos_pic's


class Room:
    """What is left of CALL_MAX in one call: take(n) before n bytes are read, or PicBad. more: then told of the n bytes too (the
    llm kernel's count of all calls together, llmkbody.Share.take); what it raises goes through."""
    def __init__(self, more=None):
        self.left, self.more = CALL_MAX, more

    def take(self, n):
        self.left -= n
        if self.left < 0:
            raise aos_pic.PicBad(f'the images of this call are too large together: over {CALL_MAX} bytes')
        if self.more:
            self.more(n)


def read_media(n, media, room):
    """The images of one message (n: its place) one by one: (mime, bytes), each read from its file and judged as opened.
    Raises MediaError (which image and why) at the first that cannot go."""
    if not isinstance(media, list) or not media:
        raise MediaError(n, '"media" is not a list of images')
    if len(media) > aos_pic.MAX_COUNT:
        raise MediaError(n, f'too many pictures: {len(media)}, limit {aos_pic.MAX_COUNT}')
    for k, it in enumerate(media, 1):
        who = f'image {k}' + (f' ({it["name"]})' if isinstance(it, dict) and it.get('name') else '')
        if not isinstance(it, dict) or it.get('type') != 'image' or not isinstance(it.get('path'), str):
            raise MediaError(n, f'{who} is not an image item ({{"type": "image", "mime", "path"}})')
        if it.get('mime') not in MIMES:
            raise MediaError(n, f'{who} has mime {it.get("mime")!r}, not one of {", ".join(MIMES)}')
        if not it['path'].startswith('/'):
            raise MediaError(n, f'{who}: "{it["path"]}" is not an absolute path')
        try:
            mime, data = aos_pic.load(it['path'], room.take)
        except aos_pic.PicBad as ex:
            raise MediaError(n, f'{who}: {ex}')
        if mime != it['mime']:
            raise MediaError(n, f'{who} says {it["mime"]}, but the file is {mime} ("{it["path"]}")')
        yield mime, data


def data_urls(n, e, room):
    """The images of history message n (entry e) as data URLs. Raises MediaError when one cannot go: nothing of the call
    is sent then. room: the call's Room."""
    return [f'data:{mime};base64,' + base64.b64encode(data).decode() for mime, data in read_media(n, e['media'], room)]


def contents(take=None):
    """For one call -> the media function of oailib.to_messages: the content of a message that carries media (a user's, or an
    assistant's in the message right after it): the words (when there are any), then each image as a data URL. take: Room's more."""
    room = Room(take)

    def content(n, e, text):
        return ([{'type': 'text', 'text': text}] if text else []) + [{'type': 'image_url', 'image_url': {'url': u}}
                                                                     for u in data_urls(n, e, room)]
    return content


def why_not(req):
    """For a call whose image paths are passed on to another llm: every image in "history" and in the copies in "round" is
    judged as if it were sent. -> '' or the English why nothing is sent."""
    bad = []
    for key in ('history', 'round'):
        v, room = req.get(key), Room()      # the copies are not counted a second time
        for n, e in enumerate(v if isinstance(v, list) else [], 1):
            if isinstance(e, dict) and e.get('media'):
                try:
                    for _ in read_media(n, e['media'], room):
                        pass
                except MediaError as ex:
                    if key == 'round':
                        return f'cannot pass on the images of round item {n}: {ex.why}; nothing was sent'
                    bad.append((n, ex.why))
        if bad:
            return refused(MediaError(*bad[0], bad), 0)
    return ''


def refused(e, off):
    """The English for a MediaError (every message at once), numbered as the whole history counts (off: the messages a
    --fresh call left out before these)."""
    ns = [n + off for n, _ in e.every]
    return (f'cannot send the images of history message{"" if len(ns) == 1 else "s"} {", ".join(map(str, ns))}, so nothing '
            'was sent: ' + '; '.join(f'message {n + off}: {why}' for n, why in e.every)
            + '. Take each such message away (for an agent: "agent history rm N", highest number first: '
            + ', '.join(f'history rm {n}' for n in sorted(ns, reverse=True)) + ').')


def media_note(hist, off):
    """When a call carrying images fails upstream: which messages carry them and how to take one away."""
    got = [f'{n + off} ({", ".join(str(m.get("name") or "?") for m in e["media"] if isinstance(m, dict))})'
           for n, e in enumerate(hist, 1) if isinstance(e, dict) and isinstance(e.get('media'), list) and e['media']]
    if not got:
        return ''
    return (f' -- This call carried images: history message {"; message ".join(got)}. If the model refused an image, every '
            'later call sends it again and fails the same way until that message is gone (for an agent: "agent ctl cancel" '
            'drops the stopped round, "agent history rm N" takes a message away, highest number first).')


class PicError(Exception):
    """A returned image that cannot be kept: its text is the English reason."""


def media_dir(prefix):
    """<temporary folder>/<prefix>-<uid>, made (0700) when it is not there; one that is there must be ours: a folder (not a
    link), our owner, mode 0700 (the temporary folder is shared). Files in it older than an hour are deleted (a leftover
    temporary name too). Raises PicError."""
    d = os.path.join(tempfile.gettempdir(), f'{prefix}-{os.getuid()}')
    try:
        os.mkdir(d, 0o700)
        os.chmod(d, 0o700)
    except FileExistsError:
        pass
    except OSError as ex:
        raise PicError(f'cannot make the picture folder {d}: {ex.strerror or ex}')
    try:
        st = os.lstat(d)
    except OSError as ex:
        raise PicError(f'cannot look at the picture folder {d}: {ex.strerror or ex}')
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
        raise PicError(f'the picture folder {d} is not ours (owner, mode 0700, not a link)')
    now = time.time()
    try:
        with os.scandir(d) as it:
            for f in it:
                try:
                    if f.is_file(follow_symlinks=False) and f.stat(follow_symlinks=False).st_mtime < now - KEEP:
                        os.unlink(f.path)
                except OSError:
                    pass
    except OSError:
        pass
    return d


def save_image(b, prefix):
    """Image bytes -> the item {"type", "mime", "path", "bytes"} of a finished file in media_dir(prefix): written under a
    temporary name, then renamed (nobody reads half a file); the name is the first 16 letters of the content's sha256 and
    the extension. Raises PicError (not a picture of the four kinds; folder not ours; cannot write)."""
    mime = aos_pic.sniff(b)
    if mime is None:
        raise PicError('it is not a png, jpeg, gif or webp picture')
    d = media_dir(prefix)
    name = hashlib.sha256(b).hexdigest()[:16] + '.' + EXT[mime]
    path, tmp = os.path.join(d, name), os.path.join(d, f'.{name}.{os.getpid()}.tmp')
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as fh:
            fh.write(b)
        os.replace(tmp, path)
    except OSError as ex:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise PicError(f'cannot write the picture to {d}: {ex.strerror or ex}')
    return {'type': 'image', 'mime': mime, 'path': path, 'bytes': len(b)}
