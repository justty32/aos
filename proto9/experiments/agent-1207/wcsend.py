# wcsend.py: send on a webchat proc W and the queue (spec webchat/main-send, main-queue); SendMixin, a mixin of webchat's WebchatProc.
# send's argv (at most one of --session, --new, --throwaway), the checks (exit 2), offline (1 or 5 at once), the
# before_send hook, max_sends (W's own, 5), the queue and which conversation a send goes to when its turn comes ("Which
# conversation send uses"; one message per conversation at a time; "Limit on conversations opened under a name" -> 5;
# "Does not fit" -> 6), a current conversation the page lost (a new one at once), waiting for the tab ("send -t": a
# timeout after the message went in presses stop, 3; "Cancelling"), the reply and its log line, queue and limit.
import json, time

import aoslib as L
import proclib as P
from wcbase import SEND_HELP, Bad, OVER, REMOVING, chars, parse_flags
from wcpage import Job

FLAGS = ('--session', '--new', '--throwaway', '--keep', '-t', '--timeout', '--from', '-j', '--model', '--effort')


class SendMixin:
    def c_send(self, argv, stdin, out):
        t0 = time.time()
        if argv[:1] == [L.HELP]:      # "help" in aos-spec/base/call; the text "help" goes on stdin or after --
            rows = [(w, t) for w, t in SEND_HELP if w not in ('--model', '--effort') or w[2:] in self.conf['features']]
            return L.answer_help(argv, rows, out, 'webchat send')
        got, words = parse_flags(argv, FLAGS)
        start = len(argv) - len(words)      # where the words begin; argv[0] is no help here, so start is 1 or more
        if words[:1] == [L.HELP] and argv[start - 1] != '--':
            raise Bad('help goes right after send, alone; to send the text "help", give it on stdin or after --')
        hows = [h for h in ('session', 'new', 'throwaway') if h in got]
        if len(hows) > 1:
            raise Bad('give at most one of --session, --new and --throwaway')
        how, sid, frm = hows[0] if hows else 'default', got.get('session'), got.get('frm', '-')
        if how in ('default', 'session') and ('model' in got or 'effort' in got):
            raise Bad('--model and --effort go with --new or --throwaway only: a session keeps the model it was '
                      'opened with; add --new to open one with another')
        if 'model' in got:
            self.feature('model', '--model')
        if 'effort' in got:
            self.feature('effort', '--effort')
        if words:
            text = ' '.join(words)
        else:
            try:
                text = stdin.read().decode('utf-8')
            except UnicodeDecodeError:
                raise Bad('stdin is not UTF-8 text') from None
            text = text.rstrip('\n')
        if not text.strip():
            raise Bad('the message is empty')
        n = chars(text)
        lim = self.conf['limit']
        if lim is not None and n > lim:
            raise Bad(f'the message is {n} characters, over the limit of {lim} (see "webchat limit"); nothing sent')
        timeout = got.get('timeout', self.conf['timeout'])     # "send -t": counted from t0, the hook's time included
        with self.cv:
            refused = self.refuse_early(sid)
        if refused:
            return self.sent(out, t0, sid, frm, n, refused[0], refused[1], got)
        if 'hook' in self.conf['features']:           # "before_send" in spec webchat/hook: outside cv (a hook may take a while)
            blocked = self.gate('before_send', {'webchat': self.root, 'from': frm, 'session': sid, 'chars': n})
            if blocked:                               # 5, not queued, not counted in max_sends
                return self.sent(out, t0, sid, frm, n, 5, f'blocked by before_send hook {blocked[0]}: {blocked[1]}', got)
        if time.time() - t0 >= timeout:              # "send -t": time is up before it entered the queue
            return self.sent(out, t0, sid, frm, n, 1, f'no answer in {timeout:g} s: time ran out before it entered the '
                                                      f'queue (the before_send hook took it); nothing sent', got)
        with self.cv:
            refused = self.refuse_early(sid) or self.before_queue()
            if refused:
                return self.sent(out, t0, sid, frm, n, refused[0], refused[1], got)
            self.jn += 1
            job = Job(self.jn, 'send', sid, None, text, timeout, frm, got.get('model'), got.get('effort'), how,
                      bool(got.get('keep')), t0)
            self.jobs[job.n] = job
            self.q.append(job)
            self.cv.notify_all()
        self.status_changed()
        self.wait_job(job, out)
        r = job.result
        if r['rc'] is None:      # the caller hung up: nobody to answer (what is kept of it: job_ended)
            self.log(f'send {job.sid or "-"} from {frm} {n} chars -> cancelled (the caller left) in {time.time() - t0:.1f} s')
            return 0
        return self.sent(out, t0, job.sid, frm, n, r['rc'], r['text'], got)

    def refuse_early(self, sid):
        """cv held: a send that cannot go on at all -> (rc, reason) or None (checked before the hook, and again after it)."""
        s = self.ses(sid)
        if sid is not None and (s is None or s.get('stage') == REMOVING):
            return 4, f'no session {sid}' + (' (W is taking it off the page)' if s else '')
        if self.stopping:
            return 1, 'stopping'
        why = self.offline_why()
        if why:
            return 5 if self.human else 1, f'offline: {why}'
        return None

    def before_queue(self):
        """cv held: max_sends, W's own (the before_send hook was asked just before, so a blocked send uses none of it)."""
        cap = self.conf['max_sends']
        if cap is not None and self.nsends >= cap:
            return 5, f'send budget used up (max_sends {cap}: this W takes no more sends until it is started again; nothing sent)'
        self.nsends += 1
        return None

    # ----- which job the tab gets, and to which conversation ("Queue"; "Which conversation send uses") -----
    def pick(self):
        """cv held: the job the polling tab gets now, or None ("Queue": first come first sent, at most conf running at
        once, gap seconds between two; "One message per conversation at a time")."""
        for j in self.q:
            if j.state == 'given' and j.resume:
                return j
        if self.stopping:
            return None
        if sum(1 for j in self.q if j.state == 'given') >= self.conf['running']:
            return None
        for j in self.q:                     # wcreload: a reload puts nothing on the page, so no gap for it
            if j.state == 'waiting' and j.op == 'reload':
                return j
        if time.time() - self.last_give < self.conf['gap']:
            return None
        busy = self.busy_sessions()
        for j in list(self.q):
            if j.state == 'waiting' and self.ready(j, busy):
                return j
        return None

    def ready(self, j, busy):
        """cv held: can j go now? Fills in its conversation ("Which conversation send uses": decided when its turn comes,
        not when it entered the queue); a send that cannot go at all is ended here."""
        if j.op == 'rm':
            return j.sid not in busy
        if j.how == 'session':
            s = self.ses(j.sid)
            if s is None or s.get('stage') == REMOVING:
                self.end_job(j, 4, f'no session {j.sid}')
                return False
            if j.sid in busy:
                return False
            if not s['page']:
                self.end_job(j, 4, f'the page gave no id for {j.sid}: W cannot open it to send to it')
                return False
            j.page, j.model, j.effort = s['page'], s.get('model'), s.get('effort')
            return self.fits(j, s)
        if j.how == 'default':
            if any(g.state == 'given' and g.op == 'send' and g.frm == j.frm and g.how in ('default', 'new')
                   for g in self.q):     # one that may change this sender's current one is on the page: after it
                return False
            cur = self.current_of(j.frm)
            if cur is not None:
                if cur in busy:
                    return False
                s = self.ses(cur)
                j.sid, j.page, j.model, j.effort, j.opens = cur, s['page'], s.get('model'), s.get('effort'), False
                return self.fits(j, s)
            j.opens = True
        cap = self.conf['max_sessions']
        if j.frm != '-' and self.named_count(opening=True) >= cap:
            self.end_job(j, 5, f'max_sessions {cap} reached: W opens no new session for a named sender until some are '
                               f'taken away (webchat rm or forget); nothing sent')
            return False
        return True

    def fits(self, j, s):
        """cv held: "Does not fit": what the conversation holds and this message within the limit; else 6, nothing sent
        (W never opens another conversation for it on the quiet)."""
        lim, n, used = self.conf['limit'], chars(j.text), s.get('used', 0)
        if lim is None or used + n <= lim:
            return True
        how = 'add --new to go on in a new session' if j.how == 'default' else 'send it with --new'
        self.end_job(j, OVER, f'{j.sid} cannot take it: it holds {used} characters and this message is {n}, over the '
                              f'limit of {lim} (see "webchat limit"); nothing sent; {how}')
        return False

    def requeue_gone(self, job):
        """cv held, from end_job with 4: a send to the sender's current session (no flag) that the page says is gone:
        W forgets that one and the send goes back first in line to open a new one ("send's exit codes": no --session,
        never a 4)."""
        if job.op != 'send' or job.how != 'default' or job.opens or job.state != 'given':
            return False
        if job.sid in self.sess['sessions']:
            del self.sess['sessions'][job.sid]
            self.sessions_save()
            self.log(f'{job.sid} is not on the page any more: forgotten; a new session for {job.frm}')
        self.jobs.pop(job.n, None)           # a late word from the tab on the old number gets 410
        self.jn += 1
        job.n = self.jn
        self.jobs[job.n] = job
        job.sid = job.page = job.seen = job.phase = job.given_at = job.cancel = job.last_beat = None
        job.state, job.resume, job.told, job.quiet_until = 'waiting', False, False, 0.0
        self.q.remove(job)
        self.q.insert(0, job)
        self.cv.notify_all()
        return True

    # ----- waiting for the tab ("send -t", "Cancelling") -----
    def job_check(self, job, now):
        """cv held: the timeout, the tab going away -- for a send's waiter and, from the ticker, W's own rm. A job
        waiting in the queue while W is offline stays there until its time is up ("Queue": only a new send is refused)."""
        if now > job.deadline:
            if job.state == 'waiting':
                self.end_job(job, 1, f'no answer in {job.timeout:g} s: it was still waiting in line; nothing sent')
            else:
                job.cancel = 'timeout'
                self.end_job(job, 3 if job.phase == 'sent' else 1, f'no answer in {job.timeout:g} s; W pressed stop on the page')
        elif job.state == 'given' and now - job.last_beat > self.conf['gone'] and now > job.quiet_until:
            self.end_job(job, 3 if job.phase == 'sent' else 1,
                         f'the tab went away (nothing heard from it for {self.conf["gone"]:g} s'
                         f'{" after the message was sent" if job.phase == "sent" else "; nothing was sent"})')

    def check_internal(self):
        """cv held, from the ticker: W's own rm jobs have no waiter to watch them."""
        now = time.time()
        for j in [j for j in self.q if j.internal]:
            self.job_check(j, now)

    def wait_job(self, job, out):
        """Until the job ends: the caller hanging up ("Cancelling"), the timeout ("send -t"), the tab going away."""
        with self.cv:
            while job.result is None:
                self.cv.wait(0.1)
                if job.result is not None:
                    break
                if P.hung_up(out):
                    if job.state == 'given':
                        job.cancel = 'caller'
                    self.end_job(job, None, '')
                else:
                    self.job_check(job, time.time())
        self.status_changed()

    def sent(self, out, t0, sid, frm, n, rc, text, got):
        """The reply of a send and its log line (no message, answer or page id in the log: "W's log")."""
        self.log(f'send {sid or "-"} from {frm} {n} chars -> {rc} in {time.time() - t0:.1f} s')
        if rc == 0:
            if got.get('j'):
                out.write(json.dumps({'session': sid, 'text': text}, ensure_ascii=False) + '\n')
            else:
                out.write(text if text.endswith('\n') else text + '\n')
            return 0
        if rc == 3:
            out.write(self.fail_text(f'sent, but no whole answer came: {text}') + '\n' + f'{sid or "-"}\n')
            return 3
        return P.reply(out, rc, self.fail_text(text))

    # ----- queue, limit ("webchat queue", "limit" in spec webchat/main-queue) -----
    def queue_text(self):
        """Only sends: W's own rm and reload jobs are not messages. Seconds count from when W received the call."""
        now = time.time()
        with self.cv:
            run = [j for j in self.q if j.op == 'send' and j.state == 'given']
            wait = [j for j in self.q if j.op == 'send' and j.state == 'waiting']
            s = f'running {len(run)}/{self.conf["running"]} waiting {len(wait)}\n'
            for j in run + wait:
                st = 'running' if j.state == 'given' else 'waiting'
                s += f'{st}\t{int(now - j.t0)}\t{j.sid or "-"}\t{j.frm}\n'
        return s

    def limit_text(self):
        return f'{self.conf["limit"] if self.conf["limit"] is not None else "-"}\n'
