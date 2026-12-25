# mailspool.py: what the agent's mail and its delivery programs share: the letter check, the spools, the size limit, texts.
# Shared by agentmail.py, mail-exec (X/agent/mail/.exec) and the door. The letter check of put ("Letters" and "put" in
# aos-spec/agent/mail: a JSON object, the keys it must have, a "topic" when there is one; any other key passes); the
# topic and title checks send uses too (no control characters in them); the spools where a sender puts a letter while the
# agent is stopped or asleep (X/agent/mail/door/spool/ and X/agent/mail/spool/; one file a letter, written through the
# folder's fd with a cap on the whole spool: spool_put; the agent takes them in when it starts and on every mail command,
# reading them as input nobody vouches for: spool_take; a letter's file goes once the mailbox is saved: spool_drop); the size limit of a letter through the door (as sent and as
# kept, with no lone surrogate); the English of "X is not running", shown (fit to print) and the help of put.
import errno, json, os, stat, time, unicodedata
from collections import namedtuple

import aos_json

MUST = ('id', 'from', 'to', 'title')                                  # "Letters" in aos-spec/agent/mail
TOPIC_MAX = 80        # "Letters" in aos-spec/agent/mail: "topic" is one line, not empty, at most 80 characters
PUT_ROW = ('put', 'deliver one letter, a JSON object on stdin, to this mailbox')     # "help" in aos-spec/base/call
MAIL_MAX = 1 << 20    # ours: a letter through the door, or a file in the spool, is at most 1 MiB
SAID_MAX = 200        # ours: what the receiver's side said is shown cut to 200 characters, one line
PATH_SHOWN = 4096     # ours: a receiver's root is shown as given up to this (a path on Linux is no longer)
REPLY_MAX = 64 << 10  # ... and its reply is read to 64 KiB at most (more: a failure)
SPOOL_LETTERS = 2000  # ours: a sender puts no letter in a spool holding 2000 entries ...
SPOOL_BYTES = 32 << 20  # ... or 32 MiB (all its files together, the new one too); the agent's own mailbox has the same caps
SHARE = 4             # ours: one sender has at most a quarter of either (of the bytes always room for one whole letter)
IDLE_WAIT = 5         # ours: seconds a caller of the mail door may send nothing before its letter is there
OLD_DOT = 3600        # ours: a name starting with "." in the spool (a temp file) older than this many seconds is taken away


def is_ctl(c):
    """A control character (Unicode category Cc: TAB, ESC, DEL, ...)."""
    return unicodedata.category(c) == 'Cc'


def breaks(c):
    """A control character or a line or paragraph separator (Unicode Cc, Zl, Zp): it would break a printed line."""
    return unicodedata.category(c) in ('Cc', 'Zl', 'Zp')


def _json_line(v):
    """Compact JSON with no character that breaks(): json leaves DEL, C1 and U+2028/9 raw."""
    return ''.join(f'\\u{ord(c):04x}' if breaks(c) else c for c in json.dumps(v, ensure_ascii=False))


def field(v):
    """"show and rm" in aos-spec/agent/mail: a value as show prints it, on one line."""
    return v if isinstance(v, str) and not any(breaks(c) for c in v) else _json_line(v)


def field_key(k):
    """A letter's key as show prints it: as JSON when as it is it could break the line or be read as something else."""
    odd = not k or k != k.strip() or k in ('n', 'dir', 're letter', 'at local') or any(c in ':"' or breaks(c) for c in k)
    return _json_line(k) if odd else k


def topic_why(t, ctl=True):
    """"Letters" in aos-spec/agent/mail (no TAB or other control character): what is wrong with a "topic", or None when it is
    fine. ctl=False: no control-character check, for letters put before (the spool; not checked again: "When R is running or stopped" in aos-spec/agent/mail)."""
    if not isinstance(t, str) or not t.strip() or '\n' in t or '\r' in t:
        return 'the topic is not one line of text (it must be one line, not empty: "Letters" in aos-spec/agent/mail)'
    if len(t) > TOPIC_MAX:
        return f'the topic is longer than {TOPIC_MAX} characters ("Letters" in aos-spec/agent/mail)'
    if ctl and any(is_ctl(c) for c in t):
        return f'the topic {CTL_WHY}'
    return None


CTL_WHY = 'has a TAB or another control character (it must be one line of plain text: "Letters" in aos-spec/agent/mail)'


def title_ctl_why(t):
    """"Letters" in aos-spec/agent/mail: "title" (one line, not empty, checked apart) with a TAB or another control character -> why."""
    return f'the title {CTL_WHY}' if isinstance(t, str) and any(is_ctl(c) for c in t) else None


def ends_why(d):
    """"Letters" in aos-spec/agent/mail: "from", "to", "reply_to" are each one line of text;
    what they name is not checked; null is taken as before -> why."""
    for k in ('from', 'to', 'reply_to'):
        if d.get(k) is not None and (not isinstance(d[k], str) or any(is_ctl(c) for c in d[k])):
            return f'"{k}" is not one line of text without control characters ("Letters" in aos-spec/agent/mail)'
    return None


def plain(t):
    """"ls" in aos-spec/agent/mail: a title as ls prints it: a control character or line separator (in a letter put before)
    printed as a blank, so the columns stay as they are; not a string -> as str() prints it."""
    return ''.join(' ' if breaks(c) else c for c in t) if isinstance(t, str) else str(t)


def topic_shown(t):
    """"ls" in aos-spec/agent/mail: the topic as ls prints it, or None when it has none: a control character (a TAB in a
    letter put before) is printed as a blank, so the columns stay as they are."""
    if topic_why(t, ctl=False):
        return None
    return plain(t)


def spool_dir(X):
    return os.path.join(X, 'agent', 'mail', 'spool')


def door_spool_dir(X):
    return os.path.join(X, 'agent', 'mail', 'door', 'spool')


def too_big_why():
    return f'the letter is larger than {MAIL_MAX} bytes (the limit of a letter through the mail door)'


def letter_bytes(d):
    """The letter d as the mailbox keeps it (its JSON, UTF-8) -> (bytes, None), or (None, English why) when it cannot be
    written so: a string in it (a key or a value, at any depth) holds a lone surrogate (JSON "\\ud800" with no pair:
    one such letter made save.json unwritable and the agent unusable)."""
    try:
        return json.dumps(d, ensure_ascii=False).encode('utf-8'), None
    except UnicodeEncodeError:
        pass
    except (ValueError, RecursionError) as e:
        return None, f'it cannot be written out as JSON ({type(e).__name__})'
    where = None
    for k, v in (d.items() if isinstance(d, dict) else ()):
        try:
            json.dumps({k: v}, ensure_ascii=False).encode('utf-8')
        except (UnicodeEncodeError, ValueError, RecursionError):
            where = json.dumps(k)      # ASCII: a lone surrogate in the key itself comes out as \udXXX
            break
    return None, (f'{"the field " + where if where else "a field"} holds a lone surrogate (a \\ud800-\\udfff escape with no '
                  'pair: not a character, UTF-8 cannot hold it)')


def check_letter(raw, new=True):
    """"put" in aos-spec/agent/mail: readable as a JSON object, has every key "Letters" says it must (any other key passes).
    "to" is not compared. Ours on top (the "Letters" shape, so ls stays one line a letter): "title" a string, one line, not
    empty; no lone surrogate in any string, and at most MAIL_MAX bytes as the mailbox keeps it (its JSON written out
    again: "1e9" is kept as "1000000000.0"). new=False: a letter put before (the spool), its
    "title", "topic", "from", "to" and "reply_to" not checked again for control characters ("When R is running or stopped" in aos-spec/agent/mail).
    -> (letter, None) or (None, English why it is refused)."""
    sent = len(raw) if isinstance(raw, bytes) else len(raw.encode('utf-8', 'surrogatepass'))      # its size as sent
    if isinstance(raw, bytes):
        try:
            raw = raw.decode('utf-8')
        except UnicodeDecodeError:
            return None, 'not UTF-8 text'
    try:
        d = aos_json.loads(raw)
    except aos_json.TooDeep as e:      # any sender may write into the spool
        return None, str(e)
    except ValueError as e:
        return None, f'not JSON ({e})'
    if not isinstance(d, dict):
        return None, 'not a JSON object'
    miss = [k for k in MUST if k not in d]
    if miss:
        return None, f'no {", ".join(json.dumps(k) for k in miss)} (a letter must have {", ".join(MUST)}: "Letters" in aos-spec/agent/mail)'
    t = d['title']
    if not isinstance(t, str) or not t.strip() or '\n' in t or '\r' in t:
        return None, 'the title is not one line of text (it must be one line, not empty: "Letters" in aos-spec/agent/mail)'
    if new and title_ctl_why(t):      # "put" in aos-spec/agent/mail; a letter put before (the spool) is not checked again
        return None, title_ctl_why(t)
    if new and ends_why(d):
        return None, ends_why(d)
    if 'topic' in d:      # "put" in aos-spec/agent/mail: a letter without one is taken as before
        why = topic_why(d['topic'], ctl=new)
        if why:
            return None, why
    b, why = letter_bytes(d)
    if why:
        return None, why
    if len(b) > MAIL_MAX:
        return None, (f'the letter is {sent} bytes as sent, but {len(b)} bytes as the mailbox keeps it (its JSON written out '
                      f'again: ", " and ": " between items, numbers such as 1e9 in full), over the limit of {MAIL_MAX} '
                      'bytes, which counts the size as kept (the limit of a letter through the mail door)')
    return d, None


class SpoolFull(Exception):
    """The spool holds as many entries, or bytes with the letter coming, as it may: English, the counts and the limits."""


LIMITS_FILE = 'limits.json'      # in X/agent/mail ("Box and spool limits" in aos-spec/agent/mail)
LIMITS_MAX = 4096
IDLE_MAX = 10      # the whole letter must come within 10 s anyway (maildoor.DOOR_WAIT)
Limits = namedtuple('Limits', 'letters bytes sender_letters sender_bytes idle_seconds why')      # why: English why the file was not used, or ''


def limits_from(d, why=''):
    """-> Limits of the object of a limits.json; a missing key: its default (a sender's share follows the box's number).
    ValueError: a value that cannot be one."""
    letters, most = d.get('letters', SPOOL_LETTERS), d.get('bytes', SPOOL_BYTES)
    if not all(type(n) is int and n >= 0 for n in (letters, most)):
        raise ValueError('"letters" and "bytes" are whole numbers, 0 or more')
    share = d.get('sender_letters', max(letters // SHARE, 1)), d.get('sender_bytes', max(most // SHARE, MAIL_MAX))
    if not all(type(n) is int and n >= 0 for n in share):
        raise ValueError('"sender_letters" and "sender_bytes" are whole numbers, 0 or more')
    idle = d.get('idle_seconds', IDLE_WAIT)
    if type(idle) not in (int, float) or not 0 < idle <= IDLE_MAX:
        raise ValueError(f'"idle_seconds" is a number over 0, at most {IDLE_MAX}')
    return Limits(letters, most, *share, idle, why)


def box_limits(mfd):
    """The limits of the mailbox and of the spools, from limits.json in the folder of the fd mfd (X/agent/mail): the file of a
    proc that may be shut in, so no link is followed, only a plain file, at most LIMITS_MAX bytes. -> Limits."""
    default = lambda why='': limits_from({}, why)
    try:
        fd = os.open(LIMITS_FILE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=mfd)
    except FileNotFoundError:
        return default()
    except OSError as e:
        return default(f'mail/{LIMITS_FILE} cannot be opened ({e.strerror or e}): the default limits are used')
    try:
        with os.fdopen(fd, 'rb') as fh:
            st = os.fstat(fh.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size > LIMITS_MAX:
                raise ValueError(f'not a plain file of at most {LIMITS_MAX} bytes')
            return limits_from(json.loads(fh.read(LIMITS_MAX)))
    except (OSError, ValueError, AttributeError, RecursionError) as e:
        return default(f'mail/{LIMITS_FILE} is wrong ({e}): the default limits are used')


def limits_of(X):
    """box_limits of the agent root X; below X no link is followed."""
    fds = []
    try:
        fds.append(os.open(X, os.O_PATH | os.O_DIRECTORY))
        for n in ('agent', 'mail'):
            fds.append(os.open(n, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fds[-1]))
        return box_limits(fds[-1])
    except OSError:
        return limits_from({})
    finally:
        for fd in fds:
            os.close(fd)


def from_of(letter):
    """The sender a letter names, for counting its share: its "from" ('' when that is no text), a path written one way."""
    f = letter.get('from')
    if not isinstance(f, str):
        return ''
    return os.path.normpath('/' + f.lstrip('/')) if f.startswith('/') else f


def sender_of(raw):
    """from_of of a letter's bytes (a file of the spool), or None: not a letter."""
    try:
        d = json.loads(raw)
        return from_of(d) if isinstance(d, dict) else None
    except (ValueError, RecursionError):
        return None


def _spool_use(dfd, who):
    """[the letters, their bytes] in the spool folder that name who as their sender. What cannot be read as a letter is nobody's."""
    use = [0, 0]
    for e in os.listdir(dfd):
        try:
            fd = os.open(e, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC, dir_fd=dfd)
        except OSError:
            continue
        try:      # a folder too may lie there: not for a file object
            st = os.fstat(fd)
            if stat.S_ISREG(st.st_mode) and st.st_size <= MAIL_MAX:
                raw = b''
                while len(raw) < st.st_size and (more := os.read(fd, st.st_size - len(raw))):
                    raw += more
                if sender_of(raw) == who:
                    use = [use[0] + 1, use[1] + st.st_size]
        except OSError:
            pass
        finally:
            os.close(fd)
    return use


def spool_put(dfd, data, limits=None):
    """Put a checked letter into a spool folder: dfd is an fd of it, opened by the caller without
    following a link (a name is only used inside it). First the whole spool is counted (every entry, temp files too;
    lstat: nothing followed): at limits' letters (SPOOL_LETTERS) entries, or over its bytes with this one, SpoolFull; the same
    for the letters of this one's sender ("from") and its share (read only when there may be that much). Then a temp file
    (".<name>.tmp": O_EXCL, O_NOFOLLOW, 0600; the agent skips names starting with "."), renamed to <name> once written;
    the names sort in the order they came. A spool a sender can write may hold anything all the same: the agent reads it
    as input nobody vouches for (spool_take). -> the name."""
    n = size = 0
    for e in os.listdir(dfd):
        try:
            size += os.lstat(e, dir_fd=dfd).st_size
            n += 1
        except OSError:
            pass
    lim = limits or limits_from({})
    if n >= lim.letters or size + len(data) > lim.bytes:
        raise SpoolFull(f'{n} letters, {size} bytes waiting; it holds at most {lim.letters} letters or {lim.bytes} bytes, set in the '
                        f"receiver's agent/mail/{LIMITS_FILE}")
    if n >= lim.sender_letters or size + len(data) > lim.sender_bytes:
        n, size = _spool_use(dfd, sender_of(data))
        if n >= lim.sender_letters or size + len(data) > lim.sender_bytes:
            raise SpoolFull(f'{n} letters, {size} bytes of this sender waiting; it holds at most {lim.sender_letters} letters or '
                            f"{lim.sender_bytes} bytes from one sender, set in the receiver's agent/mail/{LIMITS_FILE}")
    while True:
        name = f'{time.time_ns():020d}-{os.getpid()}.json'
        tmp = '.' + name + '.tmp'
        try:      # never through a link put there
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=dfd)
            break
        except FileExistsError:
            continue
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(data)
        os.rename(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
    except BaseException:
        try:
            os.unlink(tmp, dir_fd=dfd)
        except OSError:
            pass
        raise
    return name


def _kind(mode):
    for f, k in ((stat.S_ISDIR, 'a folder'), (stat.S_ISLNK, 'a symbolic link'), (stat.S_ISFIFO, 'a FIFO'),
                 (stat.S_ISSOCK, 'a socket'), (stat.S_ISCHR, 'a device'), (stat.S_ISBLK, 'a device')):
        if f(mode):
            return k
    return 'not a plain file'


def spool_take(dirs, maxb=MAIL_MAX, hold=None, taken=()):
    """Take out what is in the spool folders dirs, as input nobody vouches for (a proc shut in by a namespace may write
    X/agent/mail/door/spool): in the order of the names, all folders together; a name is only used
    inside its folder (opened through the folder's fd); a link is not followed (O_NOFOLLOW), a FIFO does not block
    (O_NONBLOCK), only a plain file is read, at most maxb bytes. A file read is left there (the caller takes it away with
    spool_drop once the letter is saved); any other entry is taken away once looked at (unlink does
    not follow a link; a folder is left, it is said once more each time). An entry whose ref [name, mtime in ns] is in
    taken (read before, not yet taken away) is skipped, unread. A name starting with "." is a temp file:
    left, unless older than OLD_DOT. hold(name) is asked before a letter is read, hold(name, its bytes) after: true leaves it
    in the spool, unsaid. Yields (bytes, None, ref) for a file read, (None, the English line for X/log, None) for one
    that was not."""
    taken = {tuple(r) for r in taken}
    fds, names = [], []
    for d in dirs:
        try:
            fd = os.open(d, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except OSError:
            continue
        fds.append(fd)
        try:
            names += [(n, fd) for n in os.listdir(fd)]
        except OSError:
            pass
    try:
        for n, fd in sorted(names):
            if n.startswith('.'):
                try:
                    st = os.lstat(n, dir_fd=fd)
                    if not stat.S_ISDIR(st.st_mode) and time.time() - st.st_mtime > OLD_DOT:
                        os.unlink(n, dir_fd=fd)
                except OSError:
                    pass
                continue
            if hold and hold(n):
                continue
            got, why, ref = _take_one(n, fd, maxb, hold, taken)
            if got is None and why is None:
                continue      # gone meanwhile (someone else took it), held, or taken before
            yield got, why, ref
    finally:
        for fd in fds:
            os.close(fd)


def spool_drop(dirs, refs):
    """Take away from the spool folders dirs the files of refs (spool_take's), each only while it is still that file (same
    mtime). -> the refs that may still be there (not: gone, or another file by that name)."""
    fds, unseen, left = [], False, []
    for d in dirs:
        try:
            fds.append(os.open(d, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
        except (FileNotFoundError, NotADirectoryError):
            pass
        except OSError as e:
            unseen = unseen or e.errno != errno.ELOOP
    try:
        for ref in refs:
            gone = stuck = False
            for fd in fds:
                try:
                    if os.lstat(ref[0], dir_fd=fd).st_mtime_ns == ref[1]:
                        os.unlink(ref[0], dir_fd=fd)
                        gone = True
                except FileNotFoundError:
                    pass
                except OSError:
                    stuck = True
            if stuck or (unseen and not gone):
                left.append(ref)
    finally:
        for fd in fds:
            os.close(fd)
    return left


def _take_one(n, fd, maxb, hold=None, taken=()):
    try:
        f = os.open(n, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOCTTY, dir_fd=fd)
    except FileNotFoundError:
        return None, None, None
    except OSError:      # a link (ELOOP), a socket (ENXIO), ...
        try:
            kind = _kind(os.lstat(n, dir_fd=fd).st_mode)
        except OSError:
            return None, None, None
        f = None
    raw = why = ref = None
    if f is not None:
        try:
            st = os.fstat(f)
            if not stat.S_ISREG(st.st_mode):
                kind = _kind(st.st_mode)
            elif (n, st.st_mtime_ns) in taken:
                return None, None, None
            elif st.st_size > maxb:
                why = f'deleted a letter it could not read (larger than {maxb} bytes)'
            else:
                ref = [n, st.st_mtime_ns]
                raw = os.read(f, maxb + 1)
                while len(raw) <= maxb:
                    more = os.read(f, maxb + 1 - len(raw))
                    if not more:
                        break
                    raw += more
                if len(raw) > maxb:
                    raw, why = None, f'deleted a letter it could not read (larger than {maxb} bytes)'
        finally:
            os.close(f)
    if raw is None and why is None:
        if kind == 'a folder':
            try:
                os.rmdir(n, dir_fd=fd)       # an empty one goes; one with something in it is left (and said again)
            except OSError:
                return None, 'spool: left a folder in it (not a letter; not empty, so not taken away)', None
            return None, 'spool: took away an empty folder (not a letter)', None
        why = f'spool: took away {kind} (not a letter; not followed, not read)'
    if raw is not None:
        return (None, None, None) if hold and hold(n, raw) else (raw, None, ref)
    try:
        os.unlink(n, dir_fd=fd)      # the entry itself (a link goes, not what it points to)
    except FileNotFoundError:
        return None, None, None      # someone else took it
    except OSError:
        pass
    return None, why, None


def said_text(X, text):
    """What X's side said (its reply to a put: nobody vouches for it), made fit to show to whoever sent: its first
    line, without a leading "error: ", cut to SAID_MAX characters, control and format characters (ESC, newlines,
    bidi marks, ...) as ?, inside a label that says who said it: X said: "..."."""
    t = text.lstrip('\n').split('\n', 1)[0].rstrip('\r')
    t = t[len('error: '):] if t.startswith('error: ') else t
    pre = f'{shown_root(X)} said: "'
    if t.startswith(pre) and t.endswith('"'):      # already shown so by X's door program: not twice
        t = t[len(pre):-1]
    return pre + shown(t) + '"'


def shown_root(t):
    """A root or a path below it, as shown(), but whole: two agents deep under one kernel differ only at the end."""
    return shown(t, PATH_SHOWN)


def shown(t, n=SAID_MAX):
    """A text nobody vouches for (what a receiver said, a receiver's path as given) made fit to print in one line:
    control, format and line-separator characters (ESC, newlines, bidi marks, ...) and lone surrogates as ?, cut to
    n characters ("..." after)."""
    t = ''.join('?' if unicodedata.category(c) in ('Cc', 'Cf', 'Cs', 'Zl', 'Zp') else c for c in str(t))
    return t if len(t) <= n else t[:n] + '...'


def not_running_text(X):
    """What a put into the spool of a stopped X says (mail-exec says it, mailput compares with it: both through here)."""
    return f'{shown_root(X)} is not running; the letter will be read when it starts.'
