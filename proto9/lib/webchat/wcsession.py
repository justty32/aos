# wcsession.py: the conversations of a webchat proc W and keep-or-delete (spec webchat/main, main-stage); SessionMixin, a mixin of WebchatProc.
# W/webchat/sessions.json (W's own ids s1, s2..., the page's id of each, never shown; who opened it; its keep-or-delete
# current, kept, removing, rm-by-hand, or none yet; used, the "Character total"), "How a new conversation is tidied up"
# after a send, "Who deletes" (removing ones taken off the page again and again, then rm-by-hand), ls, rm, forget, and the
# lines webchat status adds after its first (rm-by-hand, the name limit, max_sends). In code a conversation is a session.
import json, os, time

import proclib as P
from prochook import Unreadable
from wcbase import Bad, BYHAND, CURRENT, KEPT, REMOVING, RM_TRIES, RM_WAIT, RM_WAIT_MAX, chars, parse_flags, ts
from wcpage import Job


class SessionMixin:
    """self.sess: {"next": n, "sessions": {id: {"page", "t0", "last", "from", "model", "effort", "stage", "used"[, "how",
    "keep"][, "tries", "retry_at"]}}}; "how" and "keep" are kept while the stage is none yet (a new session waiting
    for its first answer), so that W started again can settle it as not answered ("After W stops and starts again")."""

    def sessions_load(self):
        try:
            with open(os.path.join(self.dir, 'sessions.json'), encoding='utf-8') as fh:
                d = json.load(fh)
            if not isinstance(d.get('sessions'), dict) or not isinstance(d.get('next'), int):
                raise ValueError('not the shape W keeps')
            self.sess = d
        except FileNotFoundError:       # not there: nothing kept
            self.sess = {'next': 1, 'sessions': {}}
        except (OSError, ValueError, AttributeError, RecursionError) as e:      # there and unreadable: refuse, never write it over ("Carrying on after a new install" in aos-spec/proc/updatable)
            raise Unreadable(f'{os.path.join(self.dir, "sessions.json")}: cannot be read ({getattr(e, "strerror", None) or e}); '
                             'not started, the file is left as it is')
        for sid, s in list(self.sess['sessions'].items()):
            if s.get('stage') is None:       # W stopped before its first answer: as not answered (main-stage)
                self.settle_new(sid, s, False)
            if s.get('stage') == REMOVING:
                s['retry_at'] = 0
        self.sessions_save()

    def sessions_save(self):
        P.write_file(os.path.join(self.dir, 'sessions.json'), json.dumps(self.sess, ensure_ascii=False))

    def ses(self, sid):
        return self.sess['sessions'].get(sid) if sid else None

    def current_of(self, frm):
        """cv held: the id of the sender's current session, or None (one at most, "Keep-or-delete")."""
        for sid, s in self.sess['sessions'].items():
            if s['from'] == frm and s.get('stage') == CURRENT:
                return sid
        return None

    def named_count(self, opening=False):
        """cv held: the sessions a named sender (not -) opened that W knows ("Limit on conversations opened under a
        name", max_sessions); opening: and the ones on their way to the page now."""
        n = sum(1 for s in self.sess['sessions'].values() if s['from'] != '-')
        if opening:
            n += sum(1 for j in self.q if j.state == 'given' and j.opens and j.sid is None and j.frm != '-')
        return n

    def feature(self, name, what):
        if name not in self.conf['features']:
            raise Bad(f'this webchat proc has no {name} ({what}; see "webchat features")')

    def has_job(self, sid):
        """cv held: a send or rm on it is waiting or on the page (W's own rm is not queued twice)."""
        return any(j.sid == sid for j in self.q)

    # ----- what a job leaves behind ("Conversation", "How a new conversation is tidied up", "Cancelling") -----
    def job_opened(self, job):
        """cv held: a send that opens a new session is on the page (it was sent, or the page named it): W keeps it now,
        its stage none yet ("Conversation": recorded as soon as it is really opened, not when it is answered)."""
        if job.op != 'send':
            return
        if job.opens and job.sid is None:
            sid = f's{self.sess["next"]}'
            self.sess['next'] += 1
            self.sess['sessions'][sid] = {'page': job.seen, 't0': job.given_at or job.t0, 'last': None,
                                          'from': job.frm, 'model': job.model, 'effort': job.effort, 'stage': None, 'used': 0,
                                          'how': job.how, 'keep': job.keep}
            job.sid = sid
            self.sessions_save()
        elif job.sid and job.seen:
            s = self.ses(job.sid)
            if s is not None and not s['page']:
                s['page'] = job.seen
                self.sessions_save()

    def job_ended(self, job):
        """cv held: from end_job, as the job ends."""
        if job.op == 'rm':
            return self.rm_ended(job)
        if job.op == 'reload':              # wcreload: no session
            return
        r, now = job.result, time.time()
        if job.gone:      # "Once W detects this, remove its record" (main-detail, reasons for 4), though the call ends with 7
            if self.sess['sessions'].pop(job.sid, None) is not None:
                self.log(f'{job.sid} is not on the page any more: forgotten')
                self.sessions_save()
            return
        if job.opens:
            # phase sent with rc 1 is the tab's notsent (W's own timeouts give 3 then): the page took nothing
            if job.seen or r['rc'] in (0, 3) or (job.phase == 'sent' and r['rc'] != 1):
                self.job_opened(job)
            s = self.ses(job.sid)
            if s is None:                    # it never got onto the page: nothing to keep
                return
            if r['rc'] == 1 and job.phase == 'sent' and not job.seen and not r['page']:
                del self.sess['sessions'][job.sid]      # the "sent" heartbeat recorded it early; the page refused: forget it
                self.log(f'{job.sid}: the page took no message: forgotten')
                self.sessions_save()
                return
            if r['page'] and not s['page']:
                s['page'] = r['page']
            if r['rc'] in (0, 3):
                s['last'] = now
            self.count_used(s, job)
            self.settle_new(job.sid, s, r['rc'] == 0)
        else:
            s = self.ses(job.sid)
            if s is None:
                return
            if r['rc'] == 4 and job.given_at:     # the page says it is gone: W forgets it (main-detail, reasons for 4)
                del self.sess['sessions'][job.sid]
                self.log(f'{job.sid} is not on the page any more: forgotten')
            elif r['rc'] in (0, 3):
                if r['page']:
                    s['page'] = r['page']
                s['last'] = now
                self.count_used(s, job)
        self.sessions_save()

    def count_used(self, s, job):
        """"Character total": what W sent into the session and the answer it got back (0 and 3: the message went in;
        rc 1 after phase sent is the page refusing it)."""
        r = job.result
        if r['rc'] in (0, 3) or (job.phase == 'sent' and r['rc'] != 1):
            s['used'] = s.get('used', 0) + chars(job.text) + (chars(r['text']) if r['rc'] == 0 else 0)

    def settle_new(self, sid, s, answered):
        """cv held: the stage of a new session once its first send ended ("How a new conversation is tidied up")."""
        how, keep, frm = s.pop('how', 'new'), s.pop('keep', False), s['from']
        named = frm != '-'
        if how == 'throwaway' or (named and not answered):
            return self.to_go(sid, s, keep)
        if not s['page']:                    # on the page with no id of its own: nobody can go on in it
            return self.to_go(sid, s, False)
        old = self.current_of(frm)
        s['stage'] = CURRENT
        if old and old != sid:               # a named sender's old one goes; the person's (-) is kept
            self.to_go(old, self.sess['sessions'][old], keep or not named)
        self.log(f'{sid} from {frm}: current' + (f'; {old} {self.sess["sessions"][old]["stage"]}' if old and old != sid else ''))

    def to_go(self, sid, s, keep):
        """cv held: a session W would take off the page: kept (--keep), else removing; rm-by-hand when it cannot be
        (no page id, or this W has no rm: "Optional items")."""
        if keep:
            s['stage'] = KEPT
        elif not s['page'] or 'rm' not in self.conf['features']:
            s['stage'] = BYHAND
        else:
            s.update(stage=REMOVING, tries=0, retry_at=0)

    def reap(self):
        """cv held, from the ticker: an rm of W's own for each removing session whose time has come ("Who deletes")."""
        if self.stopping or self.offline_why():
            return
        now = time.time()
        for sid, s in self.sess['sessions'].items():
            if s.get('stage') != REMOVING or s.get('retry_at', 0) > now or self.has_job(sid):
                continue
            self.jn += 1
            job = Job(self.jn, 'rm', sid, s['page'], '', min(self.conf['timeout'], 60), '-')
            job.internal = True
            self.jobs[job.n] = job
            self.q.append(job)
            self.cv.notify_all()

    def rm_ended(self, job):
        """cv held: an rm ended (W's own or webchat rm): off the page (0, or the page says it is not there) -> W forgets
        it; else a removing one is tried again later, rm-by-hand after RM_TRIES tries that reached the tab."""
        rc, s = job.result['rc'], self.ses(job.sid)
        if s is None or rc is None:
            return
        if rc in (0, 4):
            del self.sess['sessions'][job.sid]
            self.log(f'rm {job.sid}: off the page')
        elif s.get('stage') == REMOVING:
            if job.given_at and not self.stopping:
                s['tries'] = s.get('tries', 0) + 1
            if s.get('tries', 0) >= RM_TRIES:
                s['stage'] = BYHAND
                self.log(f'rm {job.sid}: {RM_TRIES} tries failed (exit {rc}): rm-by-hand')
            else:
                s['retry_at'] = time.time() + min(RM_WAIT * 2 ** max(s.get('tries', 0) - 1, 0), RM_WAIT_MAX)
        self.sessions_save()

    def status_more(self):
        """cv held: the lines webchat status adds after its first ("Limit on conversations opened under a name", "Who
        deletes"; max_sends is W's own)."""
        more = ''
        n = sum(1 for s in self.sess['sessions'].values() if s.get('stage') == BYHAND)
        if n:
            more += (f'rm-by-hand: {n} session{"s" if n > 1 else ""} W cannot take off the page; take '
                     f'{"them" if n > 1 else "it"} off by hand, then webchat forget <id>\n')
        cap = self.conf['max_sessions']
        if self.named_count() >= cap:
            more += (f'max_sessions: {cap} reached: W opens no new session for a named sender (send exits 5) until '
                     f'some are taken away (webchat rm or forget)\n')
        cap = self.conf['max_sends']
        if cap is not None and self.nsends >= cap:
            more += f'max_sends: {cap} reached: this W takes no more sends (send exits 5) until it is started again\n'
        return more

    # ----- ls, forget, rm ("ls", "rm", "forget" in spec webchat/main; busy = sending or being answered) -----
    def c_ls(self, argv, out):
        got, _ = parse_flags(argv, ('-j',), words=False)
        rows = []      # written after the lock: a reader may stall
        with self.cv:
            busy = self.busy_sessions()
            for sid, s in self.sess['sessions'].items():
                row = {'id': sid, 'state': 'busy' if sid in busy else 'idle', 'opened': ts(s['t0']),
                       'last': ts(s['last']) if s['last'] else '-', 'from': s['from'], 'stage': s.get('stage'),
                       'used': s.get('used', 0)}
                if got.get('j'):
                    rows.append(json.dumps(dict(row, model=s.get('model'), effort=s.get('effort')), ensure_ascii=False) + '\n')
                else:
                    rows.append('\t'.join(str(v) if v is not None else '-' for v in row.values()) + '\n')
        out.write(''.join(rows))
        return 0

    def c_forget(self, argv, out):
        if len(argv) != 1:
            raise Bad('usage: webchat forget <id>')
        with self.cv:
            if argv[0] not in self.sess['sessions']:
                return P.reply(out, 4, self.fail_text(f'no session {argv[0]}'))
            if argv[0] in self.busy_sessions():
                return P.reply(out, 1, self.fail_text(f'{argv[0]} is sending or being answered; try again later'))
            del self.sess['sessions'][argv[0]]
            self.sessions_save()
        self.log(f'forget {argv[0]}')
        return 0

    def c_rm(self, argv, out):
        if len(argv) != 1 or argv[0].startswith('-'):
            raise Bad('usage: webchat rm <id>')
        sid = argv[0]
        with self.cv:
            s = self.ses(sid)
            if s is None:
                return self.rmed(out, sid, 4, f'no session {sid}')
            if sid in self.busy_sessions():
                return self.rmed(out, sid, 1, f'{sid} is sending or being answered; try again later')
            if not s['page']:               # it went in, but the page gave no id: W cannot open it to take it off
                s['stage'] = BYHAND
                self.sessions_save()
                return self.rmed(out, sid, 1, f'the page gave no id for {sid}: W cannot take it off; take it off the '
                                              f'page by hand, then webchat forget {sid}')
            if self.stopping:
                return self.rmed(out, sid, 1, 'stopping')
            why = self.offline_why()
            if why:
                return self.rmed(out, sid, 5 if self.human else 1, f'offline: {why}')
            self.jn += 1
            job = Job(self.jn, 'rm', sid, s['page'], '', self.conf['timeout'], '-')
            self.jobs[job.n] = job
            self.q.append(job)
            self.cv.notify_all()
        self.status_changed()
        self.wait_job(job, out)
        r = job.result
        if r['rc'] is None:
            self.log(f'rm {sid} -> cancelled (the caller left)')
            return 0
        return self.rmed(out, sid, 0 if r['rc'] == 4 else r['rc'], r['text'])   # 4: not there, which is what rm wanted

    def rmed(self, out, sid, rc, text):
        self.log(f'rm {sid} -> {rc}')
        return 0 if rc == 0 else P.reply(out, rc, self.fail_text(text))
