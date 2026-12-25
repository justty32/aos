# oailib.py: the llm interface (aos-spec/llm: stdin {"system", "history", "tools"}, stdout {"text", "calls"}, extra "usage")
# <-> OpenAI chat completions, the text part: walk (the items every vendor format is made from), to_messages (a message with
# images goes only through the media function given, oaimedia.contents(); without one it raises MediaError), to_tools,
# from_reply. Used by llm/openai-text, llm/openai-image (both through oaicli), llm/openai-image-gen (walk) and llm-kernel (a
# model with "openai" in its record).
import json, os, re, sys

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'base'))      # human-llm has no aos_path
import aos_json

NAME_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')       # what OpenAI takes as a function name


class MediaError(Exception):
    """A message whose images cannot go out: n = its place in history (counted from 1), why = which image and why."""

    def __init__(self, n, why, every=None):
        super().__init__(f'history message {n}: {why}')
        self.n, self.why = n, why
        self.every = every or [(n, why)]     # every message whose images cannot go, [(n, why), ...]: all told at once


PICS_NOTE = 'These are the images of your previous reply.'     # the words of the user message that follows an assistant message's images


def textless(history):
    """-> the numbers (counting from 1) of history objects without a string 'text' or non-empty 'media' or 'calls' lists."""
    return [n for n, e in enumerate(history, 1) if isinstance(e, dict) and not isinstance(e.get('text'), str)
            and not any(isinstance(e.get(k), list) and e[k] for k in ('media', 'calls'))]


def textless_why(ns):
    """-> the English reason for refusing the call, given a non-empty list of message numbers from textless."""
    what, verb = ('message', 'has') if len(ns) == 1 else ('messages', 'have')
    return (f'history {what} {", ".join(map(str, ns))} {verb} no "text" '
            '(a message is {"role", "text"}; "content" is not read): nothing was sent')


def shape_why(req):
    """The shape of a call's "system", "history" and "round" ("stdin" in aos-spec/llm/main) -> '' or the English why it is wrong.
    A "system" or "text" that is no string is refused, not handed on: a vendor's content part can name a file or an address."""
    if not isinstance(req.get('system'), (str, type(None))):
        return 'stdin "system" must be a string: nothing was sent'
    hist = req.get('history') or []
    if not isinstance(hist, list) or not all(isinstance(e, dict) for e in hist):
        return 'stdin "history" must be a list of messages (objects): nothing was sent'
    rnd = req.get('round')
    for what, entries in (('history message', hist), ('round item', rnd if isinstance(rnd, list) else [])):
        for n, e in enumerate(entries, 1):
            if not isinstance(e, dict):
                continue
            if not isinstance(e.get('text'), (str, type(None))):
                return f'{what} {n}: "text" must be a string (a vendor\'s content parts are not taken): nothing was sent'
            if not isinstance(e.get('calls') or [], list):
                return f'{what} {n}: "calls" must be a list: nothing was sent'
    ns = textless(hist)
    return textless_why(ns) if ns else ''


def walk(req, takes_media):
    """Our minimal format -> the items every vendor format is made from, one item for each chat message (so a call's made-up
    id counts the same everywhere): {"role": "system"|"user"|"assistant"|"tool"|"pics", ...}. A tool entry with no matching call
    before it becomes a user line; a call with no result after it gets a "(no result)" tool item (the vendors refuse either as
    is). An assistant entry with "media" gets a "pics" item (n, e) once its calls are answered: the vendor formats have no "the
    model's own image", so these go in a user message right after (aos-spec/llm/image-gen.md). -> (items, bad): bad lists
    [(n, why)] for the entries whose images cannot go (n counts from 1) before any file is read."""
    items, bad = [], []
    if req.get('system'):
        items.append({'role': 'system', 'text': req['system']})
    open_calls = []            # ids of the last assistant's calls still waiting for a tool item
    pend = []                  # [(n, entry)]: the assistant entry whose images wait for its calls' results

    def close_calls():
        for cid in open_calls:
            items.append({'role': 'tool', 'id': cid, 'text': '(no result)'})
        open_calls.clear()
        items.extend({'role': 'pics', 'n': n, 'e': e} for n, e in pend)
        pend.clear()
    for n, e in enumerate(req.get('history') or [], 1):
        role, text = e.get('role'), e.get('text') or ''
        if e.get('media') and not takes_media:
            bad.append((n, 'it carries images ("media") and this llm takes only text'))
            continue
        if e.get('media') and role not in ('user', 'assistant'):
            bad.append((n, f'a {role or "?"} message carries images (only a user or an assistant message can)'))
            continue
        if role == 'tool' and e.get('id') in open_calls:
            open_calls.remove(e['id'])
            items.append({'role': 'tool', 'id': e['id'], 'text': text})
            continue
        close_calls()
        if role == 'assistant':
            calls = []
            for i, c in enumerate(c for c in e.get('calls') or [] if isinstance(c, dict)):
                cid = str(c.get('id') or f'call_{len(items)}_{i}')
                calls.append({'id': cid, 'name': str(c.get('name') or '?'), 'args': c.get('args', {})})
                open_calls.append(cid)
            items.append({'role': 'assistant', 'text': text, 'calls': calls})
            if e.get('media'):
                pend.append((n, e))
        elif role == 'tool':
            items.append({'role': 'user', 'text': f'[tool result {e.get("name") or e.get("id") or ""}]: {text}', 'n': n, 'e': None})
        else:
            items.append({'role': 'user', 'text': text, 'n': n, 'e': e if e.get('media') else None})
    close_calls()
    return items, bad


def raise_bad(bad):
    """MediaError for [(n, why)] when there is any (the first one is the exception's, all of them in e.every)."""
    if bad:
        bad = sorted(bad, key=lambda x: x[0])
        raise MediaError(bad[0][0], bad[0][1], bad)


def to_messages(req, media=None):
    """Our minimal format -> OpenAI chat messages (walk's items). A user entry with "media" (a non-empty list) gets
    media(n, e, text) as its content (oaimedia.contents(): words, then pictures), and an assistant entry's images come in a
    user message right after it (and after its tool results): media(n, e, PICS_NOTE). With no media function, or media on
    another role, it raises MediaError after looking at every entry (e.every: all at once)."""
    items, bad = walk(req, media is not None)
    msgs = []
    for it in items:
        r = it['role']
        if r == 'system':
            msgs.append({'role': 'system', 'content': it['text']})
        elif r == 'assistant':
            m = {'role': 'assistant', 'content': it['text'] or None}
            if it['calls']:
                m['tool_calls'] = [{'id': c['id'], 'type': 'function', 'function': {
                    'name': c['name'], 'arguments': json.dumps(c['args'], ensure_ascii=False)}} for c in it['calls']]
            elif m['content'] is None:
                m['content'] = ''
            msgs.append(m)
        elif r == 'tool':
            msgs.append({'role': 'tool', 'tool_call_id': it['id'], 'content': it['text']})
        else:
            try:
                msgs.append({'role': 'user', 'content': it['text'] if r == 'user' and not it['e'] else
                             media(it['n'], it['e'], PICS_NOTE if r == 'pics' else it['text'])})
            except MediaError as ex:
                bad.append((ex.n, ex.why))
    raise_bad(bad)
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


def args_of(raw):
    """Return a dict from raw arguments or JSON object text; preserve any other value as {"_unparsed_arguments": raw}."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) or raw is None:
        try:
            parsed = aos_json.loads(raw or "{}")      # none or empty: no arguments
        except (TypeError, ValueError, RecursionError):
            pass
        else:
            if isinstance(parsed, dict):
                return parsed
    return {'_unparsed_arguments': raw}


def from_reply(full, msg):
    """An OpenAI reply (the whole JSON and its choices[0].message) -> one llm reply {"text", "calls"?, "usage"?}: usage
    from prompt_tokens and completion_tokens, plus "cached" when the upstream says how many prompt tokens came from its cache
    ("The reply may carry other keys" in aos-spec/llm, "usage in the reply" in aos-spec/llm/kernel/tokens), the same
    number as "cache_read" too ("Five extra usage keys" in aos-spec/agent/tokens)."""
    calls = []
    for i, tc in enumerate(msg.get('tool_calls') or []):
        f = tc.get('function') or {}
        calls.append({'id': tc.get('id') or f'call_{i}', 'name': f.get('name', ''), 'args': args_of(f.get('arguments'))})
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
