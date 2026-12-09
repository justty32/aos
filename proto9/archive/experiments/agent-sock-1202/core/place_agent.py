"""The work area's agent directory: .aos/agent (or --agent-dir, or .aos/agents/NAME for a second agent in the same
folder). Its `running` (who works here; locked while the agent lives), the links proc -> /proc/PID and
use -> the per-process directory."""
import fcntl
import os
import stat

from core.errors import SetupError
from core.settings import DEFAULT_NAME
from core import flat
from core.text import jline, log

AGENT_DIR = ".aos/agent"                  # in the work area: marker, links, default save place
AGENTS_DIR = ".aos/agents"                # .aos/agents/NAME: for more agents working in the same folder
RUNNING, PROC_LINK, USE_LINK = "running", "proc", "use"
RUNNING_JSON = "running.json"             # the same data as JSON (the optional second form; 12-03)
AGENT_DIR_MODE, RUNNING_MODE = 0o700, 0o600


def safe_name(name):
    """A name as one path component (for .aos/agents/NAME)."""
    s = name.replace("/", "_").replace("\0", "_")
    return s if s not in ("", ".", "..") else DEFAULT_NAME


def proc_start(pid="self"):
    """A process's start time in clock ticks since boot (/proc/PID/stat field 22), or None."""
    try:
        with open("/proc/%s/stat" % pid, "rb") as f:
            return int(f.read().rsplit(b")", 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def claim(a):
    if a.agent_dir_arg is not None:
        if a.agent_dir_arg == "":                # e.g. an unset shell variable: not the work area itself
            raise SetupError("--agent-dir: empty directory name")
        who = lock_agent_dir(a, a.agent_dir_arg)
        if who:
            raise SetupError("%s is taken: %s is working there; stop it first, or give another --agent-dir"
                             % (os.path.join(a.cwd, a.agent_dir_arg), who))
        return
    who = lock_agent_dir(a, AGENT_DIR)
    if not who:
        return
    alt = os.path.join(AGENTS_DIR, safe_name(a.name))
    here = "an agent is already working in %s: %s" % (a.cwd, who)
    if a.ask_user is None:
        raise SetupError("%s. To run another agent in this folder, start it with --agent-dir %s" % (here, alt))
    if not a.ask_user("agentd: %s.\nUse %s/ for this agent instead? [y/N] " % (here, alt)):
        raise SetupError("not started: %s" % here)
    who = lock_agent_dir(a, alt)
    if who:
        raise SetupError("%s is taken too: %s is working there" % (os.path.join(a.cwd, alt), who))


def lock_agent_dir(a, rel):
    """Make (0700 levels) and open the agent directory, lock its `running`. None when taken (then this agent
    owns it), else a description of the live agent that holds it."""
    path = os.path.normpath(os.path.join(a.cwd, rel))
    make_dirs(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as e:
        if os.path.islink(path):
            raise SetupError("%s is a symbolic link; agentd does not follow it (give the directory it points "
                             "to with --agent-dir)" % path)
        raise SetupError("cannot open %s: %s" % (path, e.strerror or e))
    rfd = None
    try:
        st = os.fstat(fd)
        if st.st_uid != os.getuid():
            raise SetupError("%s is owned by uid %d, not by you; refusing to use it" % (path, st.st_uid))
        if st.st_mode & 0o022:
            raise SetupError("%s is writable by group or others (mode %o); refusing to use it"
                             % (path, stat.S_IMODE(st.st_mode)))
        try:                                     # the directory itself too: `running` may be removed (L4)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            who = holder_of(fd)
            os.close(fd)
            return who
        for _ in range(10):
            try:
                rfd = os.open(RUNNING, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                              RUNNING_MODE, dir_fd=fd)
            except OSError as e:
                raise SetupError("cannot open %s/%s: %s; not touching it" % (path, RUNNING, e.strerror or e))
            rst = os.fstat(rfd)
            if not stat.S_ISREG(rst.st_mode) or rst.st_uid != os.getuid():
                raise SetupError("%s/%s is not a regular file of yours; not touching it" % (path, RUNNING))
            try:
                fcntl.flock(rfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                who = holder(rfd)
                os.close(rfd)
                os.close(fd)
                return who
            try:                                 # still the file of that name? (a stopping agent removes it)
                same = os.path.samestat(rst, os.stat(RUNNING, dir_fd=fd, follow_symlinks=False))
            except FileNotFoundError:
                same = False
            if same:
                break
            os.close(rfd)
            rfd = None
        else:
            raise SetupError("%s/%s keeps changing; try again" % (path, RUNNING))
        for link in (PROC_LINK, USE_LINK):
            try:
                if not stat.S_ISLNK(os.stat(link, dir_fd=fd, follow_symlinks=False).st_mode):
                    raise SetupError("%s/%s exists and is not a symbolic link; not touching it" % (path, link))
                if not agentds_link(link, os.readlink(link, dir_fd=fd)):
                    raise SetupError("%s/%s is a link agentd did not make; not touching it" % (path, link))
            except FileNotFoundError:
                pass
        if rst.st_size:                          # nobody holds it: its agent is gone (killed)
            if holder(rfd, None) is None:        # (L1) not what agentd writes: someone else's file
                raise SetupError("%s/%s is not an agentd marker (not the JSON agentd writes); not touching it; "
                                 "give another --agent-dir" % (path, RUNNING))
            log("taking over %s: the agent that wrote %s is gone" % (path, RUNNING))
            for link in (PROC_LINK, USE_LINK):   # (L3) its links go now, not only when this start succeeds
                try:
                    os.unlink(link, dir_fd=fd)
                except FileNotFoundError:
                    pass
            os.ftruncate(rfd, 0)
    except BaseException:
        if rfd is not None:
            os.close(rfd)
        os.close(fd)
        raise
    a.agent_dir, a.agent_fd, a.running_fd, a.running_ino = path, fd, rfd, rst.st_ino
    return None


def holder(fd, unknown="an agent that is still starting (no details yet)"):
    """Who wrote the marker open as fd ("NAME (pid P, since T)"), or unknown when it is not agentd's JSON."""
    try:
        info = flat.parse(os.pread(fd, 65536, 0).decode("utf-8", "replace"))
        return "%s (pid %s, since %s)" % (info["aos_name"], int(info["aos_pid"]), info["aos_started_at"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return unknown


def holder_of(dir_fd):
    """Who holds the locked agent directory dir_fd (its `running`, if that is still there)."""
    try:
        rfd = os.open(RUNNING, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=dir_fd)
    except OSError:
        return "an agent whose %s file is gone" % RUNNING
    try:
        return holder(rfd)
    finally:
        os.close(rfd)


def agentds_link(link, target):
    """Could agentd have made this link? proc -> /proc/PID, use -> an absolute path."""
    if link == PROC_LINK:
        return target.startswith("/proc/") and target[6:].isdigit()
    return os.path.isabs(target)


def make_dirs(path):
    """mkdir -p; every level made here is owner-only (0700); levels that exist are left as they are."""
    missing, p = [], path
    while not os.path.lexists(p):
        missing.append(p)
        p = os.path.dirname(p)
    for m in reversed(missing):
        try:
            os.mkdir(m, AGENT_DIR_MODE)
        except FileExistsError:
            pass
        except OSError as e:
            raise SetupError("cannot make %s: %s" % (m, e.strerror or e))


def publish(a):
    """The marker's content and the links proc -> /proc/PID, use -> the per-process directory (replaced
    atomically, so links left by a killed agent are simply overwritten)."""
    info = {"aos_name": a.name, "aos_pid": os.getpid(), "aos_started_at": a.started_at, "proc_start": proc_start(),
            "proc_dir": a.dir}
    os.ftruncate(a.running_fd, 0)
    os.pwrite(a.running_fd, flat.text(info).encode("utf-8", "surrogateescape"), 0)
    write_running_json(a, info)
    for link, target in ((PROC_LINK, "/proc/%d" % os.getpid()), (USE_LINK, a.dir)):
        tmp = ".%s.new" % link
        try:
            os.unlink(tmp, dir_fd=a.agent_fd)
        except FileNotFoundError:
            pass
        os.symlink(target, tmp, dir_fd=a.agent_fd)
        os.replace(tmp, link, src_dir_fd=a.agent_fd, dst_dir_fd=a.agent_fd)
        a.published[link] = target


def write_running_json(a, info):
    """running.json, replaced atomically; its inode is kept so unpublish removes only ours."""
    tmp = "." + RUNNING_JSON + ".new"
    try:
        os.unlink(tmp, dir_fd=a.agent_fd)
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=a.agent_fd)
    try:
        os.write(fd, jline(info))
        a.running_json_ino = os.fstat(fd).st_ino
    finally:
        os.close(fd)
    os.replace(tmp, RUNNING_JSON, src_dir_fd=a.agent_fd, dst_dir_fd=a.agent_fd)


def unpublish(a):
    """Remove the links this agent made and its marker (only if they are still the ones it made). Never raises."""
    if a.agent_fd is None:
        return
    for link, target in list(a.published.items()):
        try:
            if os.readlink(link, dir_fd=a.agent_fd) == target:
                os.unlink(link, dir_fd=a.agent_fd)
        except OSError:
            pass
    a.published = {}
    ino, a.running_json_ino = getattr(a, "running_json_ino", None), None
    if ino is not None:
        try:
            if os.stat(RUNNING_JSON, dir_fd=a.agent_fd, follow_symlinks=False).st_ino == ino:
                os.unlink(RUNNING_JSON, dir_fd=a.agent_fd)
        except OSError:
            pass
    if a.running_ino is not None:
        try:
            if os.stat(RUNNING, dir_fd=a.agent_fd, follow_symlinks=False).st_ino == a.running_ino:
                os.unlink(RUNNING, dir_fd=a.agent_fd)
        except OSError as e:
            if not isinstance(e, FileNotFoundError):
                log("could not remove %s/%s: %s" % (a.agent_dir, RUNNING, e))
        a.running_ino = None
