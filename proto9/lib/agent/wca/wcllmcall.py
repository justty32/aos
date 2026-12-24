# wcllmcall.py: the calls webchat-llm makes on a webchat proc W, and W's exit codes mapped to the llm's.
# "The adapter's exit codes" in aos-spec/agent/wca/exit. One total budget (-t) shared by every call, limit, send --new or --throwaway
# (a new session, the paste once more on a 4; W takes the old or this one off the page, the transfer never calls rm), and
# the mapping of W's exit codes to the llm's (0 0, 1 1, 2 2, 7 1, 4 retry, 5 5, 6 6; 124, 125, 126, 127 and anything else 1).
import json
import time

from aos_caller import req_capture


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
        rc, text = req_capture(w, argv, data, timeout=t)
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


def send_open(w, prompt, how, budget, frm=None, model=None, effort=None, keep=False):
    """Open a session with the whole prompt: how is "--new" (a wca's; W takes its old one off once this one answered; keep: it stays)
    or "--throwaway" (W takes this one off after its answer; keep: send --keep leaves it); "Old conversations are not
    kept" and "Model calls that are not a round" in aos-spec/agent/wca. frm: --from, who it is done for ("Give a name
    when sending to W"). -> (rc, session id or None, text-or-reason, went): rc is the llm's code (W's 7 is 1, a 4 opens
    once more, "The adapter's exit codes"); went: the prompt went into the page (W's 0 or 7)."""
    for _ in range(2):
        argv = ['webchat', 'send', how, '-j', '-t', f'{min(max(budget.left() - 1, 1), 1e9):.1f}']
        argv += ['--from', frm] if frm else []
        argv += ['--keep'] if keep else []
        argv += ['--model', model] if model else []
        argv += ['--effort', effort] if effort else []
        rc, text = call(w, argv, prompt.encode('utf-8'), budget, budget.left() + 3)
        if rc == 0:
            try:
                d = json.loads(text.splitlines()[-1])
                return 0, str(d['session']), str(d['text']), True
            except (ValueError, KeyError, IndexError, TypeError):
                return 1, None, 'webchat send gave an answer that is not {"session", "text"}', True
        if rc == 4:
            continue
        if rc == 7:
            return 1, None, text, True
        return {2: 2, 5: 5, 6: 6}.get(rc, 1), None, text, False
    return 1, None, text, False
