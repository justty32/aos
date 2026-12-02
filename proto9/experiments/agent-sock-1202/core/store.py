"""The default save directory and what is saved: open it at start, read the save the start-up rules choose,
save and read later (for the ctl_save part), and the counters ctl state shows (dirty, saves, ...)."""
import os

from core import savefile
from core.errors import SaveError, SetupError
from core.savefile import SAVE_FORMAT, SAVE_NAME
from core.text import log, now


class Store:
    def __init__(self, agent, save_dir=None):
        self.agent = agent
        self.dir_arg = save_dir
        self.dir = self.fd = None    # the default save directory (absolute) and its open fd
        self.dirty, self.saved_at, self.last_save = False, None, None
        self.saves = self.save_errors = 0

    # ---- paths
    def resolve(self, path):
        """A directory given to save, load, --save-dir or --load: relative ones are taken from the agent's cwd."""
        if not isinstance(path, str) or not path or "\0" in path:
            raise SaveError("a directory name must be a non-empty string without NUL characters")
        return path if os.path.isabs(path) else os.path.join(self.agent.cwd, path)

    def shown(self, directory, default):
        """The save file's name in replies: the agent directory's one relative to the work area, others absolute."""
        f = os.path.join(directory, SAVE_NAME)
        cwd = self.agent.cwd
        if default and self.dir_arg is None and os.path.commonpath([f, cwd]) == cwd:
            return os.path.relpath(f, cwd)
        return f

    def open_target(self, path, create):
        """(fd, is the default save directory, absolute directory, shown file name) for save/load DIR.
        path None = the default save directory. The caller closes fd unless it is the default one."""
        if path is None:
            return self.fd, True, self.dir, self.shown(self.dir, True)
        d = self.resolve(path)
        fd = savefile.open_save_dir(d, d, create=create)
        if os.path.samestat(os.fstat(fd), os.fstat(self.fd)):    # another name for the default one
            os.close(fd)
            return self.fd, True, self.dir, self.shown(self.dir, True)
        return fd, False, d, self.shown(d, False)

    # ---- start
    def open(self):
        """The default save directory: the agent directory, or --save-dir (made if missing); kept open."""
        if self.dir_arg is None:
            self.dir, self.fd = self.agent.agent_dir, os.dup(self.agent.agent_fd)
            return
        try:
            self.dir = self.resolve(self.dir_arg)
            self.fd = savefile.open_save_dir(self.dir, self.dir, create=True)
        except SaveError as e:
            raise SetupError("--save-dir: %s" % e)

    def read_start(self, load_arg, definition):
        """The save chosen by --load / --no-load / --def / the default save directory -> (read save, is it the
        default one, shown name), or None."""
        tmp = ".%s.tmp" % SAVE_NAME
        try:
            os.unlink(tmp, dir_fd=self.fd)              # a save that crashed half-way; the real file is intact
            log("removed half-written %s" % os.path.join(self.dir, tmp))
        except FileNotFoundError:
            pass
        if load_arg is False:
            if definition is None:
                log("not reading any save (--no-load)")
            elif os.path.lexists(os.path.join(self.dir, SAVE_NAME)):
                log("not reading %s: --def starts a new agent (a save replaces it)" % os.path.join(self.dir, SAVE_NAME))
            return None
        try:
            fd, default, d, shown = self.open_target(load_arg, create=False)
        except SaveError as e:
            raise SetupError("--load: %s" % e)
        try:
            got = savefile.read_save(fd, os.path.join(d, SAVE_NAME))
        except FileNotFoundError:
            if load_arg is None:
                return None
            raise SetupError("--load: there is no save in %s (no %s)" % (d, SAVE_NAME))
        except SaveError as e:
            raise SetupError("%s; move it away to start empty, or start with --no-load (or --def)" % e)
        finally:
            if fd != self.fd:
                os.close(fd)
        return got, default, shown

    # ---- reading and writing
    def read(self, path=None):
        """ctl load: -> (read save, default, shown). Raises FileNotFoundError (message: the directory),
        SaveError, OSError."""
        fd = None
        try:
            fd, default, d, shown = self.open_target(path, create=False)
            try:
                return savefile.read_save(fd, os.path.join(d, SAVE_NAME)), default, shown
            except FileNotFoundError:
                raise FileNotFoundError(d)
        finally:
            if fd is not None and fd != self.fd:
                os.close(fd)

    def take(self, got, default, who=None):
        """Put a read save in place of the conversation in memory. -> names in the save's "parts" that no part
        registered (skipped)."""
        self.agent.conv.take(got["records"], got["turns"], who)
        loop = self.agent.loop
        loop.next_id = max(loop.next_id, got["next_id"])
        if default:
            self.dirty, self.saved_at = False, got["saved_at"]
        else:
            self.dirty = True                            # not in the default save directory yet
        saved, unknown = self.agent.reg.saved_items(), []
        for name, value in got["parts"].items():
            if name not in saved:
                unknown.append(name)
        for name, (dump, load) in saved.items():
            try:
                load(got["parts"].get(name))
            except Exception as e:
                log("part %s could not take its saved state: %r" % (name, e))
        return unknown

    def head(self):
        s = self.agent.settings
        parts = {}
        for name, (dump, load) in self.agent.reg.saved_items().items():
            try:
                v = dump()
                if v is not None:                        # None: nothing to save (load gets None back)
                    parts[name] = v
            except Exception as e:
                log("part %s could not give its state for the save: %r" % (name, e))
        return {"aos_agent_save": SAVE_FORMAT, "saved_at": now(), "next_id": self.agent.loop.next_id,
                "turns": self.agent.conv.count,
                "def": {"name": s.get("name"), "system": s.get("system"), "model": s.get("model"),
                        "llm_url": s.get("llm_url"), "autosave": s.get("autosave")},   # never the API key
                "parts": parts}

    def save(self, path=None):
        """Write the save into the default save directory (path None) or into path. Only a save to the default
        one clears dirty. -> (reply, default). Raises SaveError, OSError."""
        fd, default, d, shown = self.open_target(path, create=True)
        try:
            head = self.head()
            size = savefile.write_save(fd, head, self.agent.conv.records)
        finally:
            if fd != self.fd:
                os.close(fd)
        self.saves += 1
        self.last_save = {"file": shown, "at": head["saved_at"]}
        if default:
            self.dirty, self.saved_at = False, head["saved_at"]
        turns = self.agent.conv.count
        return {"ok": True, "status": "saved", "file": shown, "turns": turns, "bytes": size, "dirty": self.dirty,
                "text": "saved %d turns to %s (%d bytes)%s" % (turns, shown, size, "" if default else
                                                               "; a copy: the default save directory is unchanged")
                }, default

    def mark_dirty(self):
        self.dirty = True

    def state(self):
        return {"save_dir": self.dir, "last_save": self.last_save, "dirty": self.dirty, "saved_at": self.saved_at,
                "saves": self.saves, "save_errors": self.save_errors}
