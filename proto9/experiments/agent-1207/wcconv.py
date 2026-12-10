# wcconv.py: the conversations of a webchat proc W and the calls on them (webchat interface 0.1.0 rules 1-9) -- W/webchat/convs.json (W's own ids c1, c2... and the page's id of each, never shown), new, ls, forget, queue, limit, and send: its argv, the checks (exit 2), offline (1 or 5 at once), stopping, the queue, waiting for the tab (a timeout presses stop: 3; a tab gone mid-answer: 3 after "sent", else 1; the caller hanging up cancels), and what is kept (a new conversation only on 0 or 3; gone -> W forgets it). ConvMixin is a mixin of webchat's WebchatProc.
import json, os, time

import proclib as P
from wcbase import Bad, chars, parse_flags, ts
from wcpage import Job

class ConvMixin:
    """self.convs: {"next": n, "convs": {id: {"page", "t0", "last", "from", "model", "effort"}}} (W/webchat/convs.json)."""

    def convs_load(self):
        try:
            with open(os.path.join(self.dir, 'convs.json'), encoding='utf-8') as fh:
                d = json.load(fh)
            if not isinstance(d.get('convs'), dict) or not isinstance(d.get('next'), int):
                raise ValueError
            self.convs = d
        except (OSError, ValueError, AttributeError):
            self.convs = {'next': 1, 'convs': {}}

    def convs_save(self):
        P.write_file(os.path.join(self.dir, 'convs.json'), json.dumps(self.convs, ensure_ascii=False))

    def conv_add(self, page, t0, frm, model, effort, last=None):
        """cv held: a new id (numbered on, never reused, webchat rule 1)."""
        cid = f'c{self.convs["next"]}'
        self.convs['next'] += 1
        self.convs['convs'][cid] = {'page': page, 't0': t0, 'last': last, 'from': frm, 'model': model, 'effort': effort}
        self.convs_save()
        return cid

    def feature(self, name, what):
        if name not in self.conf['features']:
            raise Bad(f'this webchat proc has no {name} ({what}; see "webchat features")')

    def conv_busy(self, cid):
        """cv held: a send or rm on it is waiting or on the page."""
        return any(j.conv == cid for j in self.q)

    # ----- new, ls, forget, queue, limit (rules 2, 3, 4, 8, 9) -----
    def c_new(self, argv, out):
        got, _ = parse_flags(argv, ('--model', '--effort', '--from'), words=False)
        if 'model' in got:
            self.feature('model', '--model')
        if 'effort' in got:
            self.feature('effort', '--effort')
        with self.cv:
            cid = self.conv_add(None, time.time(), got.get('frm', '-'), got.get('model'), got.get('effort'))
        out.write(cid + '\n')
        return 0

    def c_ls(self, argv, out):
        got, _ = parse_flags(argv, ('-j',), words=False)
        with self.cv:
            for cid, c in self.convs['convs'].items():
                busy = any(j.conv == cid and j.state == 'given' for j in self.q)
                row = {'id': cid, 'state': 'busy' if busy else 'idle', 'opened': ts(c['t0']),
                       'last': ts(c['last']) if c['last'] else '-', 'from': c['from']}
                if got.get('j'):
                    out.write(json.dumps(dict(row, model=c.get('model'), effort=c.get('effort')), ensure_ascii=False) + '\n')
                else:
                    out.write('\t'.join(row.values()) + '\n')
        return 0

    def c_forget(self, argv, out):
        if len(argv) != 1:
            raise Bad('usage: webchat forget <id>')
        with self.cv:
            if argv[0] not in self.convs['convs']:
                return P.reply(out, 4, self.fail_text(f'no conversation {argv[0]}'))
            if self.conv_busy(argv[0]):
                return P.reply(out, 1, self.fail_text(f'{argv[0]} is being sent to; try again later'))
            del self.convs['convs'][argv[0]]
            self.convs_save()
        self.log(f'forget {argv[0]}')
        return 0

    def queue_text(self):
        now = time.time()
        with self.cv:
            run = [j for j in self.q if j.state == 'given']
            wait = [j for j in self.q if j.state == 'waiting']
            s = f'running {len(run)}/{self.conf["running"]} waiting {len(wait)}\n'
            for j in run + wait:
                st = 'running' if j.state == 'given' else 'waiting'
                s += f'{st}\t{int(now - (j.given_at if j.state == "given" else j.t0))}\t{j.conv or "-"}\t{j.frm}\n'
        return s

    def limit_text(self):
        return f'{self.conf["limit"] if self.conf["limit"] is not None else "-"}\n'

    # ----- send (rules 5-8) -----
    def c_send(self, argv, stdin, out):
        t0 = time.time()
        got, words = parse_flags(argv, ('--conv', '-t', '--timeout', '--from', '-j', '--model', '--effort'))
        cid, frm = got.get('conv'), got.get('frm', '-')
        if cid is not None and ('model' in got or 'effort' in got):
            raise Bad('--conv takes no --model or --effort (a conversation keeps the model it was opened with; '
                      'open a new one to change it)')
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
        timeout = got.get('timeout', self.conf['timeout'])
        with self.cv:
            refused = self.refuse_early(cid)
        if refused:
            return self.sent(out, t0, cid, frm, n, refused[0], refused[1], got)
        if 'hook' in self.conf['features']:           # webchat rule 12: asked outside cv (a hook may take a while)
            blocked = self.gate('before_send', {'webchat': self.root, 'from': frm, 'conv': cid, 'chars': n})
            if blocked:                               # 5, not queued, not counted in max_sends
                return self.sent(out, t0, cid, frm, n, 5, f'blocked by before_send hook {blocked[0]}: {blocked[1]}', got)
        with self.cv:
            refused = self.refuse_early(cid) or self.before_queue(cid, frm, n)
            if refused:
                return self.sent(out, t0, cid, frm, n, refused[0], refused[1], got)
            c = self.convs['convs'].get(cid) if cid else None
            self.jn += 1
            job = Job(self.jn, 'send', cid, c['page'] if c else None, text, timeout, frm,
                      c['model'] if c else got.get('model'), c['effort'] if c else got.get('effort'))
            self.jobs[job.n] = job
            self.q.append(job)
            self.cv.notify_all()
        self.status_changed()
        self.wait_job(job, out)
        r = job.result
        if r['rc'] is None:      # the caller hung up: nobody to answer
            self.log(f'send {cid or "-"} from {frm} {n} chars -> cancelled (the caller left) in {time.time() - t0:.1f} s')
            return 0
        with self.cv:
            cid = self.keep(job, r)
        return self.sent(out, t0, cid, frm, n, r['rc'], r['text'], got)

    def refuse_early(self, cid):
        """cv held: a send that cannot go on at all -> (rc, reason) or None (checked before the hook, and again after it)."""
        if cid is not None and cid not in self.convs['convs']:
            return 4, f'no conversation {cid}'
        if self.stopping:
            return 1, 'stopping'
        why = self.offline_why()
        if why:
            return 5 if self.human else 1, f'offline: {why}'
        return None

    def before_queue(self, cid, frm, n):
        """cv held: a refusal before the queue -> (rc, reason) or None. (The before_send hook was asked just before,
        in c_send, so before the budget); the budget counts a send only when it is let through."""
        cap = self.conf['max_sends']
        if cap is not None and self.nsends >= cap:
            return 1, f'send budget used up (max_sends {cap}: this W takes no more sends; nothing sent)'
        self.nsends += 1
        return None

    # ----- rm (rule 4) -----
    def c_rm(self, argv, out):
        self.feature('rm', 'rm ID')
        if len(argv) != 1 or argv[0].startswith('-'):
            raise Bad('usage: webchat rm <id>')
        cid, t0 = argv[0], time.time()
        with self.cv:
            c = self.convs['convs'].get(cid)
            if c is None:
                return self.rmed(out, cid, 4, f'no conversation {cid}')
            if self.conv_busy(cid):
                return self.rmed(out, cid, 1, f'{cid} is being sent to; try again later')
            if c['page'] is None:           # never on the page: nothing to take off it
                del self.convs['convs'][cid]
                self.convs_save()
                return self.rmed(out, cid, 0, '')
            if self.stopping:
                return self.rmed(out, cid, 1, 'stopping')
            why = self.offline_why()
            if why:
                return self.rmed(out, cid, 5 if self.human else 1, f'offline: {why}')
            self.jn += 1
            job = Job(self.jn, 'rm', cid, c['page'], '', self.conf['timeout'], '-')
            self.jobs[job.n] = job
            self.q.append(job)
            self.cv.notify_all()
        self.status_changed()
        self.wait_job(job, out)
        r = job.result
        if r['rc'] is None:
            self.log(f'rm {cid} -> cancelled (the caller left)')
            return 0
        rc = 0 if r['rc'] == 4 else r['rc']          # the page says it is not there: that is what rm wanted
        with self.cv:
            if rc == 0 and cid in self.convs['convs']:
                del self.convs['convs'][cid]
                self.convs_save()
        return self.rmed(out, cid, rc, r['text'])

    def rmed(self, out, cid, rc, text):
        self.log(f'rm {cid} -> {rc}')
        return 0 if rc == 0 else P.reply(out, rc, self.fail_text(text))

    def keep(self, job, r):
        """cv held: what W keeps after a send (rule 5: a new one only on 0 or 3; rule 6's 4: W forgets it)."""
        rc, cid = r['rc'], job.conv
        if cid is None:
            if rc in (0, 3):
                return self.conv_add(r['page'], job.t0, job.frm, job.model, job.effort, time.time())
            return None
        c = self.convs['convs'].get(cid)
        if c is None:
            return cid
        if rc == 4:
            del self.convs['convs'][cid]
        elif rc in (0, 3):
            if r['page']:
                c['page'] = r['page']
            c['last'] = time.time()
        self.convs_save()
        return cid

    def wait_job(self, job, out):
        """Until the job ends: the caller hanging up (rule 7), the timeout (rule 5), the tab going away, offline."""
        with self.cv:
            while job.result is None:
                self.cv.wait(0.1)
                if job.result is not None:
                    break
                now = time.time()
                if P.hung_up(out):
                    if job.state == 'given':
                        job.cancel = 'caller'
                    self.end_job(job, None, '')
                elif now > job.deadline:
                    if job.state == 'waiting':
                        self.end_job(job, 1, f'no answer in {job.timeout:g} s: it was still waiting in line; nothing sent')
                    else:
                        job.cancel = 'timeout'
                        self.end_job(job, 3 if job.phase == 'sent' else 1,
                                     f'no answer in {job.timeout:g} s; W pressed stop on the page')
                elif job.state == 'given' and now - job.last_beat > self.conf['gone'] and now > job.quiet_until:
                    self.end_job(job, 3 if job.phase == 'sent' else 1,
                                 f'the tab went away (nothing heard from it for {self.conf["gone"]:g} s'
                                 f'{" after the message was sent" if job.phase == "sent" else "; nothing was sent"})')
                elif job.state == 'waiting' and self.offline_why():
                    self.end_job(job, 5 if self.human else 1, f'offline while waiting in line: {self.offline_why()}')
        self.status_changed()

    def sent(self, out, t0, cid, frm, n, rc, text, got):
        """The reply of a send and its log line (no message, answer or page id in the log: proc rule 15)."""
        self.log(f'send {cid or "-"} from {frm} {n} chars -> {rc} in {time.time() - t0:.1f} s')
        if rc == 0:
            if got.get('j'):
                out.write(json.dumps({'conv': cid, 'text': text}, ensure_ascii=False) + '\n')
            else:
                out.write(text if text.endswith('\n') else text + '\n')
            return 0
        if rc == 3:
            out.write(self.fail_text(f'sent, but no whole answer came: {text}') + '\n' + f'{cid}\n')
            return 3
        return P.reply(out, rc, self.fail_text(text))
