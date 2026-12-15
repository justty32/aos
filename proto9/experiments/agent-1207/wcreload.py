# wcreload.py: "webchat reload-page" of a webchat proc W (W's own feature reload-page, webchat rule 11: not in the interface, which stays 0.2.1; line p9-wca-1215, 20 and its review 21) -- the tab's script says with each /script/next which version it is (v), which ops it can do (ops) and which load of the page it is (load); reload-page queues an op "reload" job (first come first sent like a send, but no max_sends, no gap, no before_send hook: nothing goes onto the page), the script answers ok and reloads the page, and reload-page waits for a /script/next from another load: 0 (stdout "script <v>"), 1 offline or stopping, 2 bad call, feature off, or a script that does not say it can reload, 5 the page reloaded but no script came back within -t. ReloadMixin is a mixin of webchat's WebchatProc.
import time

from wcbase import parse_flags
from wcpage import Job
import proclib as P

RELOAD_TIMEOUT = 60      # ours: reload-page -t, by default


class ReloadMixin:
    """self.tab: what the polling script last said of itself ({'v', 'ops', 'load'}; empty before the first poll)."""

    def tab_said(self, q):
        """cv held, from /script/next: the script's v, ops and load (query words; an older script sends none)."""
        v, ops, load = (q.get(k, [''])[0][:40] for k in ('v', 'ops', 'load'))
        self.tab = {'v': v or None, 'ops': {o for o in ops.split(',') if o}, 'load': load or None}

    def c_reload_page(self, argv, out):
        self.feature('reload-page', 'reload-page')
        got, _ = parse_flags(argv, ('-t', '--timeout'), words=False)
        timeout = got.get('timeout', RELOAD_TIMEOUT)
        t0 = time.time()
        with self.cv:
            if self.stopping:
                return self.reloaded(out, t0, 1, 'stopping')
            why = self.offline_why()
            if why:
                return self.reloaded(out, t0, 1, f'offline: {why}; nothing done')
            tab = getattr(self, 'tab', {}) or {}
            if 'reload' not in tab.get('ops', ()):
                return self.reloaded(out, t0, 2, f'the script in the tab (version {tab.get("v") or "?"}) does not say it '
                                                 f'can reload the page; nothing done')
            before = tab.get('load')
            self.jn += 1
            job = Job(self.jn, 'reload', None, None, '', timeout, '-')
            self.jobs[job.n] = job
            self.q.append(job)
            self.cv.notify_all()
        self.status_changed()
        self.wait_job(job, out)
        r = job.result
        if r['rc'] is None:
            self.log(f'reload-page -> cancelled (the caller left) in {time.time() - t0:.1f} s')
            return 0
        if r['rc'] != 0:
            return self.reloaded(out, t0, r['rc'], r['text'])
        with self.cv:          # the script answered and reloads the page: wait for a poll from another load
            while True:
                tab = getattr(self, 'tab', {}) or {}
                if tab.get('load') and tab.get('load') != before:
                    return self.reloaded(out, t0, 0, f'script {tab.get("v") or "?"}')
                if time.time() - t0 > timeout:
                    return self.reloaded(out, t0, 5, f'the page reloaded but no script came back in {timeout:g} s '
                                                     f'(the loader may not reach the script file); a person is needed')
                if P.hung_up(out):
                    return 0
                self.cv.wait(0.2)

    def reloaded(self, out, t0, rc, text):
        self.log(f'reload-page -> {rc} in {time.time() - t0:.1f} s' + (f': {text}' if rc == 0 else ''))
        if rc == 0:
            out.write(text + '\n')
            return 0
        return P.reply(out, rc, self.fail_text(text))

