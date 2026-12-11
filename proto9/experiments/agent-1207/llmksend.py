# llmksend.py: the llm kernel sending a call to its model and keeping the ledger (from llm-kernel, 12-09: the 300-line limit) -- another llm (a root and its argv, the key in its env) or an OpenAI-style URL asked by L itself (llm kernel rules 1, 5, 8, 9; keys replaced by ***), the ledger and llm tokens (rules 11-14).
import http.client, json, os, socket, threading, time, urllib.parse

import aoslib as L
import oailib as O
from llmkbase import TAIL, utc_day


class SendMixin:
    """Sending to the model, the ledger (a mixin of llm-kernel's LLMKernel)."""

    # ----- sending it to the model (rules 1, 5, 8, 9) -----
    def redact(self, s, model):
        k = self.keys.get(model)
        return s.replace(k, '***') if k else s

    def failed(self, name, rc, printed):
        lines = printed.rstrip('\n').split('\n') if printed.strip() else []
        more = '' if len(lines) <= TAIL else f'\n({len(lines) - TAIL} more lines not shown)'
        return 1, self.fail_text(f'model "{name}" failed (exit {rc})' + (':\n' + '\n'.join(lines[:TAIL]) + more if lines else ''))

    def send(self, m, fl, raw, req, cancel):
        name = m['name']
        if m['openai']:
            rc, text = self.ask_openai(m, fl, req, cancel)
        else:
            argv = list(m['llm'][1:])
            for k, v in fl.items():
                argv += ['--' + k.replace('_', '-'), str(v)]
            env = dict(os.environ)
            if name in self.keys:
                env[m['key_to_env']] = self.keys[name]      # rule 9: a self-executed model gets the key in its env
            ns = {}
            rc, text = L.run_capture(m['llm'][0], argv, raw, timeout=m['timeout'], cancel=cancel, env=env,
                                      procs=self.children, nostart=ns)
            if 'why' in ns:
                return 1, self.fail_text(f'model "{name}" could not be called ({self.redact(ns["why"], name)})')
            if cancel.is_set():
                return 1, ''
            if rc == 124:
                return 1, self.fail_text(f'model "{name}" failed: no reply in {m["timeout"]:g} s')
        text = self.redact(text, name)
        if rc == 0 or rc == 3:       # rule 5: 3 is passed back as it is
            return rc, text
        return self.failed(name, rc, text)

    def ask_openai(self, m, fl, req, cancel):
        """rule 1: L asks the upstream itself (OpenAI chat completions); the key, when there is one, in the Authorization
        header only. HTTP errors (429 "too fast" too) are 1; L does not try again (rule 5)."""
        name, o = m['name'], m['openai']
        try:
            msgs = O.to_messages(req)
        except O.MediaError as e:
            return 1, self.fail_text(f'model "{name}": cannot send the picture of history entry {e.n}: {e.why}')
        body = {'model': o['model'], 'messages': msgs}
        tools = O.to_tools(req.get('tools'))
        if tools:
            body['tools'] = tools
        for k, v in fl.items():
            body['reasoning_effort' if k == 'effort' else k] = v
        u = urllib.parse.urlsplit(o['url'])
        cls = http.client.HTTPSConnection if u.scheme == 'https' else http.client.HTTPConnection
        res = {}

        def go():
            try:
                conn = cls(u.hostname, u.port, timeout=m['timeout'])
                res['conn'] = conn
                h = {'Content-Type': 'application/json'}
                if name in self.keys:
                    h['Authorization'] = 'Bearer ' + self.keys[name]
                conn.request('POST', u.path + (('?' + u.query) if u.query else ''),
                             json.dumps(body, ensure_ascii=False).encode(), h)
                r = conn.getresponse()
                res['status'], res['body'] = r.status, r.read()
            except (OSError, http.client.HTTPException) as e:
                res['err'] = f'{type(e).__name__}: {e}'
            finally:
                res['done'] = True
        t = threading.Thread(target=go, daemon=True)
        t.start()
        while t.is_alive():
            if cancel.wait(0.05):
                c = res.get('conn')
                try:
                    c.sock.shutdown(socket.SHUT_RDWR)
                except (OSError, AttributeError):
                    pass
                t.join(2)
                return 1, ''
        if 'err' in res:
            return 1, self.fail_text(f'model "{name}" failed: cannot reach its upstream ({self.redact(res["err"], name)})')
        detail = res['body'].decode('utf-8', 'replace')
        if res['status'] != 200:
            return 1, self.fail_text(f'model "{name}" failed: HTTP {res["status"]} from its upstream: '
                                     f'{self.redact(" ".join(detail.split())[:500], name)}')
        try:
            full = json.loads(detail)
            msg = full['choices'][0]['message']
        except (ValueError, KeyError, IndexError, TypeError):
            return 1, self.fail_text(f'model "{name}" failed: not a chat completions reply: '
                                     f'{self.redact(detail[:300], name)}')
        return 0, json.dumps(O.from_reply(full, msg), ensure_ascii=False)

    # ----- the ledger (rules 11-14) -----
    def ledger(self, row, t0, usage, rc):
        ok = isinstance(usage, dict) and all(isinstance(usage.get(k), int) and not isinstance(usage.get(k), bool)
                                             and usage[k] >= 0 for k in ('in', 'out'))
        now = time.time()
        d = {'t': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now)), 'from': row['from'], 'preset': row['preset'],
             'model': row['model'], 'in': usage['in'] if ok else None, 'out': usage['out'] if ok else None,
             'sec': round(now - t0, 3), 'rc': rc}
        ld = os.path.join(self.dir, 'ledger')
        with self.ledger_lock:
            os.makedirs(ld, exist_ok=True)
            fd = os.open(os.path.join(ld, utc_day(now)), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, (json.dumps(d, ensure_ascii=False) + '\n').encode())
            finally:
                os.close(fd)

    def tokens(self, day):
        rows, bad = {}, 0
        try:
            with open(os.path.join(self.dir, 'ledger', day), encoding='utf-8', errors='replace') as fh:
                lines = fh.read().splitlines()
        except OSError:
            lines = []
        num = lambda v: v is None or (isinstance(v, int) and not isinstance(v, bool) and v >= 0)
        for x in lines:
            if not x.strip():
                continue
            try:
                d = json.loads(x)
            except ValueError:
                d = None
            if not (isinstance(d, dict) and isinstance(d.get('model'), str) and isinstance(d.get('from'), str)
                    and num(d.get('in')) and num(d.get('out'))):
                bad += 1
                continue
            r = rows.setdefault((d['model'], d['from']), [0, 0, 0])
            r[0] += 1
            r[1] += d['in'] or 0
            r[2] += d['out'] or 0
        s = ''.join(f'{m}\t{f}\t{n}\t{i}\t{o}\n' for (m, f), (n, i, o) in sorted(rows.items()))
        if bad:
            s += f'({bad} bad lines skipped)\n'      # rule 13, word for word (1 too)
        tot = [sum(r[k] for r in rows.values()) for k in range(3)]
        return s + f'total\t-\t{tot[0]}\t{tot[1]}\t{tot[2]}\n'
