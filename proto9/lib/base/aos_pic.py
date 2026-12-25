# aos_pic.py: what a picture file is (png, jpeg, gif, webp by its first bytes), its width and height, and the limits, read and checked from one opened file; no decoding.
import os
import stat
import struct

MAX_BYTES = 5 << 20     # "Attaching images" in aos-spec/agent/image (the limits are ours): one picture at most 5 MiB ...
MAX_COUNT = 8           # ... and at most 8 pictures in one message
MAX_PIXELS = 25_000_000    # "Attaching images" in aos-spec/agent/image (the limits are ours): width x height at most 25 million (5000 x 5000);
                           # a model takes a picture of 8000 x 8000 (64 million) in, then refuses the call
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


class PicBad(Exception):
    """A file that cannot go as a picture; its text is the reason, in English."""


def _cannot(p, e):
    if isinstance(e, ValueError):      # a NUL or a lone surrogate in it: shown escaped
        return PicBad(f'cannot read {p!r}: no path of a file')
    return PicBad(f'cannot read "{p}": {e.strerror or e}')


def _read(fd, n):
    """Up to n bytes from fd: fewer only at the end of the file."""
    got = []
    while n > 0:
        b = os.read(fd, min(n, 1 << 16))
        if not b:
            break
        got.append(b)
        n -= len(b)
    return b''.join(got)


def load(p, take=None):
    """One picture file -> (mime, bytes), or PicBad. Everything is checked on the opened file, not on the path again. take,
    when given, is called with the file's size once the first bytes say it is a picture, before the rest is read, and
    again with what more was read than that size (the file grew); what it raises goes through."""
    try:
        if not stat.S_ISREG(os.stat(p).st_mode):      # not even opened: opening a device can have effects
            raise PicBad(f'"{p}" is not a file')
        fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
    except (OSError, ValueError) as e:
        raise _cannot(p, e) from None
    try:
        try:
            st = os.fstat(fd)
            if not stat.S_ISREG(st.st_mode):
                raise PicBad(f'"{p}" is not a file')
            if st.st_size > MAX_BYTES:
                raise PicBad(f'image too large: {st.st_size} bytes, limit {MAX_BYTES} ("{p}")')
            b = _read(fd, 32)
        except OSError as e:
            raise _cannot(p, e) from None
        mime = sniff(b)
        if not mime:
            raise PicBad(f'"{p}" is not a png, jpeg, gif or webp picture (the first bytes of the file say so, not its name)')
        if take:
            take(st.st_size)
        try:
            b += _read(fd, MAX_BYTES + 1 - len(b))
        except OSError as e:
            raise _cannot(p, e) from None
    finally:
        os.close(fd)
    if len(b) > MAX_BYTES:
        raise PicBad(f'image too large: more than {MAX_BYTES} bytes ("{p}")')
    if take and len(b) > st.st_size:
        take(len(b) - st.st_size)
    wh = size_of(b, mime)
    if isinstance(wh, str):
        raise PicBad(f'"{p}" is a broken {EXT[mime]} picture: {wh}')
    if wh[0] < 1 or wh[1] < 1 or wh[0] * wh[1] > MAX_PIXELS:
        raise PicBad(f'picture too large: {wh[0]} x {wh[1]} pixels, limit {MAX_PIXELS} pixels in all ("{p}"; make it smaller first)')
    return mime, b
