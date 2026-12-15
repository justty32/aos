# oailib.py: the llm interface (llm.md: stdin {"system", "history", "tools"}, stdout {"text", "calls"}, extra "usage") <-> OpenAI chat completions, shared by llm/litellm (the agent's adapter to the local LiteLLM proxy) and llm-kernel (a model the llm kernel asks itself, llm kernel rule 1): to_messages (a user entry with "media" becomes words + data-URL pictures; MediaError when one cannot go), to_tools, from_reply.
import base64, json, re

MIMES = ('image/png', 'image/jpeg', 'image/gif', 'image/webp')       # the four kinds of picture (agent rule 62)
NAME_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')       # what OpenAI takes as a function name


class MediaError(Exception):
    """A picture that cannot go out: n = the history entry (counted from 1, as "history ls" shows it), why = which one and why."""

    def __init__(self, n, why, every=None):
        super().__init__(f'history entry {n}: {why}')
        self.n, self.why = n, why
        self.every = every or [(n, why)]     # every entry whose pictures cannot go, [(n, why), ...]: all told at once


def user_content(n, e, text):
    """The content of a user entry that carries media: the words (when there are any), then each picture as a data URL."""
    media = e['media']
    if not isinstance(media, list) or not media:
        raise MediaError(n, '"media" is not a list of pictures')
    parts = [{'type': 'text', 'text': text}] if text else []
    for k, it in enumerate(media, 1):
        who = f'picture {k}' + (f' ({it["name"]})' if isinstance(it, dict) and it.get('name') else '')
        if not isinstance(it, dict) or it.get('type') != 'image' or not isinstance(it.get('path'), str):
            raise MediaError(n, f'{who} is not an image item')
        if it.get('mime') not in MIMES:
            raise MediaError(n, f'{who} has mime {it.get("mime")!r}, not one of {", ".join(MIMES)}')
        try:
            with open(it['path'], 'rb') as fh:
                data = fh.read()
        except OSError as ex:
            raise MediaError(n, f'{who} cannot be read ({type(ex).__name__}: {ex.strerror or ex})')
        parts.append({'type': 'image_url', 'image_url': {'url': f'data:{it["mime"]};base64,' + base64.b64encode(data).decode()}})
    return parts


def to_messages(req):
    """Our minimal format -> OpenAI chat messages. A tool entry with no matching call before it becomes a user line;
    a call with no result after it gets a "(no result)" tool message (OpenAI refuses either one as is). A user entry with
    "media" gets a content list (words, then pictures); a picture that cannot go (or media on another role) raises MediaError,
    after looking at every entry (e.every: all of them told at once)."""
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
        if e.get('media') and role != 'user':
            bad.append((n, f'a {role or "?"} entry carries pictures (only a user entry can)'))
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
                msgs.append({'role': 'user', 'content': user_content(n, e, text) if e.get('media') else text})
            except MediaError as ex:
                bad.append((ex.n, ex.why))
    close_calls()
    if bad:
        raise MediaError(bad[0][0], bad[0][1], bad)
    return msgs


def to_tools(tooldefs):
    out = []
    for td in tooldefs or []:
        name = td.get('name', '')
        if not NAME_RE.match(name):
            continue           # OpenAI would refuse the whole request
        out.append({'type': 'function', 'function': {'name': name, 'description': td.get('description', ''),
                                                     'parameters': td.get('inputSchema') or {'type': 'object'}}})
    return out


def from_reply(full, msg):
    """An OpenAI reply (the whole JSON and its choices[0].message) -> one llm reply {"text", "calls"?, "usage"?}: usage
    from prompt_tokens and completion_tokens, plus "cached" when the proxy says how many prompt tokens came from its cache
    (llm rule 7, agent rule 38, llm kernel rule 11), the same number as "cache_read" too (agent rule 38, 0.11.0)."""
    calls = []
    for i, tc in enumerate(msg.get('tool_calls') or []):
        f = tc.get('function') or {}
        try:
            args = json.loads(f.get('arguments') or '{}')
        except ValueError:
            args = {'_unparsed_arguments': f.get('arguments')}   # the agent's schema check sends the error back
        calls.append({'id': tc.get('id') or f'call_{i}', 'name': f.get('name', ''), 'args': args})
    out = {'text': msg.get('content') or ''}
    if calls:
        out['calls'] = calls
    u = full.get('usage') if isinstance(full, dict) else None
    if isinstance(u, dict) and isinstance(u.get('prompt_tokens'), int) and isinstance(u.get('completion_tokens'), int):
        out['usage'] = {'in': u['prompt_tokens'], 'out': u['completion_tokens']}     # in: whatever OpenAI counts (rule 38)
        c = (u.get('prompt_tokens_details') or {}).get('cached_tokens') if isinstance(u.get('prompt_tokens_details'), dict) else None
        if isinstance(c, int):      # the prompt tokens read from the cache: also cache_read (agent rule 39 adds it up)
            out['usage']['cached'] = c
            out['usage']['cache_read'] = c
    return out
