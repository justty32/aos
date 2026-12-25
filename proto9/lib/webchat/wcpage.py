# wcpage.py: the page side of a webchat proc W: Job, the HTTP server on 127.0.0.1 the tab's script polls, and PageMixin.
# Job: one send, rm or reload (wcreload) on its way to the tab; the JSON the tab gets keeps the key "conv" for the page's
# own id of the conversation, and carries W's limit. Every request carries X-Aos-Bridge (W.token: token_file's, else W/webchat/token) and a Host of 127.0.0.1 or
# localhost with W's port (a page whose name was rebound to 127.0.0.1 has its own); no preflight is answered.
# PageMixin: /script/next (long poll; a job the tab is reopening a page for is handed back, "resumed"), /script/beat
# (heartbeats, phase opening|typing|sent, quiet; answers cancel), /script/answer (text, ok or an error with code
# notsent|bad|sent|gone|human; a conv of aos-no-id is no id), /script/log, /status; whether the tab is online and why not.
import http.server, json, secrets, select, socket, threading, time, urllib.parse

import aos_json
from wcbase import ts, CODES, MAX_BODY, MAX_QUIET, MAX_WAIT, NOID, ONLINE_GRACE

CONN_MAX = 32       # connections served at once (ours; the tab uses a few)
CONN_IDLE = 60      # seconds a connection may sit in one read or write (ours)


class Job:
    """One send or rm for the tab. sid: W's id of the session (None: a new one, not opened on the page yet); page: the
    page's own id of it. how (a send): session, default (the sender's current one, or a new one), new or throwaway --
    which session is picked when its turn comes (wcsend); opens: it opens a new one; keep: send --keep; internal: an rm
    W makes itself (a removing session; nobody waits for it). state: waiting -> given -> done; result: {"rc", "text",
    "page"} once it ended."""

    def __init__(self, n, op, sid, page, text, timeout, frm, model=None, effort=None, how=None, keep=False, t0=None):
        self.n, self.op, self.sid, self.page, self.text = n, op, sid, page, text
        self.frm, self.model, self.effort, self.timeout = frm, model, effort, timeout
        self.how, self.keep, self.opens, self.internal = how, keep, how in ('new', 'throwaway'), False
        self.t0 = t0 or time.time()      # a send's: when W received the call ("send -t")
        self.deadline = self.t0 + timeout
        self.state, self.given_at, self.last_beat, self.phase = 'waiting', None, None, None
        self.quiet_until = 0.0
        self.resume = False      # the tab said "opening": the next /script/next gets this job again
        self.cancel = None       # why the tab is to press stop
        self.told = False        # the tab has been told to (a heartbeat answered cancel)
        self.seen = None         # the page's id of the conversation as the tab last said it
        self.result = None
        self.gone = False        # the page said the conversation is gone after the message went in: 7, and W forgets it

    def for_tab(self, limit):
        """limit: W's ("limit"; None = none), so the script needs no number of its own."""
        return {'id': self.n, 'op': self.op, 'conv': self.page, 'text': self.text, 'limit': limit,
                'timeout': max(1, int(self.deadline - time.time())), 'model': self.model, 'effort': self.effort}


def page_id(v):
    """The page's id of a chat as the tab said it: a non-empty string that is not NOID, else None."""
    return v if isinstance(v, str) and v and v != NOID else None


class PageMixin:
    """The tab's side of W (a mixin of webchat's WebchatProc): self.q (the jobs not ended, in order), self.jobs (all by
    number, kept a while so a late answer gets 410), self.conf, self.token."""

    def page_init(self):
        self.jobs, self.q, self.jn = {}, [], 0
        self.polling, self.last_seen, self.last_give, self.last_end = 0, 0.0, 0.0, 0.0
        self.human = None        # the tab said a person is needed (code human): offline with this reason until it polls again
        srv = Server(('127.0.0.1', self.conf['port']), make_handler(self))
        self.http = srv
        threading.Thread(target=srv.serve_forever, kwargs={'poll_interval': 0.2}, daemon=True).start()
        return srv.server_address[1]

    def page_down(self):
        try:
            self.http.shutdown()
            self.http.server_close()
        except OSError:
            pass

    def online(self):
        return self.polling > 0 or time.time() - self.last_seen < ONLINE_GRACE

    def offline_why(self):
        """None when the tab is there; else why not (English, one line: the second line of W/webchat/status)."""
        with self.cv:
            if self.human:
                return f'the tab said a person is needed: {self.human}'
            if self.online():
                return None
            if not self.last_seen:
                return 'no tab has polled since W started'
            return f'no tab is polling (the last one ended at {ts(self.last_seen)})'

    def end_job(self, job, rc, text, page=None):
        """cv held. The job ends with exit code rc (and a text: the answer for 0, the reason else); what W keeps of
        it is job_ended's (wcsession). A send to the sender's current conversation that the page says is gone (4) is
        not ended: it goes back in line to open a new one (requeue_gone, wcsend; "send's exit codes": no 4 then)."""
        if job.result is not None:
            return
        if rc == 4 and self.requeue_gone(job):
            return
        if job.state == 'given' and rc not in (0, 4, 5) and not job.cancel:
            job.cancel = 'ended'
        if job.given_at is not None and job.op != 'reload':
            self.last_end = time.time()      # "gap" counts from here (wcsend pick); a reload is exempt
        job.state = 'done'
        job.result = {'rc': rc, 'text': text, 'page': page if page is not None else job.seen}
        if job in self.q:
            self.q.remove(job)
        self.job_ended(job)
        self.cv.notify_all()

    def busy_sessions(self):
        return {j.sid for j in self.q if j.state == 'given' and j.sid}

    # ----- the requests of the tab -----
    def t_next(self, wait, gone_poller, q=None):
        end = time.time() + min(max(wait, 0), MAX_WAIT)
        with self.cv:
            self.tab_said(q or {})       # wcreload: the script's version, ops and load
            self.polling += 1
            self.last_seen = time.time()
            self.human = None
            try:
                while True:
                    if gone_poller():
                        return 204, None
                    j = self.pick()
                    if j is not None:
                        if j.resume:
                            j.resume = False
                            d = dict(j.for_tab(self.conf['limit']), resumed=True)
                        else:
                            d = j.for_tab(self.conf['limit'])     # before the job is taken: a failure here must not leave it given
                            j.state, j.given_at = 'given', time.time()
                            self.last_give = j.given_at
                        j.last_beat = time.time()
                        self.cv.notify_all()
                        return 200, d
                    left = end - time.time()
                    if left <= 0:
                        return 204, None
                    self.cv.wait(min(left, 0.2))
            finally:
                self.polling -= 1
                self.last_seen = time.time()
                self.status_changed()

    def t_beat(self, body, ms):
        with self.cv:
            self.last_seen = time.time()
            j = self.jobs.get(body.get('id'))
            if j is not None and j.state == 'given':
                j.last_beat = time.time()
                ph = body.get('phase')
                if ph in ('opening', 'typing', 'sent'):
                    j.phase = ph
                if page_id(body.get('conv')):
                    j.seen = body['conv']
                if ph == 'sent' or j.seen:
                    self.job_opened(j)       # "Conversation": W records a new one as soon as it is on the page
                q = body.get('quiet')
                if isinstance(q, (int, float)) and not isinstance(q, bool) and q > 0:
                    j.quiet_until = max(j.quiet_until, time.time() + min(q, MAX_QUIET))
                if ph == 'opening':
                    j.resume = True
                    j.quiet_until = max(j.quiet_until, time.time() + min(q or 30, MAX_QUIET))
        time.sleep(min(max(ms, 0), 2000) / 1000.0)
        with self.cv:
            self.last_seen = time.time()
            if j is None:
                return 200, {'cancel': False}
            if j.state == 'given':
                j.last_beat = time.time()
            if j.cancel or j.state == 'done':
                j.told = True
                self.cv.notify_all()
                return 200, {'cancel': True, 'why': j.cancel or 'done'}
            return 200, {'cancel': False}

    def t_answer(self, body):
        with self.cv:
            self.last_seen = time.time()
            j = self.jobs.get(body.get('id'))
            if j is None or j.state != 'given':
                if j is not None:
                    j.told = True
                self.cv.notify_all()
                return 410, {'error': f'job {body.get("id")} is not open any more'}
            j.told = True
            page = page_id(body.get('conv'))
            if j.op == 'send' and isinstance(body.get('text'), str):
                self.end_job(j, 0, body['text'], page)
            elif j.op in ('rm', 'reload') and body.get('ok') is True:
                self.end_job(j, 0, '', page)
            else:
                err = str(body.get('error') or 'the tab gave no answer and no error')
                code = body.get('code')
                rc = CODES.get(code, 3 if j.phase == 'sent' else 1)
                if j.op == 'send' and j.phase == 'sent' and rc in (2, 4, 5):      # those say "not sent", and it was
                    rc, j.gone = 3, code == 'gone'
                if code == 'human':
                    self.human = ' '.join(err.split())[:200]
                self.end_job(j, rc, err, page)
            self.status_changed()
        return 200, {'ok': True}

    def t_status(self):
        with self.cv:
            return 200, {'script': 'online' if self.online() else 'offline', 'polling': self.polling,
                         'last_seen_s': round(time.time() - self.last_seen, 1) if self.last_seen else None,
                         'waiting': sum(1 for j in self.q if j.state == 'waiting'),
                         'running': sum(1 for j in self.q if j.state == 'given')}

    def sweep_jobs(self):
        """cv held: forget ended jobs after 10 minutes (a late answer for one gets 410 then too)."""
        now = time.time()
        for n in [n for n, j in self.jobs.items() if j.state == 'done' and now - j.t0 > 600]:
            del self.jobs[n]


def make_handler(w):
    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        timeout = CONN_IDLE      # a socket read or write stuck this long ends the connection (a long poll writes nothing until it answers)

        def log_message(self, fmt, *a):      # no access log
            pass

        def send(self, st, obj):
            data = b'' if obj is None else json.dumps(obj, ensure_ascii=False).encode('utf-8')
            try:
                self.send_response(st)
                if obj is not None:
                    self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass

        def allowed(self):
            port = self.server.server_address[1]
            if (self.headers.get('Host') or '').lower() not in (f'127.0.0.1:{port}', f'localhost:{port}'):
                self.send(403, {'error': 'Host must be 127.0.0.1 or localhost with this port'})     # a page whose name was rebound to us
                return False
            got = self.headers.get('X-Aos-Bridge')
            if not got or not w.token or not secrets.compare_digest(got.encode(), w.token.encode()):
                self.send(403, {'error': 'missing or wrong X-Aos-Bridge header'})
                return False
            return True

        def body(self):
            n = int(self.headers.get('Content-Length') or 0)
            if n < 0:
                raise ValueError('negative Content-Length')
            if n > MAX_BODY:
                raise ValueError(f'body over {MAX_BODY} bytes')
            obj = aos_json.loads((self.rfile.read(n) if n else b'{}').decode('utf-8'))
            if not isinstance(obj, dict):
                raise ValueError('body is not a JSON object')
            return obj

        def gone_poller(self):
            try:
                r, _, _ = select.select([self.connection], [], [], 0)
                return bool(r) and self.connection.recv(1, socket.MSG_PEEK) == b''
            except OSError:
                return True

        def do_OPTIONS(self):       # never allow a cross-origin preflight
            self.send(403, {'error': 'no'})

        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            q = urllib.parse.parse_qs(u.query)
            if not self.allowed():
                return
            try:
                if u.path == '/status':
                    return self.send(*w.t_status())
                if u.path == '/script/next':
                    return self.send(*w.t_next(float(q.get('wait', ['25'])[0]), self.gone_poller, q))
            except Exception as e:      # noqa: BLE001 -- one bad request must not stop W
                w.log(f'BUG in GET {u.path}: {type(e).__name__}')
                return self.send(500, {'error': 'internal error'})
            self.send(404, {'error': f'no {u.path}'})

        def do_POST(self):
            u = urllib.parse.urlsplit(self.path)
            q = urllib.parse.parse_qs(u.query)
            if not self.allowed():
                return
            try:
                body = self.body()
            except (ValueError, UnicodeDecodeError) as e:
                return self.send(400, {'error': f'bad request: {e}'})
            try:
                if u.path == '/script/beat':
                    return self.send(*w.t_beat(body, float(q.get('ms', ['0'])[0])))
                if u.path == '/script/answer':
                    return self.send(*w.t_answer(body))
                if u.path == '/script/log':
                    w.log('script: ' + ' '.join(str(body.get('line', '')).split())[:300])
                    return self.send(200, {'ok': True})
            except Exception as e:      # noqa: BLE001
                w.log(f'BUG in POST {u.path}: {type(e).__name__}')
                return self.send(500, {'error': 'internal error'})
            self.send(404, {'error': f'no {u.path}'})
    return H


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, *a, **k):
        self.slots = threading.BoundedSemaphore(CONN_MAX)
        super().__init__(*a, **k)

    def process_request(self, request, client_address):
        """At most CONN_MAX connections at once (each holds a thread); one more is closed at once."""
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()
