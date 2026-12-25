# agenttimer.py: the agent's side of its timer proc (aos-spec/agent/timer): TimerLink runs ./timerproc while there is something to time, talks to it in JSON lines, hands "agent timer ..." to it.
import base64, json, os, subprocess, sys, threading, time

import aos_lib as L
import timerlist
from agentbase import TIMERPROC, TIMER_FAILED_START, TIMER_TRIES, TIMER_WAIT, drop_files, log, reply
from agentsave import Unreadable
from timerusage import TIMER_ROW, TIMER_ROWS


class TimerLink:
    """The agent's side of its timer proc (./timerproc X), a child of the agent (its own
    session; not in any kernel), talked to on its stdin and stdout (JSON lines). Started after started ("timer when agent stops and starts"); a
    "X agent timer ..." that comes before it is up waits for it (at most TIMER_WAIT s). When it ends it is started again;
    TIMER_TRIES failed starts in a row (ended before it said it is up, or within TIMER_FAILED_START s) and it is not
    ("When the timer proc crashes": a warning in status, "X agent timer ..." fails). Its stderr is the agent's (X/log, "timer's log").
    With nothing to time none is started: the first call that needs it does ("No timers, no timer proc"), and one that says it is idle is ended.
    When the agent stops, its stdin is closed; when the agent is gone (kill -9), its stdin ends all the same ("When the agent is gone")."""

    def __init__(self, a):
        self.a = a
        self.cv = threading.Condition()
        self.wlock = threading.Lock()
        self.p = None
        self.gen = 0             # one more each time it is started (a reply waited for from an older one never comes)
        self.ready = self.gave_up = self.quit = False
        self.begun = self.want = False      # start() was called; one is to run (something to time, or a call that needs it)
        self.apply = False       # the next one applies the source's timers: at the agent's start and after one that was up crashed, not when a call starts it
        self.asked = 0           # calls handed to the one that runs now
        self.replies, self.k = {}, 0
        self.thread = None

    def start(self):
        with self.cv:
            self.begun = True
            self.want = self.apply = timerlist.holds(self.a.proc) or bool(self.a.src) and timerlist.from_source(self.a.src)
            self.cv.notify_all()
        self.thread = threading.Thread(target=self.supervise, daemon=True)
        self.thread.start()

    def send(self, d):
        with self.wlock:
            p = self.p
            if p is None:
                return False
            try:
                p.stdin.write((json.dumps(d, ensure_ascii=False) + '\n').encode())
                p.stdin.flush()
                return True
            except (OSError, ValueError):
                return False

    def supervise(self):
        fails = 0
        while True:
            with self.cv:
                while not (self.want or self.quit):
                    self.cv.wait()
                if self.quit:
                    return
                src, idle = (self.a.src or '') if self.apply else '', False
            t0 = time.time()
            try:
                p = subprocess.Popen([sys.executable, TIMERPROC, self.a.proc, src], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     start_new_session=True, cwd=self.a.proc)
            except OSError as e:
                p = None
                log(f'the timer proc could not be run: {e}')
            if p is not None:
                with self.cv:
                    if self.quit:
                        p.stdin.close()
                    self.p, self.ready = p, False
                    self.gen += 1
                    self.asked = 0
                self.send({'op': 'cwd', 'cwd': self.a.cwd})
                for line in p.stdout:
                    try:
                        m = json.loads(line)
                    except ValueError:
                        continue
                    if m.get('ready'):
                        with self.cv:
                            self.ready = True
                            self.cv.notify_all()
                    elif 'warn' in m:
                        self.a.warn(str(m['warn']))
                    elif 'unsaved' in m:      # its list cannot be written (null: again it can): a line of status while so
                        self.a.unsaved_timers = m['unsaved']
                        self.a.update_state()
                    elif 'emit' in m:       # "Failure" in aos-spec/agent/timer: timer_failed goes out through emit
                        self.a.emit(str(m['emit']), json.dumps(m.get('data'), ensure_ascii=False).encode())
                    elif 'idle' in m:       # a call it had not answered when it said so: not idle (it says it again later)
                        with self.cv:
                            if self.asked == m['idle'] and not self.quit:
                                self.want = self.ready = self.apply = False
                                idle = True
                        if idle:
                            self.hang_up()
                    elif 'id' in m:
                        with self.cv:
                            self.replies[m['id']] = m
                            self.cv.notify_all()
                rc = p.wait()
            with self.cv:
                was_ready = self.ready
                self.p, self.ready = None, False
                self.cv.notify_all()
                if self.quit:
                    return
                self.apply = not idle and (self.apply or was_ready)
            if idle:
                fails = 0
                log('the timer proc was ended: no timers; the next "agent timer add" starts it again')
                continue
            if p is not None and was_ready and time.time() - t0 >= TIMER_FAILED_START:
                fails = 0
                log(f'the timer proc ended (exit {rc}); starting it again')
                continue
            fails += 1
            if fails >= TIMER_TRIES:      # "When the timer proc crashes" in aos-spec/agent/timer
                with self.cv:
                    self.gave_up = True
                    self.cv.notify_all()
                log(f'the timer proc did not come up {fails} times in a row; not starting it again')
                self.a.warn(f'timer: the timer proc did not come up {fails} times in a row (see its log, "X log", if it keeps one); '
                            '"agent timer ..." fails and no timer is called until the agent is started again')
                return
            log(f'the timer proc did not come up (exit {None if p is None else rc}); starting it again')
            time.sleep(0.2)

    def set_cwd(self, c):
        self.send({'op': 'cwd', 'cwd': c})

    def call(self, argv, stdin):
        """Hand "agent timer <argv>" (and its stdin) to the timer proc; its reply and exit code are ours ("Where timer
        accepts requests" in aos-spec/agent/timer, "Exit codes and frames" in aos-spec/base/req). -> (exit code, text)."""
        end = time.time() + TIMER_WAIT
        look = argv[0] == 'ls' and set(argv[1:]) <= {'-j', '--json'} if argv else False
        with self.cv:
            while not (self.begun or self.quit) and time.time() < end:      # before started was sent: start() has yet to say if there are timers
                self.cv.wait(max(end - time.time(), 0.01))
            if look and self.begun and not (self.want or self.quit or self.a.stopping) and not timerlist.holds(self.a.proc):
                return 0, ''      # no timer proc, no timers
            self.want = True
            self.cv.notify_all()
            while not (self.ready or self.gave_up or self.quit) and time.time() < end:
                self.cv.wait(max(end - time.time(), 0.01))
            if self.quit or self.a.stopping:
                return 1, L.err_text('agent timer: the agent is stopping')
            if self.gave_up:
                return 1, L.err_text(f'agent timer: the timer proc did not come up {TIMER_TRIES} times in a row, so it is '
                                     f'not run any more (see "{self.a.root()} log"); start the agent again to try again')
            if not self.ready:
                return 1, L.err_text(f'agent timer: the timer proc is not up (waited {TIMER_WAIT} s)')
            self.k += 1
            self.asked += 1
            k, gen = self.k, self.gen
        if not self.send({'id': k, 'argv': list(argv), 'stdin': base64.b64encode(stdin or b'').decode()}):
            return 1, L.err_text('agent timer: could not hand the call to the timer proc (it ended)')
        with self.cv:
            while k not in self.replies and self.gen == gen and self.p is not None:
                self.cv.wait(1)
            m = self.replies.pop(k, None)
        if m is None:
            return 1, L.err_text('agent timer: the timer proc ended before it answered (the change may or may not have '
                                 'been made: look with "agent timer ls")')
        return int(m.get('rc', 1)), str(m.get('out', ''))

    def stop(self):
        with self.cv:
            self.quit = True
            self.cv.notify_all()
        self.hang_up()

    def hang_up(self):
        """Close its stdin: it ends."""
        with self.wlock:
            if self.p is not None:
                try:
                    self.p.stdin.close()
                except OSError:
                    pass

    def join(self, t):
        if self.thread is not None:
            self.thread.join(t)


class TimerMixin:
    """agent timer, handed to the timer proc: a mixin of agent.Agent"""

    def timer_init(self):
        """Agent.__init__ (PLUG 'at' init): "Hooking up to agent" in aos-spec/agent/timer: the TimerLink of a running agent (run() sets it).
        A list that is there and cannot be read: Unreadable, the agent does not start and the file is left as it is
        ("Carrying on after a new install" in aos-spec/proc/updatable), as with save.json. A one-shot (no proc) has no list."""
        self.timer = None
        if self.proc is not None:
            try:
                timerlist.read(timerlist.path(self.proc))
            except ValueError as e:
                drop_files(os.path.join(self.proc, 'state'), os.path.join(self.proc, 'agent', 'status'))      # as run does for save.json
                raise Unreadable(str(e)) from None

    def timer_cwd(self, c):
        """cwd set (PLUG 'at' cwd_set): "Due" in aos-spec/agent/timer: a target it runs itself runs in the agent's cwd now."""
        if self.timer is not None:
            self.timer.set_cwd(c)

    def timer_stop(self):
        """ctl stop (PLUG 'at' stopping): "timer when agent stops and starts" in aos-spec/agent/timer: no more times; the calls it runs are ended."""
        if self.timer is not None:
            self.timer.stop()

    def timer_on(self):
        return self.timer is not None

    def h_timer(self, argv, stdin, out):       # "Where timer accepts requests" in aos-spec/agent/timer: handed to the timer proc, its trailer is ours
        if self.timer is None:
            return reply(out, 1, 'agent timer: this agent has no timer proc (a one-shot agent has none)')
        data = stdin.read() if stdin is not None and argv[:1] == ['add'] else b''     # only add keeps a stdin ("timer add" in aos-spec/agent/timer)
        rc, text = self.timer.call(argv, data)
        out.write(text)
        return rc


PLUG = {'name': 'timer', 'mixins': (TimerMixin,),     # this extension's plug (agent_plug.py); run() starts and stops its TimerLink
        'calls': {('agent', 'timer'): 'h_timer'},
        'help': {'rows': {('agent',): ('compact', [TIMER_ROW]), ('agent', 'timer'): (None, TIMER_ROWS)},
                 'here': {('agent', 'timer'): ('timer_on',)}},
        'at': {'init': 'timer_init', 'cwd_set': 'timer_cwd', 'stopping': 'timer_stop'}}
