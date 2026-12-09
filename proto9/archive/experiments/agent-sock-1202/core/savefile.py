"""The save file: saved.jsonl in a save directory. First line: {"aos_agent_save": 2, "saved_at", "next_id", "turns",
"def": {...}, "parts": {...}}; then one line per message {"turn", "at", "msg"}. Reading, writing (temp file,
fsync, rename, fsync the directory) and checking the directory."""
import errno
import json
import os
import stat

from core.definition import autosave_ok
from core.errors import SaveError
from core.text import clean, clean_str, jline, short

SAVE_NAME = "saved.jsonl"
SAVE_FORMAT = 2                           # 2: the header also records the definition ("def")
SAVE_DIR_MODE, SAVE_MODE = 0o700, 0o400


def open_save_dir(path, shown, create, dir_fd=None, fix_mode=False):
    """Open a save directory. Its last part must not be a symbolic link; it must be ours and not writable by
    group or others (fix_mode: make it 0700 instead; for DIR/save, which agentd owns). create: make it if
    missing, owner only (its parent must exist). Raises SaveError."""
    if create:
        try:
            os.mkdir(path, SAVE_DIR_MODE, dir_fd=dir_fd)
        except FileExistsError:
            pass
        except FileNotFoundError:
            raise SaveError("cannot make %s: its parent directory does not exist" % shown)
        except OSError as e:
            raise SaveError("cannot make %s: %s" % (shown, e.strerror or e))
    try:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dir_fd)
    except FileNotFoundError:
        raise SaveError("%s does not exist" % shown)
    except OSError as e:
        try:
            link = stat.S_ISLNK(os.stat(path, dir_fd=dir_fd, follow_symlinks=False).st_mode)
        except OSError:
            link = False
        if link:
            raise SaveError("%s is a symbolic link; give the directory it points to" % shown)
        if e.errno == errno.ENOTDIR:
            raise SaveError("%s is not a directory" % shown)
        raise SaveError("cannot open %s: %s" % (shown, e.strerror or e))
    st = os.fstat(fd)
    problem = None
    if st.st_uid != os.getuid():
        problem = "%s is owned by uid %d, not by you; refusing to use it" % (shown, st.st_uid)
    elif fix_mode and stat.S_IMODE(st.st_mode) != SAVE_DIR_MODE:
        os.fchmod(fd, SAVE_DIR_MODE)
    elif st.st_mode & 0o022:
        problem = "%s is writable by group or others (mode %o); refusing to use it" % (shown, stat.S_IMODE(st.st_mode))
    if problem:
        os.close(fd)
        raise SaveError(problem)
    return fd


def read_save(dir_fd, path):
    """Read saved.jsonl in the open directory dir_fd -> {"records", "turns", "next_id", "autosave", "def",
    "saved_at", "parts", "id": (st_dev, st_ino) of the file read}.
    FileNotFoundError if there is none; SaveError (naming path and line) if it cannot be used."""
    try:
        fd = os.open(SAVE_NAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=dir_fd)
    except FileNotFoundError:
        raise
    except OSError as e:
        if e.errno == errno.ELOOP:
            raise SaveError("%s is a symbolic link; not reading it" % path)
        raise SaveError("cannot open %s: %s" % (path, e.strerror or e))
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise SaveError("%s is not a regular file" % path)
        if st.st_uid != os.getuid():
            raise SaveError("%s is owned by uid %d, not by you; not reading it" % (path, st.st_uid))
        data = f.read()
        ident = (st.st_dev, st.st_ino)
    records, head, ids = [], None, []
    for n, raw in enumerate(data.splitlines(), 1):
        try:
            obj = json.loads(raw.decode("utf-8"))
            if n == 1:
                if isinstance(obj, dict) and obj.get("aos_agent_save") not in (None, SAVE_FORMAT):
                    raise SaveError("%s is a save of format %r (an older agentd); this agentd reads format %d "
                                    "only" % (path, obj.get("aos_agent_save"), SAVE_FORMAT))
                if not isinstance(obj, dict) or obj.get("aos_agent_save") != SAVE_FORMAT:
                    raise ValueError("first line is not a save header of format %d" % SAVE_FORMAT)
                head = obj
                continue
            tid = obj["turn"]
            if not isinstance(tid, int) or not isinstance(obj.get("msg"), dict):
                raise ValueError("not a {turn, at, msg} line")
        except UnicodeDecodeError:
            raise SaveError("cannot read %s line %d (not UTF-8)" % (path, n))
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as e:
            raise SaveError("cannot read %s line %d (%s)" % (path, n, short(e, 120)))
        records.append(clean(obj))
        if not ids or ids[-1] != tid:
            ids.append(tid)
    if head is None:
        raise SaveError("%s is empty" % path)
    nid = head.get("next_id")
    d = head.get("def") if isinstance(head.get("def"), dict) else {}
    autosave = autosave_ok(d.get("autosave"))
    definition = {k: clean_str(d[k]) for k in ("name", "system", "model", "llm_url") if isinstance(d.get(k), str)}
    definition["autosave"] = autosave
    return {"records": records, "turns": len(ids),
            "next_id": max(nid if isinstance(nid, int) else 1, max(ids, default=0) + 1),
            "autosave": autosave, "def": definition, "saved_at": head.get("saved_at"),
            "parts": head.get("parts") if isinstance(head.get("parts"), dict) else {}, "id": ident}


def tmp_name(pid=None):
    """The temp file a save is written to first: .saved.jsonl.PID.tmp (the PID tells whose it is)."""
    return ".%s.%d.tmp" % (SAVE_NAME, os.getpid() if pid is None else pid)


def remove_stale_tmp(fd):
    """Remove temp files of saves that crashed half-way (the real file is intact): .saved.jsonl.PID.tmp of a PID
    that is gone, and .saved.jsonl.tmp (older agentd). One of a live process is left alone. -> names removed."""
    gone = []
    for name in os.listdir(fd):
        mid = name[len(SAVE_NAME) + 2:-4] if name.startswith("." + SAVE_NAME + ".") and name.endswith(".tmp") else None
        if mid is None or not (mid == "" or mid.isdigit()):
            continue
        if mid and int(mid) != os.getpid():
            try:
                os.kill(int(mid), 0)
                continue                                 # its writer is alive (perhaps saving right now)
            except ProcessLookupError:
                pass
            except PermissionError:
                continue
        try:
            os.unlink(name, dir_fd=fd)
            gone.append(name)
        except FileNotFoundError:
            pass
    return gone


def write_save(fd, head, records):
    """Write saved.jsonl into the open directory fd: temp file O_EXCL, write, fsync, 0400, rename, fsync the
    directory. A crash leaves the old file intact. -> bytes written."""
    tmp = tmp_name()
    data = b"".join(jline(r) for r in [head] + records)
    try:
        os.unlink(tmp, dir_fd=fd)
    except FileNotFoundError:
        pass
    wfd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(wfd, view):]
        os.fsync(wfd)
        os.fchmod(wfd, SAVE_MODE)
    finally:
        os.close(wfd)
    os.rename(tmp, SAVE_NAME, src_dir_fd=fd, dst_dir_fd=fd)
    os.fsync(fd)
    return len(data)
