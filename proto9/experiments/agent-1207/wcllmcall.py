# wcllmcall.py: the calls webchat-llm makes on a webchat proc W (wca 0.1.0 rule 12) -- one total budget (-t) shared by every call, limit, send (a new conversation, the paste once more on a 4), rm (its own 15 s), and the mapping of W's exit codes to the llm's (0 0, 1 1, 2 2, 3 1, 4 retry, 5 5; 124, 125, 126, 127 and anything else 1).
import json
import time

from aoscaller import call_capture

RM_CAP = 15


class Budget:
    def __init__(self, total):
        self.end = time.time() + total

    def left(self):
        return self.end - time.time()


def call(w, argv, data, budget, cap=None):
    """-> (rc, text): one call on W within the budget (and cap); a call that cannot be made is 1 with the reason."""
    t = budget.left() if cap is None else min(cap, budget.left())
    if t <= 0:
        return 1, 'no time left in the total budget (-t)'
    try:
        rc, text = call_capture(w, argv, data, timeout=t)
    except Exception as e:      # the call machinery itself broke
        return 1, f'cannot call {w}: {type(e).__name__}'
    if rc in (124, 125, 126, 127) or rc < 0:
        return 1, f'cannot call the webchat proc: {text.strip()[:200] or rc}'
    return rc, text.strip()


def page_limit(w, budget):
    """-> (rc, limit): limit is an int, or None when W has none ("-")."""
    rc, text = call(w, ['webchat', 'limit'], b'', budget, 10)
    if rc != 0:
        return 1, text
    if text == '-':
        return 0, None
    try:
        return 0, int(text)
    except ValueError:
        return 1, f'webchat limit gave something that is not a number: {text[:80]}'


def send_new(w, prompt, model, effort, budget, rm_half=True):
    """Open a new conversation with the whole prompt. -> (rc, conv, text-or-reason); rc is the llm's code. A 4 opens
    a new one once more (rule 12); a 3 is 1 with conv = the half-made conversation, taken off if there is time and
    rm_half (the one-shot kind; a wca keeps it in its record and takes it off after the next one, rule 8)."""
    for _ in range(2):
        argv = ['webchat', 'send', '-j', '-t', f'{max(budget.left() - 1, 1):.1f}']
        argv += ['--model', model] if model else []
        argv += ['--effort', effort] if effort else []
        rc, text = call(w, argv, prompt.encode('utf-8'), budget, budget.left() + 3)
        if rc == 0:
            try:
                d = json.loads(text.splitlines()[-1])
                return 0, str(d['conv']), str(d['text'])
            except (ValueError, KeyError, IndexError, TypeError):
                return 1, None, 'webchat send gave an answer that is not {"conv", "text"}'
        if rc == 4:
            continue
        if rc == 3:
            cid = text.splitlines()[-1] if text.splitlines() else ''
            if cid and rm_half and budget.left() > 1:
                rm(w, cid, budget)
            return 1, cid or None, text
        return {2: 2, 5: 5}.get(rc, 1), None, text
    return 1, None, text


def rm(w, conv, budget):
    """-> None when W took the conversation off the page, else why not (the caller makes a warning of it)."""
    rc, text = call(w, ['webchat', 'rm', conv], b'', budget, RM_CAP)
    return None if rc == 0 else f'could not take the conversation off the page (exit {rc})'
