# wcllmtext.py: the text side of webchat-llm (wca 0.1.0 rules 3, 6, 11, "how the prototype does it") -- the pasted prompt (flatten: [aos], [system], the tools note, one header a message, a closing note), reading the page's reply (a ```aos-calls fence -> calls), and cutting to the page's limit, all counted in UTF-16 units.
import json
import re

from wcbase import chars

TAIL = ('---\nAbove is a conversation. Reply to the last [user] message only, as the assistant. '
        'Write the reply text only, without any [tag] lines.')
FENCE = re.compile(r'```aos-calls[ \t]*\n(.*?)\n?```', re.S)
ROLES = ('user', 'assistant', 'tool')


class TooBig(Exception):
    """The system text and the tools note alone do not fit the page's limit (webchat-llm exit 5)."""


def check(req):
    """Validate the llm interface rule 3 shape; raises ValueError (English) when it is not."""
    if not isinstance(req, dict):
        raise ValueError('stdin is not a JSON object')
    if not isinstance(req.get('system', ''), str):
        raise ValueError('"system" is not a string')
    h = req.get('history')
    if not isinstance(h, list) or not h:
        raise ValueError('"history" is not a non-empty list')
    for i, m in enumerate(h):
        if not isinstance(m, dict) or m.get('role') not in ROLES or not isinstance(m.get('text', ''), str):
            raise ValueError(f'history[{i}] is not {{"role": "user|assistant|tool", "text": "..."}}')
    tools = req.get('tools', [])
    if not isinstance(tools, list) or not all(isinstance(t, dict) and isinstance(t.get('name'), str) for t in tools):
        raise ValueError('"tools" is not a list of {"name", ...}')


def render(m):
    """One history entry as pasted: a header line, then its text."""
    role, text = m['role'], m.get('text', '')
    if role == 'tool':
        head = ' '.join(['[tool result'] + [str(m[k]) for k in ('id', 'name') if m.get(k)]) + ']'   # 04b: [tool result <id> <name>]
    elif role == 'user' and m.get('from'):
        head = f'[user from {m["from"]}]'
    else:
        head = f'[{role}]'
    if role == 'assistant' and m.get('calls'):
        names = ', '.join(str(c.get('name')) for c in m['calls'] if isinstance(c, dict))
        if names:
            text += f'\n(called tools: {names})'
    return head + '\n' + text


def tools_note(tools):
    """The tools as one paragraph with the fence agreement (wca rule 3); '' when there are none."""
    if not tools:
        return ''
    lines = ['[tools]', 'You can ask for tools. To call tools, reply with ONLY one fenced block like this and nothing else:',
             '```aos-calls', '[{"name": "<tool name>", "args": {"<arg>": "<value>"}}]', '```',
             'The results come back as [tool result <id> <name>] messages. Available tools:']
    for t in tools:
        d = str(t.get('description', '')).strip().replace('\n', ' ')
        sch = t.get('inputSchema')
        lines.append(f'- {t["name"]}: {d}' + (f' args: {json.dumps(sch, ensure_ascii=False)}' if sch else ''))
    return '\n'.join(lines)


def head_text(req):
    """Everything before the messages: [aos], [system], the tools note (never cut)."""
    parts = ['[aos]']
    s = req.get('system', '').strip('\n')
    if s.strip():
        parts.append('[system]\n' + s)
    note = tools_note(req.get('tools') or [])
    if note:
        parts.append(note)
    return '\n\n'.join(parts)


def tail_fit(s, k):
    """The longest end of s that is at most k UTF-16 units (never half a character)."""
    if k <= 0:
        return ''
    return s.encode('utf-16-le')[-2 * k:].decode('utf-16-le', 'ignore')


def paste(req, msgs=None, cut=0):
    """The whole prompt for msgs (default: all of history); cut = how many oldest messages were left out."""
    msgs = req['history'] if msgs is None else msgs
    parts = [head_text(req)]
    if cut:
        parts.append(f'[aos: {cut} earlier messages cut to fit the page limit]')
    return '\n\n'.join(parts + [render(m) for m in msgs] + [TAIL])


def fit(req, limit):
    """-> (prompt, warning or None). limit None = no limit. Cuts the oldest whole messages (a marker line first), then
    the start of the last one; TooBig when the system text and the tools note alone leave no room (rule 11)."""
    hist = req['history']
    full = paste(req)
    if limit is None or chars(full) <= limit:
        return full, None
    base = chars(paste(req, [], 0)) + 2          # head, the closing note and the blank line before the last message
    rest = [chars(render(m)) + 2 for m in hist]
    for k in range(1, len(hist)):                # k oldest messages dropped; the last one is always kept
        marker = chars(f'[aos: {k} earlier messages cut to fit the page limit]') + 2
        if base + marker + sum(rest[k:]) <= limit:
            p = paste(req, hist[k:], k)
            return p, f'cut {k} of {len(hist)} messages ({chars(full)} chars over a page limit of {limit})'
    k = len(hist) - 1
    last = hist[-1]
    marker = chars(f'[aos: {k} earlier messages cut to fit the page limit]') + 2 if k else 0
    mark2 = '[aos: the start of this message was cut to fit the page limit]\n'
    hd = render({**last, 'text': ''}).rstrip('\n')
    room = limit - base - marker - chars(hd) - 1 - chars(mark2)
    text = last.get('text', '')
    if room < 1 or not text:
        raise TooBig(f'the system text and the tools note alone are {chars(paste(req, [], 0))} chars; '
                     f'the page limit is {limit}')
    cutm = {**last, 'text': mark2 + tail_fit(text, room)}
    return paste(req, [cutm], k), (f'cut {k} of {len(hist)} messages and the start of the last one '
                                   f'({chars(full)} chars over a page limit of {limit})')


def read_calls(text, tools, n0=1):
    """The page's reply -> (text outside the fence, calls). One valid ```aos-calls fence of known tool names becomes
    calls with ids w<n0>, w<n0+1>...; anything else is the whole answer as text, no calls (wca rule 3)."""
    names = {t['name'] for t in tools or []}
    m = FENCE.search(text) if names else None
    if not m:
        return text, []
    try:
        lst = json.loads(m.group(1))
    except ValueError:
        return text, []
    if not isinstance(lst, list) or not lst or not all(
            isinstance(c, dict) and c.get('name') in names and isinstance(c.get('args', {}), dict) for c in lst):
        return text, []
    calls = [{'id': f'w{n0 + i}', 'name': c['name'], 'args': c.get('args', {})} for i, c in enumerate(lst)]
    return (text[:m.start()] + text[m.end():]).strip(), calls
