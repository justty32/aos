# llmkpart.py: the llm part -- the llm domain of an object X without the proc around it: X/llm/, X/llm/.sock and the words after "llm".
# aos-spec/llm/kernel, and "as-llm" there: whoever carries it (llm-kernel as a stand-alone proc, or an agent through
# agentextllm) owns X/.sock, X/state, the signals and the process; the part owns only its domain. What it needs of the
# carrier is a llmkhost.Host. A call goes: the bad-call check (2; its model picked then), admit (stopping 1, the limit
# table 5 or 1, the before_call hooks 5), a number, the queue (llmkline.wait_turn: not while held, at most "limit" at
# once, the head judged again), then the model (llmksend). Mixins: llmkdom (the words after "llm"), llmkline (the queue,
# drop, move_to, llm limit, the notices' points), llmkhold (hold, go), llmkconf (the list, reading a call), llmksend (the
# model, the ledger), prochook (hooks), llmknmix (the notices); the limit table is llmklimit; constants in llmkbase.
import json, os, threading, time

import aoslib as L
import proclib as P
from llmkbase import EVENTS, LIMIT, KILL_GRACE, Bad
from llmkconf import ConfMixin
from llmkdom import DomMixin
from llmkhold import HoldMixin
from llmklimit import Limits
from llmkline import LineMixin, sending
from llmknmix import NoteMixin
from llmksend import SendMixin
from prochook import HookMixin
import llmkwords as W

TICK = 0.2                     # ours: seconds between two ticks of the part (tick_loop)
NOT_FOR_MODELS = ('AOS_PROC_SELF', 'AOS_KERNEL', 'AOS_OBJ', 'AOS_OP')     # the carrier's own; not given to the models it runs


class LLMPart(NoteMixin, DomMixin, LineMixin, HoldMixin, ConfMixin, SendMixin, HookMixin):
    """The llm domain of X. Life: open() (hooks and the model list; '' or why not), up() (status, the log line, the tick),
    serve() when the carrier wants X/llm/.sock served by the part, dom() for every "llm ..." call; stop() (waiting and new
    calls answer stopping), wait_done() (the ones in flight finish), close() (status goes, X/llm/.sock goes)."""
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
        self.q = []                  # the calls in the queue: dicts (llmkline: n, state, t, sent, model, frm, size, msgs, cancel, why, end)
        self.n = 0                   # the last call number given (from 1 at each start of the part)
        self.hold, self.limits, self.started = None, None, None
        self.children = set()
        self.ledger_lock = threading.Lock()
        self.table_lk = threading.Lock()     # the limit table's readings told in the order they were made (llmkline)
        self.hook_setup('llm', EVENTS, os.path.join(self.dir, 'hooks.json'), 'llm kernel',   # X/llm/hooks.json
                        flags={'--content': 'content'})      # "A hook that reads the content" in aos-spec/llm/kernel/hook
        self.llm_status = None       # what X/llm/status holds now (idle|busy|stopping); 'ended' once it is taken away
        self.srv, self.ticker = None, None

    def log(self, msg):
        self.host.log(msg)

    def base_env(self):
        """The env the models it runs start from: the process's, without the carrier's AOS_PROC_SELF, AOS_KERNEL, AOS_OBJ,
        AOS_OP (a stand-alone L took them out at its start already)."""
        return {k: v for k, v in os.environ.items() if k not in NOT_FOR_MODELS}

    # ----- start and stop ("When the llm kernel stops" in aos-spec/llm/kernel; "as-llm" there) -----
    def open(self, strict=False):
        """Each start of the part (the proc's start, or each ext add llm): the hooks, the model list (llmkconf.load), the
        limit table, the hold (X/llm/hold.json, kept across starts). -> '' or why the list cannot be used (strict:
        nothing is read in then; else it starts with no models)."""
        self.hooks_load()
        why = self.load(strict)
        if why:
            return why
        self.started = time.time()
        self.limits = Limits(self.dir, self.running_count, started=self.started, models=set(self.models))
        self.hold_load(self.started)
        return ''

    def up(self, how=''):
        """It answers from now on: X/llm/status, the "up:" log line, the tick."""
        with self.cv:
            if self.ticker is not None:
                return
            self.ticker = threading.Thread(target=self.tick_loop, daemon=True)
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
        for p in list(self.children):
            L.killpg(p)

    def close(self, wait=2):
        """Ended: X/llm/status goes, as an agent takes X/agent/status away -- the one who wrote a domain's status file takes
        it away; one left by a kill -9 stays. X/llm/.sock goes when the part served it (the replies in flight get wait s)."""
        self.hook_tell(self.on_stop)
        with self.cv:
            self.llm_status = 'ended'
        try:
            os.unlink(os.path.join(self.dir, 'status'))
        except OSError:
            pass
        self.end.set()
        srv, self.srv = self.srv, None
        if srv is not None:
            L.stop_serving_all([srv], wait)

    # ----- the queue and one call -----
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

    def call(self, argv, stdin, out):
        t0 = time.time()
        try:
            preset, models, merged, frm = self.resolve_call(argv)
            raw = stdin.read()
            try:
                req = json.loads(raw)
            except ValueError:
                raise Bad('stdin is not JSON (it is {"system", "history", "tools"})')
            if not isinstance(req, dict):
                raise Bad('stdin is not a JSON object (it is {"system", "history", "tools"})')
            size = len(raw) if isinstance(raw, bytes) else len(raw.encode('utf-8', 'surrogateescape'))
            model = self.pick(models, merged, frm, size)      # of a preset's list, the first a limit lets through
            if 'image' not in self.models[model]['media']:      # only "history" is looked at: a round's pictures are in it too
                for n, e in enumerate(req.get('history') or [], 1):
                    if isinstance(e, dict) and e.get('media'):
                        raise Bad(f'model "{model}" does not accept images (history message {n})')
            msgs = self.openai_msgs(self.models[model], req)     # L asks it itself: an image that cannot go is a bad call
        except Bad as e:
            return P.reply(out, 2, self.fail_text(str(e)))      # "Ledger" in aos-spec/llm/kernel/tokens: a bad call is not in the ledger
        row = {'from': frm, 'preset': preset, 'model': model, 'size': size}
        no = self.admit(row, merged, raw, req)
        if no is not None:           # turned away before the queue: one ledger line with its rc, in in/out null
            self.book(row, t0, None, no[0])
            return P.reply(out, no[0], no[1])
        hist = req.get('history')
        with self.cv:                # "Call numbers" in aos-spec/llm/kernel/queue
            self.n += 1
            e = {'n': self.n, 'state': 'waiting', 't': t0, 'sent': None, 'model': model, 'frm': frm, 'size': size,
                 'msgs': len(hist) if isinstance(hist, list) else 0, 'cancel': threading.Event(), 'why': None, 'end': None}
            self.q.append(e)
        self.update_state()
        self.hook_tell(self.on_queue_change)
        end = [None, 'hup', '']      # rc, how, text: for on_call_end
        try:
            got = self.wait_turn(e, out)
            if got == 'hup':         # "Queue" in aos-spec/llm/kernel: the caller left while it waited: out of the queue; rc null ("Ledger")
                self.book(row, t0, None, None)
                return 0
            if got == 'stopping':
                end[:] = 1, 'stopping', self.fail_text('stopping')
                self.book(row, t0, None, 1)
                return P.reply(out, 1, end[2])
            if got == 'end':         # dropped while waiting, or a limit refused it at the head (llmkline)
                end[:] = e['end'][0], e['why'], e['end'][1]
                self.book(row, t0, None, end[0])
                return P.reply(out, end[0], end[2])
            self.hook_tell(self.on_queue_change)
            watch = threading.Thread(target=self.watch_hup, args=(e, out), daemon=True)
            watch.start()
            rc, text = self.send(self.models[model], merged, raw, req, e['cancel'], msgs, e)
            with self.cv:            # its answer is in hand: a drop from now on comes too late ("drop" in .../queue)
                how = (e['why'] or 'answered') if e['cancel'].is_set() else 'answered'
                if how == 'answered':
                    e['state'] = 'done'
            e['cancel'].set()        # ends the watch
            if how == 'hup':
                self.book(row, t0, None, None)
                return 0
            if how in ('kill', 'drop'):     # "When the llm kernel stops": cut on kernel kill: "stopping", 1; dropped: 5
                end[:] = (1, how, self.fail_text('stopping')) if how == 'kill' else (e['end'][0], how, e['end'][1])
                self.book(row, t0, None, end[0])
                return P.reply(out, end[0], end[2])
            end[:] = rc, how, text
            u = None
            if rc == 0:
                try:
                    u = json.loads(text).get('usage')
                except (ValueError, AttributeError):
                    u = None
            self.book(row, t0, u, rc)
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

    def book(self, row, t0, usage, rc):
        """One ledger line (llmksend.ledger); the notices hear whether it could be written (the error goes on as before)."""
        try:
            self.ledger(row, t0, usage, rc)
        except OSError:
            self.hook_tell(self.on_ledger, False)
            raise
        self.hook_tell(self.on_ledger, True)

    def admit(self, row, merged, raw, req=None):
        """The one place a call that is not wrong is let in or turned away, in this order: stopping ("When the llm kernel
        stops": 1), the limit table ("When the llm kernel judges" in aos-spec/llm/kernel/impl: refused 5, broken 1), the
        before_call hooks ("Blocked" in aos-spec/llm/kernel/hook: 5; a --content hook gets req too). -> None (into the
        queue) or (rc, text): not queued, one ledger line with that rc. row: from, preset, model, size (stdin bytes);
        merged: its flags; raw: its stdin; req: it read as JSON. A hold does not change any of this."""
        if self.is_stopping():
            return 1, self.fail_text('stopping')
        if self.limits is not None:
            with self.cv:       # numbered as it is made, as the head's are (llmkline.tell_table)
                v = self.limits.judge(row['model'], row['from'], row['size'])
                read = self.table_read(v)
            for w in v.warns:
                self.log(w)
            self.tell_table(read)
            if v.action == 'refuse':      # "Blocked by a limit" in aos-spec/impl/std/limit: one log line each
                self.log(f'refused a call from {W.clean(row["from"])} (model {row["model"]}): {v.line}')
            if v.action in ('refuse', 'broken'):
                return v.rc, self.fail_text(v.line)
        blocked = self.gate('before_call', {'llm': self.root, 'from': row['from'], 'preset': row['preset'],
                                            'model': row['model'], 'args': merged}, more={'content': req})
        if blocked:
            return 5, self.fail_text(f'blocked by before_call hook {blocked[0]}: {blocked[1]}')
        return None

    def watch_hup(self, e, out):
        while not e['cancel'].wait(0.1):
            if P.hung_up(out):      # "Queue": the caller left: the model's side is cut too
                with self.cv:
                    if not e['cancel'].is_set():
                        e['why'] = 'hup'
                        e['cancel'].set()
