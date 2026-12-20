# oailib.py: the llm interface (aos-spec/llm: stdin {"system", "history", "tools"}, stdout {"text", "calls"}, extra "usage")
# <-> OpenAI chat completions, the text part: to_messages (a message with images goes only through the media function
# given, oaimedia.user_content; without one it raises MediaError), to_tools, from_reply. Used by llm/openai-text,
# llm/openai-image (both through oaicli) and llm-kernel (a model with "openai" in its record).
import json, re

NAME_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')       # what OpenAI takes as a function name


class MediaError(Exception):
    """A message whose images cannot go out: n = its place in history (counted from 1), why = which image and why."""

    def __init__(self, n, why, every=None):
        super().__init__(f'history message {n}: {why}')
        self.n, self.why = n, why
        self.every = every or [(n, why)]     # every message whose images cannot go, [(n, why), ...]: all told at once


def to_messages(req, media=None):
    """Our minimal format -> OpenAI chat messages. A tool entry with no matching call before it becomes a user line;
    a call with no result after it gets a "(no result)" tool message (OpenAI refuses either one as is). A user entry with
    "media" (a non-empty list) gets media(n, entry, text) as its content (oaimedia.user_content: words, then pictures); with
    no media function, or media on another role, it raises MediaError after looking at every entry (e.every: all at once)."""
    msgs, bad = [], []
    if req.get('system'):
        msgs.append({'role': 'system', 'content': req['system']})
    hist = req.get('history') or []
    open_calls = []            # ids of the last assistant's calls still waiting for a tool message

    def close_calls():
        for cid in open_calls:
            msgs.append({'role': 'tool', 'tool_call_id': cid, 'content': '(no result)'})
        open_calls.clear()
    for n, e in enumerate(hist, 1):
        role, text = e.get('role'), e.get('text') or ''
        if e.get('media') and media is None:
            bad.append((n, 'it carries images ("media") and this llm takes only text'))
            continue
        if e.get('media') and role != 'user':
            bad.append((n, f'{"an" if role == "assistant" else "a"} {role or "?"} message carries images (only a user message '
                           'can)'))
            continue
        if role == 'tool' and e.get('id') in open_calls:
            open_calls.remove(e['id'])
            msgs.append({'role': 'tool', 'tool_call_id': e['id'], 'content': text})
            continue
        close_calls()
        if role == 'assistant':
            m = {'role': 'assistant', 'content': text or None}
            calls = [c for c in e.get('calls') or [] if isinstance(c, dict)]
            if calls:
                m['tool_calls'] = []
                for i, c in enumerate(calls):
                    cid = str(c.get('id') or f'call_{len(msgs)}_{i}')
                    m['tool_calls'].append({'id': cid, 'type': 'function', 'function': {
                        'name': str(c.get('name') or '?'), 'arguments': json.dumps(c.get('args', {}), ensure_ascii=False)}})
                    open_calls.append(cid)
            elif m['content'] is None:
                m['content'] = ''
            msgs.append(m)
        elif role == 'tool':
            msgs.append({'role': 'user', 'content': f'[tool result {e.get("name") or e.get("id") or ""}]: {text}'})
        else:
            try:
                msgs.append({'role': 'user', 'content': media(n, e, text) if e.get('media') else text})
            except MediaError as ex:
                bad.append((ex.n, ex.why))
    close_calls()
    if bad:
        raise MediaError(bad[0][0], bad[0][1], bad)
    return msgs


def to_tools(tooldefs):
    out = []
    for td in tooldefs if isinstance(tooldefs, list) else []:
        name = td.get('name', '') if isinstance(td, dict) else None
        if not isinstance(name, str) or not NAME_RE.match(name):
            continue           # OpenAI would refuse the whole request
        out.append({'type': 'function', 'function': {'name': name, 'description': td.get('description', ''),
                                                     'parameters': td.get('inputSchema') or {'type': 'object'}}})
    return out


def from_reply(full, msg):
    """An OpenAI reply (the whole JSON and its choices[0].message) -> one llm reply {"text", "calls"?, "usage"?}: usage
    from prompt_tokens and completion_tokens, plus "cached" when the upstream says how many prompt tokens came from its cache
    ("The reply may carry other keys" in aos-spec/llm, "usage in the reply" in aos-spec/llm/kernel/tokens), the same
    number as "cache_read" too ("Five extra usage keys" in aos-spec/agent/tokens)."""
    calls = []
    for i, tc in enumerate(msg.get('tool_calls') or []):
        f = tc.get('function') or {}
        try:
            args = f.get('arguments') if isinstance(f.get('arguments'), dict) else json.loads(f.get('arguments') or '{}')
        except (ValueError, RecursionError):      # too deep to read too
            args = {'_unparsed_arguments': f.get('arguments')}   # the agent's schema check sends the error back
        calls.append({'id': tc.get('id') or f'call_{i}', 'name': f.get('name', ''), 'args': args})
    out = {'text': msg.get('content') or ''}
    if calls:
        out['calls'] = calls
    u = full.get('usage') if isinstance(full, dict) else None
    if isinstance(u, dict) and isinstance(u.get('prompt_tokens'), int) and isinstance(u.get('completion_tokens'), int):
        out['usage'] = {'in': u['prompt_tokens'], 'out': u['completion_tokens']}     # in: whatever OpenAI counts ("agent reads usage" in aos-spec/agent/tokens)
        c = (u.get('prompt_tokens_details') or {}).get('cached_tokens') if isinstance(u.get('prompt_tokens_details'), dict) else None
        if isinstance(c, int):      # the prompt tokens read from the cache: also cache_read ("agent keeps last and total" in aos-spec/agent/tokens adds it up)
            out['usage']['cached'] = c
            out['usage']['cache_read'] = c
    return out
