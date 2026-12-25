# llmksend.py: the llm kernel sending a call to its model (the ledger: llmkledger)
# -- another llm (a root and its argv, the key in its env; its 2, 3 and 5 passed back) or an OpenAI-format URL asked by
# L itself through oaicli ("Model list" in aos-spec/llm/kernel, "Masking keys" and
# "Keys for another llm" in aos-spec/llm/kernel/key).
import json, re

import aos_lib as L
import aos_later
import oaicli as C
import oailib as O
import oaimedia as M
from oaimask import mask      # "Masking keys" in aos-spec/llm/kernel/key (the name kept here for those who import it)
from llmkbase import TAIL, Bad
from llmkledger import LedgerMixin     # ledger and tokens moved there; LLMPart still gets them through SendMixin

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


def flag_model(words):
    """The model another llm's argv (after the program) names: the value of --model or -m ("argv: which model" in aos-spec/llm)."""
    for i, w in enumerate(words):
        if w.startswith('--model='):
            yield w[len('--model='):]
        elif w in ('--model', '-m') and i + 1 < len(words):
            yield words[i + 1]


def own_name(text, real, name):
    """A failure's text with the upstream's real name, as a whole word (not inside a longer one), as L's own name ("Model names"
    in aos-spec/llm/kernel/main). Never for an answer."""
    if not real or real == name:
        return text
    return re.sub(r'(?<![\w-])(?<!\w\.)' + re.escape(real) + r'(?![\w-])(?![.:/]\w)', lambda _: name, text)


class SendMixin(LedgerMixin):
    """Sending to the model, the ledger (a mixin of llmkpart.LLMPart)."""

    # ----- sending it to the model -----
    def redact(self, s, m):
        """m: the record of the model as its call came in (llmkpart.call), its key with it."""
        k = m.get('key')
        return mask(s, k) if k else s

    def hide_real(self, text, m, words):
        """A failure's text of a model behind another llm: the names its argv gives (words: after "$" words were replaced)."""
        for real in [*flag_model(words[1:]), *flag_model(m['llm'][1:])]:
            text = own_name(text, real, m['name'])
        return text

    def failed(self, name, rc, printed, code=1):
        lines = printed.rstrip('\n').split('\n') if printed.strip() else []
        more = '' if len(lines) <= TAIL else f'\n({len(lines) - TAIL} more lines not shown)'
        return code, self.fail_text(f'model "{name}" failed (exit {rc})' + (':\n' + '\n'.join(lines[:TAIL]) + more if lines else ''))

    def openai_msgs(self, m, req, share=None):
        """A model L asks itself ("openai"): the messages, converted before the call is queued; images through oaimedia
        when it is recorded as taking them. An image that cannot go raises Bad (2, not in the ledger: tokens.md). None for
        a model behind another llm: that one gets the paths and opens them itself, so they are only judged here. share
        (llmkbody.Share): the picture files read here are counted in it; not sent after all, they are given back."""
        if not m['openai']:
            why = M.why_not(req) if 'image' in m['media'] else ''
            if why:
                raise Bad(f'model "{m["name"]}": {why}')
            return None
        had = share.n if share else 0
        try:
            return O.to_messages(req, M.contents(share and share.take) if 'image' in m['media'] else None)
        except O.MediaError as e:
            if share:
                share.back(share.n - had)
            raise Bad(f'model "{m["name"]}": {M.refused(e, 0)}')

    def send(self, m, fl, raw, req, cancel, msgs=None, note=None):
        """-> (rc, text). note (a dict, the queue entry): 'outcome' and 'cls' are put in it for the notices (llmknmix):
        unreachable, timeout, failed (cls too fast, HTTP <status>, other); nothing when the model's side answered.
        'unsent' is put in it when the model's program could not be started (the ledger line says so)."""
        note = {} if note is None else note
        name = m['name']
        if m['openai']:          # its English is L's own already (the key as ***): not wrapped again
            rc, text = self.ask_openai(m, fl, req, cancel, msgs, note)
            return rc, self.redact(text, m)
        argv = list(m['llm'][1:])
        for k, v in fl.items():
            argv += ['--' + k.replace('_', '-'), str(v)]
        env = self.base_env()      # without the carrier's AOS_PROC_SELF, AOS_KERNEL (llmkpart)
        if m.get('key'):
            env[m['key_to_env']] = m['key']      # "Keys for another llm" in aos-spec/llm/kernel/key: a self-executed model gets the key in its env
        ns, words = {}, list(m['llm'])
        try:      # "Words with $" in aos-spec/base/req: replaced now from L's own env (not the key added for it)
            words = aos_later.replace(list(m['llm'])) + argv[len(m['llm']) - 1:]     # the flags L adds go after, as given
        except aos_later.CannotCall as e:
            ns['why'] = str(e)
        else:
            rc, text = L.run_capture(words[0], words[1:], raw, timeout=m['timeout'], cancel=cancel, env=env,
                                      procs=self.children, nostart=ns)
        if 'why' in ns:      # nothing was started (CannotCall, run_capture's nostart): the model never got the call
            note['outcome'], note['unsent'] = 'unreachable', True
            why = self.hide_real(self.redact(ns['why'], m), m, words)
            return 1, self.fail_text(f'model "{name}" could not be called ({why})')
        if cancel.is_set():
            return 1, ''
        if rc == 124:
            note['outcome'] = 'timeout'
            return 1, self.fail_text(f'model "{name}" failed: no reply in {m["timeout"]:g} s')
        text = self.redact(text, m)
        if rc in (0, 3, 5):       # 3 passed back as it is ("llm call exit codes" in aos-spec/llm/kernel); 5 too, with its stdout, no line from L (aos-spec/llm/kernel/impl)
            return rc, text
        if rc != 2:      # 2: the call was wrong, not the model's side failing
            note['outcome'], note['cls'] = behind_class(text)
        return self.failed(name, rc, self.hide_real(text, m, words), 2 if rc == 2 else 1)      # 2 from behind: the call is wrong, passed back

    def ask_openai(self, m, fl, req, cancel, msgs, note):
        """L asks the upstream itself ("Model list" in aos-spec/llm/kernel) (an OpenAI-format chat completions endpoint) with oaicli's post and answer, the
        same error handling as the direct llms ("Model list" in aos-spec/llm/kernel/impl/main); images through oaimedia when the
        model is recorded as taking them. The key, when there is one, in the Authorization header only. Errors (a 429 "too
        fast" too, with its wait only when the upstream gives one) are 1; L does not try again ("L does not retry" in aos-spec/llm/kernel)."""
        name, o = m['name'], m['openai']
        key = m.get('key')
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
            why = own_name(self.redact(e.text, m), o['model'], name)
            return 1, self.fail_text(f'model "{name}" failed: {why}{note}')
        return 0, json.dumps(O.from_reply(full, msg), ensure_ascii=False)
