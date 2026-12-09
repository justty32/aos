"""The agent: the object that holds the pieces together. It does little itself: start-up order, the state
snapshot, closing. Parts reach the pieces as agent.conv, agent.settings, agent.loop, agent.bus, agent.reg."""
import os
import stat

from core import install, parts as parts_loader, place_agent, place_fixed, place_proc
from core.conv import Conv
from core.dispatch import Pipes
from core.errors import SetupError
from core.events import Bus
from core.fifo import make_fifos
from core.life import Life
from core.loop import Loop
from core.place_proc import DIR_MODE, DIR_OPEN_MODE, MARKER, MARKER_TEXT
from core.registry import Registry
from core.server import CONN_IDLE_S, Server
from core.settings import DEFAULT_NAME, DEFAULT_SYSTEM, FIELDS, Settings, shown_url
from core.store import Store
from core.text import log, now


class Agent:
    def __init__(self, directory, brain, system=None, name=None, shell_timeout=60.0, output_cap=65536,
                 autosave=None, conn_idle=CONN_IDLE_S, save_dir=None, load=None, cwd=None, definition=None,
                 agent_dir=None, model=None, llm_url=None, make_brain=None, ask_user=None, api_key=None,
                 parts_dir=None, extra_parts=()):
        """directory: the per-process directory; None = $XDG_RUNTIME_DIR/aos/proc/PID (removed on a clean stop).
        system, name, model, llm_url, autosave: command-line settings; definition: the --def settings (then no
        automatic load). Each setting: these > definition > the save read at start > environment > built-in.
        brain: a brain, or None to make one with make_brain(settings) once the settings are known (and again
        when model, llm_url or the key change). agent_dir: the work area's directory for this agent
        (None = CWD/.aos/agent). ask_user(question) -> bool: asked whether to use .aos/agents/NAME when another
        agent works here (None = refuse instead). save_dir: the default save directory (None = the agent_dir).
        load: None = read the default save directory's save if there is one (unless definition); False = start
        empty; a path = read that directory's save (it must have one). cwd: the work area (default: the current
        directory). parts_dir, extra_parts: where the parts come from (tests)."""
        self.cwd = os.path.abspath(cwd or os.getcwd())
        self.dir_arg = directory
        self.dir = os.path.abspath(directory) if directory is not None else None
        self.brain, self.make_brain, self.ask_user = brain, make_brain, ask_user
        self.definition = definition
        self.load_arg = False if load is None and definition is not None else load
        self.opts = {"shell_timeout": shell_timeout, "output_cap": output_cap}   # for the parts
        self.settings = Settings(
            option={"system": system, "name": name, "model": model, "llm_url": llm_url, "autosave": autosave},
            definition=definition, api_key=api_key,
            builtin={"name": os.path.basename(self.dir) if self.dir else DEFAULT_NAME, "system": DEFAULT_SYSTEM})
        self.settings.watch(self._settings_changed)
        self.agent_dir_arg = agent_dir
        self.agent_dir = self.agent_fd = self.running_fd = self.running_ino = self.base_fd = None
        self.published = {}          # link name -> target, for the links this agent made
        self.started_at = now()
        self.dir_fd = self.sock = self.sock_ino = self.dir_mode0 = None
        self.proc_touched = False    # the per-process directory was changed by this start (so undo that on failure)
        self.dir_read_only = None    # False when chmod did not take effect (some filesystems ignore it)
        self.bus, self.reg, self.pipes = Bus(), Registry(), Pipes()
        self.conv = Conv(on_change=self._conv_changed)
        self.loop, self.store, self.life = Loop(self), Store(self, save_dir), Life(self)
        self.server = Server(self, conn_idle)
        self.parts = parts_loader.load(self, parts_dir, extra_parts)
        self.fifos = make_fifos(self)

    @property
    def name(self):
        return self.settings.get("name")

    @property
    def system(self):
        return self.settings.get("system")

    # ---- start (synchronous, before serving): the only time besides stopping that the directories change
    def setup(self):
        """Take the work area's agent directory (its marker `running`, locked), read the save the start-up rules
        choose, settle the settings and the brain, set up the per-process directory, then write the marker's
        content and the links proc and use. On any failure what was done so far is undone."""
        try:
            place_agent.claim(self)
            self.store.open()
            got = self.store.read_start(self.load_arg, self.definition)
            self._configure(got)
            self._setup_proc_dir()
            if got is not None:
                unknown = self.store.take(got[0], got[1])
                log("loaded %d turns (%d messages) from %s" % (self.conv.count, len(self.conv.records), got[2]))
                if unknown:
                    log("skipped saved state of parts that are not here: %s" % ", ".join(sorted(unknown)))
            place_agent.publish(self)
        except BaseException:
            self._undo_start()
            raise

    def _configure(self, got):
        self.settings.use_save(got[0]["def"] if got else {})
        log("settings: " + ", ".join("%s from %s" % (k, self.settings.came(k)) for k in FIELDS
                                     if self.settings.came(k))
            + ("" if self.settings.came("llm_url") in (None, "option", "environment")   # say where it goes
               else "; llm_url is %s" % shown_url(self.settings.get("llm_url"))))
        if self.brain is None:
            self.brain = self.make_brain(self.settings)

    def _settings_changed(self, names):
        if set(names) & set(FIELDS):          # they go into the save (review 4, M3)
            self.store.mark_dirty()
        if self.make_brain is not None and self.brain is not None and set(names) & {"model", "llm_url", "api_key"}:
            try:
                self.brain = self.make_brain(self.settings)
            except SetupError as e:
                raise ValueError(str(e))

    def _conv_changed(self, who):
        self.store.mark_dirty()
        self.bus.emit_soon("conv_changed", {"who": who})

    def _setup_proc_dir(self):
        if self.dir_arg is None:
            place_proc.make_proc_dir(self)
            fresh, self.dir_mode0 = True, DIR_MODE
        else:
            fresh = place_fixed.open_fixed_dir(self)
        if self.store.dir_arg is not None and os.path.samestat(os.fstat(self.store.fd), os.fstat(self.dir_fd)):
            raise SetupError("--save-dir: %s cannot be the agent's directory itself (it is not writable)" % self.dir)
        self.proc_touched = True
        os.fchmod(self.dir_fd, DIR_OPEN_MODE)                       # writable only while setting up
        if fresh:                                                   # first thing: mark the directory as ours
            os.mkdir(".aos", DIR_OPEN_MODE, dir_fd=self.dir_fd)
            install.put_file(self, MARKER, MARKER_TEXT, install.DECL_MODE)
        install.setup_inside(self)
        os.fchmod(self.dir_fd, DIR_MODE)
        self.dir_read_only = not stat.S_IMODE(os.fstat(self.dir_fd).st_mode) & 0o222
        if not self.dir_read_only:
            log("warning: %s is still writable after chmod %o (the filesystem ignores chmod?); running anyway, "
                "but writing to say.in while the agent is down will make a plain file" % (self.dir, DIR_MODE))

    def _undo_start(self):
        place_agent.unpublish(self)
        place_proc.teardown_proc_dir(self, mode=self.dir_mode0 if self.dir_mode0 is not None else DIR_MODE)
        self.close_fds()

    def abandon(self):
        """Undo a finished setup without serving: remove the links, the marker, sock and pipes (the default
        per-process directory entirely; a --dir one is left 0500), unlock."""
        place_agent.unpublish(self)
        place_proc.teardown_proc_dir(self)
        self.close_fds()

    def close_fds(self):
        for obj, attr in ((self.store, "fd"), (self, "dir_fd"), (self, "running_fd"), (self, "agent_fd"),
                          (self, "base_fd")):
            fd = getattr(obj, attr)
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
                setattr(obj, attr, None)

    # ---- serving
    async def serve(self):
        await self.life.serve()

    def begin_stop(self, reason):
        return self.life.begin_stop(reason)

    def snapshot(self):
        """ctl state: core's fields, then every field the parts registered."""
        lp, conv = self.loop, self.conv
        out = {"ok": True, "status": "ok", "aos_name": self.name, "aos_pid": os.getpid(), "stage": lp.stage, "tool": lp.tool,
               "current": lp.current.id if lp.current else None, "since": lp.since, "queue": len(lp.queue),
               "waiting": sum(1 for j in lp.jobs() if j.watchers), "rounds": lp.rounds, "paused": lp.paused,
               "turns": conv.count, "failed_turns": lp.failed_turns, "messages": len(conv.records), "cwd": self.cwd,
               "agent_dir": self.agent_dir, "proc_dir": self.dir, **self.store.state(), "next_id": lp.next_id,
               "aos_started_at": self.started_at, "dir_read_only": self.dir_read_only,
               "pipes": self.pipes.state(self.fifos),
               "brain": self.brain.describe() if hasattr(self.brain, "describe") else None}
        if isinstance(out["brain"], dict):       # whether the next call carries the key (never the key)
            out["brain"] = {**out["brain"], "api_key": self.settings.key_state()}
        for field, fn in self.reg.state_fields().items():
            try:
                out[field] = fn()
            except Exception as e:
                log("state field %s: %r" % (field, e))
                out[field] = None
        return out
