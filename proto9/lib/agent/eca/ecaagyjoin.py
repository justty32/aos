# ecaagyjoin.py: let offered agent messages join one off-screen Antigravity turn through ACP.
import json
import queue
import time

import ecainterject as I
import ecamedia as M


def join_prompt(a, sid, text, root):
    """Return the final stop reason, summed usage, and (time.time() it came, usage) pairs in response order."""
    prompts = []     # [rpc id, agent message id (None for the first prompt), result or None]
    sent, marked = set(), set()
    usage = None
    usage_rows = []

    def send(text, mid=None):
        rpc_id = a.request('session/prompt', {'sessionId': sid, 'prompt': [{'type': 'text', 'text': text}]})
        prompts.append([rpc_id, mid, None])
        sent.add(mid)

    def look():
        for mid, item in I.offers(root):
            if mid not in sent:
                send(M.block_of(item), mid)
                return True
        return False

    def mark(mid):
        if mid is not None and mid not in marked:
            I.mark(root, mid)
            marked.add(mid)

    I.listen(root)
    send(text)
    closed = False
    last = time.monotonic()
    while True:
        try:
            m = a.q.get(timeout=I.POLL)
        except queue.Empty:
            response = None
        else:
            if m is None:
                raise RuntimeError('agy acp ended during session/prompt')
            response = a.handle(m)
        if response is not None:
            for k, prompt in enumerate(prompts):
                if prompt[0] != response.get('id') or prompt[2] is not None:
                    continue
                if 'error' in response:
                    try:
                        a.send({'jsonrpc': '2.0', 'method': 'session/cancel', 'params': {'sessionId': sid}})
                    except OSError:
                        pass  # Keep the prompt error if agy has already closed stdin.
                    raise RuntimeError(f'session/prompt: {json.dumps(response["error"], ensure_ascii=False)[:500]}')
                result = prompt[2] = response.get('result') or {}
                came = time.time()
                mark(prompt[1])
                # agy does not echo a prompt; the previous prompt's result acknowledges its successor.
                if k + 1 < len(prompts):
                    mark(prompts[k + 1][1])
                u = result.get('usage')
                if isinstance(u, dict):
                    usage_rows.append((came, u))
                    if usage is None:
                        usage = {}
                    for key, n in u.items():
                        if type(n) is int:
                            usage[key] = usage.get(key, 0) + n
                break
        if all(prompt[2] is not None for prompt in prompts):
            if not closed:
                I.close(root)
                closed = True
                if look():     # An offer made just before closing is still part of this turn.
                    continue
            return prompts[-1][2].get('stopReason'), usage, usage_rows
        now = time.monotonic()
        if not closed and now - last >= I.POLL:
            last = now
            mid = prompts[-1][1]
            if mid is None or mid in marked:
                look()
