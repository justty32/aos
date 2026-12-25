# llmkpart.py: the llm part -- the llm domain of an object X without the proc around it: X/llm/, X/llm/.sock and the words after "llm".
# aos-spec/llm/kernel, and "as-llm" there: whoever carries it (llm-kernel as a stand-alone proc, or an agent through
# agentextllm) owns X/.sock, X/state, the signals and the process; the part owns only its domain. What it needs of the
# carrier is a llmkhost.Host. A call goes: the bad-call check (2), admit (llmkpick: stopping 1, the limit table 5 or 1
# with its model chosen, 2 if that one does not take it, the before_call hooks 5), a number, the queue
# (llmkline.wait_turn: not while held, at most "limit" at once, the head judged again, its model chosen again and a new
# one shown to the before_call hooks, the call standing aside meanwhile), then the
# model (llmksend). Mixins: llmkdom (the words after "llm"), llmkline (the queue, drop, move_to, llm limit, the notices'
# points), llmkhold (hold, go), llmkconf (the list, reading a call), llmkreload (the list read again), llmkpick (the model,
# admit), llmksend (the model's side, the ledger), prochook (hooks), llmknmix (the notices); the limit table is
# llmklimit; constants in llmkbase. X/llm/door/.sock, for procs shut in a box, is llmkdoor's.
import json, os, secrets, threading, time
from contextlib import nullcontext

import aos_lib as L
import llmkbody
import llmktell
import oailib as O
import proclib as P
from llmkbase import EVENTS, LIMIT, KILL_GRACE, Bad, caller
from llmkconf import ConfMixin
from llmkdom import DomMixin
from llmkdoor import DoorMixin, check_effort, clean, raw_of
from llmkhold import HoldMixin
from llmklimit import Limits
from llmkline import LineMixin, sending
from llmknmix import NoteMixin
from llmkpick import PickMixin
from llmkreload import ReloadMixin
from llmksend import SendMixin
from prochook import HookMixin

TICK = 0.2                     # ours: seconds between two ticks of the part (tick_loop)
NOT_FOR_MODELS = ('AOS_PROC_SELF', 'AOS_KERNEL', 'AOS_OBJ', 'AOS_OP')     # the carrier's own; not given to the models it runs


class LLMPart(NoteMixin, DomMixin, LineMixin, HoldMixin, ConfMixin, ReloadMixin, PickMixin, SendMixin, HookMixin, DoorMixin):
    """The llm domain of X. Life: open() (hooks and the model list; '' or why not), up() (status, the log line, the tick),
    serve() when the carrier wants X/llm/.sock served by the part (up() opens the door), dom() for every "llm ..." call; stop() (waiting and new
    calls answer stopping), wait_done() (the ones in flight finish), close() (status, X/llm/.sock, door/.sock go)."""
    DOMAIN = 'llm'

    def __init__(self, host, src):
        self.host, self.src = host, src
        self.root = host.root
        self.dir = os.path.join(self.root, self.DOMAIN)
        os.makedirs(self.dir, exist_ok=True)
        self.cv = threading.Condition(threading.RLock())
        self.stopping = self.killed = False
        self.end = threading.Event()     # close() was called: the part is over (prochook's hook_loop ends on it)
        self.models, self.presets, self.limit = {}, {}, LIMIT
        self.keys = {}               # model name -> its key (only in this process's memory)
        self.reload_lk = threading.Lock()     # one llm reload at a time
        self.q = []                  # the calls in the queue: dicts (llmkline: n, state, t, sent, model, models, frm, ...)
        self.n = 0                   # the last call number given (from 1 at each start of the part)
        self.use_epoch = secrets.token_hex(4)      # of the kernel.use lines (llmkstat): the numbers start anew with it
        self.hold, self.limits, self.started = None, None, None
        self.children = set()
        self.ledger_lock = threading.Lock()
        self.room = llmkbody.Held()      # what all calls hold together ("All calls together" in .../impl/call)
        self.table_lk = threading.Lock()     # the limit table's readings told in the order they were made (llmkline)
        self.hook_setup('llm', EVENTS, os.path.join(self.dir, 'hooks.json'), 'llm kernel',   # X/llm/hooks.json
                        flags={'--content': 'content'})      # "A hook that reads the content" in aos-spec/llm/kernel/hook
        self.llm_status = None       # what X/llm/status holds now (idle|busy|stopping); 'ended' once it is taken away
        self.srv, self.door_srv, self.ticker = None, None, None

    def log(self, msg):
        self.host.log(msg)

    def base_env(self):
        """The env the models it runs start from: the process's, without the carrier's AOS_PROC_SELF, AOS_KERNEL, AOS_OBJ,
        AOS_OP (a stand-alone L took them out at its start already)."""
        env = {k: os.environ.get(k) for k in list(os.environ) if k not in NOT_FOR_MODELS}
        return {k: v for k, v in env.items() if v is not None}      # llm reload may take a key out of the env meanwhile

    # ----- start and stop ("When the llm kernel stops" in aos-spec/llm/kernel; "as-llm" there) -----
    def open(self, strict=False):
        """Each start of the part (the proc's start, or each ext add llm): the hooks, the model list (llmkconf.load), the
        limit table, the hold (X/llm/hold.json, kept across starts); outbox.json there and not readable: prochook.Unreadable. -> '' or why the list cannot be used (strict:
        nothing is read in then; else it starts with no models)."""
        self.hooks_load()
        llmktell.read(os.path.join(self.dir, 'outbox.json'))      # there and not readable: Unreadable, no start (the file left as it is)
        why = self.load(strict)
        if why:
            return why
        self.started = time.time()
        self.limits = Limits(self.dir, self.running_count, started=self.started, models=set(self.models),
                             unbooked=self.unbooked_count)
        self.hold_load(self.started)
        return ''

    def up(self, how=''):
        """It answers from now on: X/llm/status, the "up:" log line, the tick."""
        with self.cv:
            if self.ticker is not None:
                return
            self.ticker = threading.Thread(target=self.tick_loop, daemon=True)
        self.door_open()
        self.update_state()
        self.log(f'up: {self.root} ({how}src {self.src}{self.conf_note()}; {len(self.models)} models, '
                 f'{len(self.presets)} presets, at most {self.limit} at once)')
        self.ticker.start()
        self.hook_tell(self.on_start)

    def serve(self):
        """X/llm/.sock (the words after "llm"), once -> the server. A stand-alone L serves it in proclib instead."""
        with self.cv:
            if self.srv is None:
                self.srv = L.serve(os.path.join(self.dir, '.sock'), self.dom, self.DOMAIN)
            return self.srv

    def tick_loop(self):
        """Every TICK s until close(): X stopping stops the part too; then tick()."""
        while not self.end.wait(TICK):
            if self.host.stopping() and not self.stopping:
                self.stop()
            self.tick()

    def tick(self):
        """What time brings, once a TICK while the part is up: a timed hold ends."""
        self.hold_tick(time.time())

    def is_stopping(self):
        return self.stopping or self.host.stopping()

    def stop(self, kill=False):
        """X stops, or ext rm llm: the waiting and new calls answer "stopping" (1), the ones in flight finish (wait_done).
        kill (SIGTERM, the kernel's kill): the ones in flight get KILL_GRACE s, then they are cut. -> True the first time."""
        with self.cv:
            first = not self.stopping
            self.stopping = True
            if kill:
                self.killed = True
            self.cv.notify_all()        # the waiting ones answer "stopping"
            killed = self.killed
        self.update_state()
        if killed:
            threading.Thread(target=self.cut_later, daemon=True).start()
        return first

    def cut_later(self):
        """On kernel kill ("When the llm kernel stops" in aos-spec/llm/kernel) the ones in flight get KILL_GRACE s; then the model's side is cut, they answer stopping."""
        end = time.time() + KILL_GRACE
        with self.cv:
            while any(e['state'] == 'running' for e in self.q) and time.time() < end:
                self.cv.wait(0.1)
            for e in self.q:
                if e['state'] == 'running' and not e['cancel'].is_set():
                    e['why'] = 'kill'
                    e['cancel'].set()

    def in_flight(self):
        """How many calls are being sent now (the waiting ones answer stopping once it stops)."""
        with self.cv:
            return sum(1 for e in self.q if sending(e))

    def wait_done(self):
        with self.cv:
            while self.q:
                self.cv.wait(0.1)
        self.hook_drain()                # let the notify hooks run out (at most 2 s), then end what still runs
        self.hook_seal()                 # no hook starts from now on; one being spawned is in self.children first
        for p in list(self.children):
            L.killpg(p)

    def close(self, wait=2):
        """Ended: X/llm/status goes, as an agent takes X/agent/status away -- the one who wrote a domain's status file takes
        it away; one left by a kill -9 stays. X/llm/.sock goes when the part served it, and the door's .sock (the replies in flight get wait s)."""
        self.hook_tell(self.on_stop)
        with self.cv:
            self.llm_status = 'ended'
        try:
            os.unlink(os.path.join(self.dir, 'status'))
        except OSError:
            pass
        self.end.set()
        srvs = [s for s in (self.srv, self.door_srv) if s is not None]
        self.srv = self.door_srv = None
        L.stop_serving_all(srvs, wait)

    # ----- the queue and one call -----
    def unbooked_count(self, model=None, who=None):
        """For llmklimit: the calls being sent whose ledger line is not written yet (as running_count; "booked": book)."""
        with self.cv:
            return sum(1 for x in self.q if sending(x) and not x.get('booked') and (model is None or x['model'] == model)
                       and (who is None or x['frm'] == who))

    def status_now(self):
        with self.cv:
            return 'stopping' if self.stopping else 'busy' if self.q else 'idle'

    def update_state(self):
        """idle / busy / stopping ("llm status" in aos-spec/llm/kernel) go in X/llm/status (written when it changes, as X/llm/models is
        written); X/state is the carrier's (the object's), not the part's."""
        with self.cv:
            s = self.status_now()
            if s != self.llm_status and self.llm_status != 'ended':
                self.llm_status = s
                P.write_file(os.path.join(self.dir, 'status'), s + '\n')

    def call(self, argv, stdin, out, door=None):
        """One llm call (call1); what it holds is counted in self.room until it ends, however it ends. door: None = not through
        the door; '' = through it from no box; else the name of the caller's box (llmkdoor.box_of)."""
        t0, row = time.time(), {}
        share = self.room.share(lambda: 'stopping' if self.is_stopping() else 'hup' if P.hung_up(out) else '')
        try:
            return self.call1(argv, stdin, out, share, t0, row, door)
        except llmkbody.NoRoom as e:
            return self.no_room(e.how, dict(row, size=share.came), t0, share, out)
        finally:
            share.free()

    def no_room(self, how, row, t0, share, out):
        """A call that found no room among all calls together: nothing was sent, one ledger line. how: NoRoom's."""
        rc = None if how == 'hup' else 1
        self.book(row, t0, None, rc, sent=False)
        if rc is None:
            return 0
        if how == 'stopping':
            return P.reply(out, 1, self.fail_text('stopping'))
        self.log(f'refused a call: no room ({share.came} bytes of its stdin came; all calls together at most {share.held.most})')
        return P.reply(out, 1, self.fail_text(f'the calls L holds now are too large together (over {share.held.most} bytes): '
                                              'nothing was sent, try again later'))

    def call1(self, argv, stdin, out, share, t0, row, door=None):
        """The call itself. row: filled as it is learnt, for no_room's ledger line."""
        try:
            with self.cv:       # the call belongs to the list it came in under: its records and keys, taken at once
                preset, models, merged, frm = self.resolve_call(argv)
                recs = {m: dict(self.models[m], key=self.keys.get(m)) for m in models}      # holds keys: never kept or shown
            if door is not None:
                check_effort(self.parse(argv)[2].get('effort'))
                frm = door or frm      # a box's name wins over --from
            row.update({'from': frm, 'preset': preset, 'model': models[0]})
            raw = llmkbody.read(stdin, share=share)
            try:
                req = json.loads(raw)
            except (ValueError, RecursionError):      # RecursionError: nested too deep
                raise Bad('stdin is not JSON (it is {"system", "history", "tools"})')
            if not isinstance(req, dict):
                raise Bad('stdin is not a JSON object (it is {"system", "history", "tools"})')
            if not isinstance(req.get('tools') or [], list) or not all(isinstance(t, dict) for t in req.get('tools') or []):
                raise Bad('stdin "tools" must be a list of tool definitions (objects)')      # as a direct llm (oaicli)
            why = O.shape_why(req)
            if why:
                raise Bad(why)
            size = len(raw) if isinstance(raw, bytes) else len(raw.encode('utf-8', 'surrogateescape'))      # as it came
            if door is not None:      # from here on the hooks, the queue and the model see only what passed
                req = clean(req, door)
                raw = raw_of(req)
            frm = caller(req, frm)       # --from, else "agent" in stdin, else '-' ("llm call --from" in aos-spec/llm/kernel)
            row['from'] = frm
            share.start()        # the pictures have a time of their own to find room
            fit, why = self.fits(recs, merged, req, share)       # L asks it itself: an image that cannot go is a bad call
            if not fit:          # none listed takes it: wrong (2) before anything is judged; else the one chosen must (admit)
                raise Bad(why[models[0]])
            row['size'] = size
            no = self.admit(row, models, merged, raw, req, why, out)      # row["model"]: the one chosen
        except Bad as e:
            return P.reply(out, 2, self.fail_text(str(e)))      # "Ledger" in aos-spec/llm/kernel/tokens: a bad call is not in the ledger
        if no is not None:           # turned away before the queue: one ledger line with its rc, in in/out null
            self.book(row, t0, None, no[0], sent=False)
            return 0 if no[0] is None else P.reply(out, no[0], no[1])      # None: hung up while the hooks were asked
        hist = req.get('history')
        with self.cv:                # "Call numbers" in aos-spec/llm/kernel/queue
            self.n += 1
            e = {'n': self.n, 'state': 'waiting', 't': t0, 'sent': None, 'model': row['model'], 'frm': frm, 'size': size,
                 'models': [m for m in models if m in fit],      # the head may choose again among these (llmkline)
                 'hooked': {row['model']}, 'hooking': None, 'ask': (preset, merged, req), 'warned': row.get('warned', set()),
                 'msgs': len(hist) if isinstance(hist, list) else 0, 'cancel': threading.Event(), 'why': None, 'end': None}
            self.q.append(e)
        self.update_state()
        self.hook_tell(self.on_queue_change)
        end = [None, 'hup', '']      # rc, how, text: for on_call_end
        try:
            got = self.wait_turn(e, out)
            row['model'] = model = e['model']     # chosen at the head ("A preset with a list of models")
            if got == 'hup':         # "Queue" in aos-spec/llm/kernel: the caller left while it waited: out of the queue; rc null ("Ledger")
                self.book(row, t0, None, None, sent=False)
                return 0
            if got == 'stopping':
                end[:] = 1, 'stopping', self.fail_text('stopping')
                self.book(row, t0, None, 1, sent=False)
                return P.reply(out, 1, end[2])
            if got == 'end':         # dropped while waiting, or a limit refused it at the head (llmkline)
                end[:] = e['end'][0], e['why'], e['end'][1]
                self.book(row, t0, None, end[0], sent=False)
                return P.reply(out, end[0], end[2])
            self.hook_tell(self.on_queue_change)
            watch = threading.Thread(target=self.watch_hup, args=(e, out), daemon=True)
            watch.start()
            rc, text = self.send(recs[model], merged, raw, req, e['cancel'], fit[model], e)
            with self.cv:            # its answer is in hand: a drop from now on comes too late ("drop" in .../queue)
                how = (e['why'] or 'answered') if e['cancel'].is_set() else 'answered'
                if how == 'answered':
                    e['state'] = 'done'
            e['cancel'].set()        # ends the watch
            if how == 'hup':
                self.book(row, t0, None, None, sent=not e.get('unsent'), e=e)
                return 0
            if how in ('kill', 'drop'):     # "When the llm kernel stops": cut on kernel kill: "stopping", 1; dropped: 5
                end[:] = (1, how, self.fail_text('stopping')) if how == 'kill' else (e['end'][0], how, e['end'][1])
                self.book(row, t0, None, end[0], sent=not e.get('unsent'), e=e)
                return P.reply(out, end[0], end[2])
            end[:] = rc, how, text
            u = None
            if rc == 0:
                try:
                    u = json.loads(text).get('usage')
                except (ValueError, AttributeError, RecursionError):     # too deep to read: no usage, the line still written
                    u = None
            self.book(row, t0, u, rc, sent=not e.get('unsent'), e=e)
            out.write(self.answer_text(text, model if rc == 0 and len(models) > 1 else None))
            return rc
        finally:
            with self.cv:
                if e in self.q:
                    self.q.remove(e)
                self.cv.notify_all()
            self.update_state()
            self.hook_tell(self.on_queue_change)
            self.hook_tell(self.on_call_end, e, *end)

    def book(self, row, t0, usage, rc, sent=True, e=None):
        """One ledger line (llmkledger.ledger; sent False: the call never went to a model); the notices hear whether it could be written
        (the error goes on as before). e: the queue entry of a call that was being sent: the line is written and the entry marked
        "booked" under one hold of self.cv, where the limits are judged, so the call counts once (cv, then ledger_lock)."""
        try:
            with self.cv if e is not None else nullcontext():
                self.ledger(row, t0, usage, rc, sent)
                if e is not None:
                    e['booked'] = True
        except OSError:
            self.hook_tell(self.on_ledger, False)
            raise
        self.hook_tell(self.on_ledger, True)

    def watch_hup(self, e, out):
        while not e['cancel'].wait(0.1):
            if P.hung_up(out):      # "Queue": the caller left: the model's side is cut too
                with self.cv:
                    if not e['cancel'].is_set():
                        e['why'] = 'hup'
                        e['cancel'].set()
