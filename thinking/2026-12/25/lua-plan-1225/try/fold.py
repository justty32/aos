# Not run alone: appended to agenttimer.py in a COPY of an installed home (<env>/home-fold), it runs the timer inside the agent; timer.py measures it.
import importlib.machinery, importlib.util
def _load_timerproc():
    ld = importlib.machinery.SourceFileLoader('timerproc_mod', TIMERPROC)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld)); ld.exec_module(m); return m

def _start(self):
    tp = _load_timerproc(); a = self.a
    class Inner(tp.Timers):
        def send(_, m):
            if 'warn' in m: a.warn(str(m['warn']))
            elif 'unsaved' in m: a.unsaved_timers = m['unsaved']; a.update_state()
            elif 'emit' in m: a.emit(str(m['emit']), json.dumps(m.get('data'), ensure_ascii=False).encode())
    T = self.T = Inner(a.proc); T.load(); tp.apply_source(T, a.src or ''); T.cwd = a.cwd
    tp.log(f'started ({len(T.timers)} timer(s))')
    self.thread = threading.Thread(target=T.clock, daemon=True); self.thread.start()
    self.ready = True

def _call(self, argv, stdin):
    rc, out = self.T.cmd(list(argv), stdin or b''); return int(rc), str(out)

def _stop(self):
    T = self.T; T.quit.set()
    with T.cv: T.cv.notify_all()
    for c in list(T.calls): c.join(3)
    T.save()

def _cwd(self, c):
    with self.T.cv: self.T.cwd = c

TimerLink.start, TimerLink.call, TimerLink.stop, TimerLink.set_cwd = _start, _call, _stop, _cwd
