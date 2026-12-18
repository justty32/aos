# llmksend.py: the llm kernel sending a call to its model and keeping the ledger 
# -- another llm (a root and its argv, the key in its env; its 2, 3 and 5 passed back) or an OpenAI-format URL asked by
# L itself through oaicli ("Model list" in aos-spec/llm/kernel, "Masking keys" and
# "Keys for another llm" in aos-spec/llm/kernel/key), the ledger and llm tokens (aos-spec/llm/kernel/tokens).
import json, os, re, time

import aoslib as L
import aoslater
import oaicli as C
import oailib as O
import oaimedia as M
from llmkbase import TAIL, Bad, utc_day

# What an llm behind a name (openai-text and its kin, through oaicli) printed first, after "<program>: ", told apart for
# the notices by these fixed words of oaicli's only; nothing of the text is kept (outcome, class).
BEHIND = [(re.compile(r'(cannot reach|no connection to) '), 'unreachable', None),
          (re.compile(r'no answer from '), 'timeout', None),
          (re.compile(r'(its upstream|\S+) says too fast \(HTTP 429\)'), 'failed', 'too fast'),
          (re.compile(r'HTTP ([1-5]\d\d) from '), 'failed', 'HTTP')]
PROG_RE = re.compile(r'^[\w.-]+: ')


def behind_class(text):
    """A failed llm's stdout -> (outcome, class) for the notices: unreachable, timeout, or failed with too fast,
    HTTP <status> or other."""
    first = PROG_RE.sub('', (text or '').lstrip().split('\n', 1)[0], count=1)
    for r, outcome, cls in BEHIND:
        m = r.match(first)
        if m:
            return outcome, (f'HTTP {m.group(1)}' if cls == 'HTTP' else cls)
    return 'failed', 'other'


STR_RE = re.compile(r'"(?:[^"\\]|\\.)*"', re.S)      # a JSON string as it stands, quotes and escapes in it
DEEP = json.dumps('(reply not shown: too deeply nested to mask its key)')


def mask(s, key):
    """The key as *** ("Masking keys" in aos-spec/llm/kernel/key): where it stands as it is, and inside any string of a
    JSON text once decoded, where an escape ("abc\\u003123") hides it from the first. In a JSON text each string (or
    object key) that holds it once decoded is put back in its place masked; nothing else of the text changes (numbers,
    blanks, a key twice in one object: each string is looked at where it stands, nothing is read into a dict). A
    masked string keeps non-ASCII as it is, unless a lone surrogate is in it (then every one as \\u....). Text that
    is not JSON stays as it is. A text too deeply nested for the reader is looked at the same way; an escape in it that
    is not in a string that decodes leaves nothing of it going out (one line saying so): never a hidden key."""
    s = s.replace(key, '***')
    if '\\' not in s:         # no escape: each string decodes to what stands, already masked
        return s
    try:
        json.loads(s)
        deep = False
    except ValueError:
        return s
    except RecursionError:      # it may be JSON: its strings are looked at all the same, fail-safe
        deep = True
    bad = []

    def one(m):
        t = m.group(0)
        if '\\' not in t:
            return t
        try:
            x = json.loads(t)
        except ValueError:
            bad.append(t)
            return t
        if key not in x:
            return t
        x = x.replace(key, '***')
        y = json.dumps(x, ensure_ascii=False)
        try:
            y.encode('utf-8')
        except UnicodeEncodeError:
            y = json.dumps(x)
        return y
    out = STR_RE.sub(one, s)
    if deep and (bad or '\\' in STR_RE.sub('', s)):     # an escape outside the strings, or in one that does not
        return DEEP                                      # decode, could hide the key: not read as JSON, not shown
    return out


class SendMixin:
    """Sending to the model, the ledger (a mixin of llmkpart.LLMPart)."""

    # ----- sending it to the model -----
    def redact(self, s, model):
        k = self.keys.get(model)
        return mask(s, k) if k else s

    def failed(self, name, rc, printed, code=1):
        lines = printed.rstrip('\n').split('\n') if printed.strip() else []
        more = '' if len(lines) <= TAIL else f'\n({len(lines) - TAIL} more lines not shown)'
        return code, self.fail_text(f'model "{name}" failed (exit {rc})' + (':\n' + '\n'.join(lines[:TAIL]) + more if lines else ''))

    def openai_msgs(self, m, req):
        """A model L asks itself ("openai"): the messages, converted before the call is queued; images through oaimedia
        when it is recorded as taking them. An image that cannot go raises Bad (2, not in the ledger: tokens.md). None for
        a model behind another llm."""
        if not m['openai']:
            return None
        try:
            return O.to_messages(req, M.user_content if 'image' in m['media'] else None)
        except O.MediaError as e:
            raise Bad(f'model "{m["name"]}": {M.refused(e, 0)}')

    def send(self, m, fl, raw, req, cancel, msgs=None, note=None):
        """-> (rc, text). note (a dict, the queue entry): 'outcome' and 'cls' are put in it for the notices (llmknmix):
        unreachable, timeout, failed (cls too fast, HTTP <status>, other); nothing when the model's side answered."""
        note = {} if note is None else note
        name = m['name']
        if m['openai']:          # its English is L's own already (the key as ***): not wrapped again
            rc, text = self.ask_openai(m, fl, req, cancel, msgs, note)
            return rc, self.redact(text, name)
        argv = list(m['llm'][1:])
        for k, v in fl.items():
            argv += ['--' + k.replace('_', '-'), str(v)]
        env = self.base_env()      # without the carrier's AOS_PROC_SELF, AOS_KERNEL (llmkpart)
        if name in self.keys:
            env[m['key_to_env']] = self.keys[name]      # "Keys for another llm" in aos-spec/llm/kernel/key: a self-executed model gets the key in its env
        ns = {}
        try:      # "Words with $" in aos-spec/base/req: replaced now from L's own env (not the key added for it)
            words = aoslater.replace(list(m['llm'])) + argv[len(m['llm']) - 1:]     # the flags L adds go after, as given
        except aoslater.CannotCall as e:
            ns['why'] = str(e)
        else:
            rc, text = L.run_capture(words[0], words[1:], raw, timeout=m['timeout'], cancel=cancel, env=env,
                                      procs=self.children, nostart=ns)
        if 'why' in ns:
            note['outcome'] = 'unreachable'
            return 1, self.fail_text(f'model "{name}" could not be called ({self.redact(ns["why"], name)})')
        if cancel.is_set():
            return 1, ''
        if rc == 124:
            note['outcome'] = 'timeout'
            return 1, self.fail_text(f'model "{name}" failed: no reply in {m["timeout"]:g} s')
        text = self.redact(text, name)
        if rc in (0, 3, 5):       # 3 passed back as it is ("llm call exit codes" in aos-spec/llm/kernel); 5 too, with its stdout, no line from L (aos-spec/llm/kernel/impl)
            return rc, text
        if rc != 2:      # 2: the call was wrong, not the model's side failing
            note['outcome'], note['cls'] = behind_class(text)
        return self.failed(name, rc, text, 2 if rc == 2 else 1)      # 2 from behind: the call is wrong, passed back

    def ask_openai(self, m, fl, req, cancel, msgs, note):
        """L asks the upstream itself ("Model list" in aos-spec/llm/kernel) (an OpenAI-format chat completions endpoint) with oaicli's post and answer, the
        same error handling as the direct llms ("Model list" in aos-spec/llm/kernel/impl/main); images through oaimedia when the
        model is recorded as taking them. The key, when there is one, in the Authorization header only. Errors (a 429 "too
        fast" too, with its wait only when the upstream gives one) are 1; L does not try again ("L does not retry" in aos-spec/llm/kernel)."""
        name, o = m['name'], m['openai']
        key = self.keys.get(name)
        body = {'model': o['model'], 'messages': msgs}
        tools = O.to_tools(req.get('tools'))
        if tools:
            body['tools'] = tools
        for k, v in fl.items():
            body['reasoning_effort' if k == 'effort' else k] = v
        try:
            got = C.post(o['url'], body, key, m['timeout'], 'its upstream', cancel)
            if got is None:          # cut: the caller left or L is being killed
                return 1, ''
            full, msg = C.answer(got, key, 'its upstream')
        except C.Failed as e:      # the upstream answered with an error: which messages carried images, as the direct llms say
            note['outcome'], note['cls'] = (e.kind, None) if e.kind in ('unreachable', 'timeout') else ('failed', e.kind)
            note = M.media_note(req.get('history') or [], 0) if e.heard else ''
            return 1, self.fail_text(f'model "{name}" failed: {self.redact(e.text, name)}{note}')
        return 0, json.dumps(O.from_reply(full, msg), ensure_ascii=False)

    # ----- the ledger (aos-spec/llm/kernel/tokens) -----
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
            s += f'({bad} bad lines skipped)\n'      # "llm tokens" in aos-spec/llm/kernel/tokens, word for word (1 too)
        tot = [sum(r[k] for r in rows.values()) for k in range(3)]
        return s + f'total\t-\t{tot[0]}\t{tot[1]}\t{tot[2]}\n'
