# wcllmtext.py: the text side of webchat-llm: what is pasted into the page, reading its reply, cutting to its limit.
# "Tools", "Paste everything" in aos-spec/agent/wca, "Forced cutting from the front" in aos-spec/agent/wca/long. The pasted prompt (flatten: [aos],
# [system], the tools note with the list in a ```text fence, one header a message with the calls an assistant made and
# their args, a closing note that with tools says how to call them), the one-line tools reminder after a session's new
# messages, a new tools note when the list changed mid-session, reading the page's reply (a ```aos-calls fence -> calls,
# any tool name; a fence that cannot be read -> the whole reply and a warning), and cutting to the page's limit (the
# oldest whole messages, a compact summary at the front kept, then the middle of the last one), all counted in UTF-16 units.
import json
import re

import aos_json
from oailib import shape_why
from wcbase import chars

TAIL = ('---\nAbove is a conversation. Reply to the last message above, as the assistant. '
        'Write the reply text only, without any [tag] lines.')
# the page model's own tool list has none of aos's tools, and a long message after the note may bury it: the
# closing note says how to call them, and a session's later messages end with a one-line reminder
CALL_HINT = 'To call an aos tool, end your reply with one ```aos-calls block, as agreed above.'
NAMES_MAX = 300           # the reminder's tool names, at most this many characters
FENCE = re.compile(r'```aos-calls[ \t]*\n(.*?)\n?```', re.S)
# a page that hands back its code box as shown text: a line "aos-calls" (any case, the box's title bar), then
# a JSON list to the end of the reply; taken only when it reads and every name is in the tool list
BARE = re.compile(r'(?:^|\n)[ \t]*aos-calls[ \t]*\n[ \t]*(\[.*\])\s*$', re.S | re.I)
ROLES = ('user', 'assistant', 'tool')
SUMMARY = re.compile(r'\(summary of \d+ earlier entries, compacted [^)\n]*\)(\n|$)')     # "Replacing with the summary" in aos-spec/agent/compact


def tail(tools):
    """The closing note of a whole paste: with tools, it also says how to call one (the reply-text-only line alone pulled
    the other way)."""
    return TAIL + (' ' + CALL_HINT if tools else '')


def reminder(tools):
    """One line after the new messages of a session that has tools ("When the tool description is sent" in aos-spec/agent/wca: the full note is not pasted
    again): which aos tools there are, by name, and how to call them; '' with none."""
    if not tools:
        return ''
    names = ', '.join(' '.join(str(t['name']).splitlines()) for t in tools)
    if len(names) > NAMES_MAX:
        names = names[:NAMES_MAX].rsplit(', ', 1)[0] + ', ...'
    return f'The aos tools are still there ({names}). {CALL_HINT}'


class TooBig(Exception):
    """The system text and the tools note alone do not fit the page's limit (webchat-llm exit 5)."""


def check(req):
    """Validate the shape of "stdin" in aos-spec/llm; raises ValueError (English) when it is not."""
    if not isinstance(req, dict):
        raise ValueError('stdin is not a JSON object')
    why = shape_why(req)      # "system", every "text", "history" as a list of objects, "round"
    if why:
        raise ValueError(why)
    h = req.get('history')
    if not isinstance(h, list) or not h:
        raise ValueError('"history" is not a non-empty list')
    for i, m in enumerate(h):
        if m.get('role') not in ROLES:
            raise ValueError(f'history[{i}] is not {{"role": "user|assistant|tool", "text": "..."}}')
    tools = req.get('tools', [])
    if not isinstance(tools, list) or not all(isinstance(t, dict) and isinstance(t.get('name'), str) for t in tools):
        raise ValueError('"tools" is not a list of {"name", ...}')


def render(m):
    """One history entry as pasted: a header line, then its text."""
    role, text = m['role'], m.get('text') or ''
    if role == 'tool':
        head = ' '.join(['[tool result'] + [str(m[k]) for k in ('id', 'name') if m.get(k)]) + ']'   # 04b: [tool result <id> <name>]
    elif role == 'user' and m.get('from'):
        head = f'[user from {m["from"]}]'
    else:
        head = f'[{role}]'
    if role == 'assistant' and m.get('calls'):      # 03c (d): the args too, so the page sees what it asked for
        calls = [{'name': c.get('name'), 'args': c.get('args', {})} for c in m['calls'] if isinstance(c, dict)]
        if calls:
            text += f'\n(called tools: {json.dumps(calls, ensure_ascii=False)})'
    return head + '\n' + text


def tools_note(tools, changed=False):
    """The tools as one paragraph with the fence agreement ("Tools" in aos-spec/agent/wca); '' when there are none. changed: the list is
    not the one pasted before in this session (it is sent before the next message, the session goes on). The list
    itself goes in a ```text fence (the page drew it as markdown, the $ in a pattern as math); every line in it
    starts with '- ', so nothing in it closes the fence. The aos-calls example stays outside it."""
    if not tools:
        return '[tools]\nThe tools have changed: there are no tools now; any list given before is void.' if changed else ''
    lines = ['[tools]'] + (['The tools have changed: this list replaces any list given before.'] if changed else []) + [
             'aos, the program that pastes this conversation here, runs the tools below for you. They are not in the '
             'tool list of this chat page, and they need not be: you call them by writing text. '
             'To call tools, end your reply with exactly these lines, with nothing after them:',
             '```aos-calls', '[{"name": "<tool name>", "args": {"<arg>": "<value>"}}]', '```',
             'aos takes a reply as a tool call when it has a ```aos-calls block, or when it ends with a line "aos-calls" '
             'followed by a JSON list (any letter case, no fence). Best: reply with that block alone. '
             'If you only mention, explain, quote or show an example of a call, do not write it in either of these forms. '
             'aos runs the calls and the results come back as [tool result <id> <name>] messages. The aos tools:', '```text']
    for t in tools:
        d = ' '.join(str(t.get('description', '')).splitlines()).strip()
        sch = t.get('inputSchema')
        lines.append(f'- {" ".join(str(t["name"]).splitlines())}: {d}' + (f' args: {json.dumps(sch, ensure_ascii=False)}' if sch else ''))
    return '\n'.join(lines + ['```'])


def head_text(req):
    """Everything before the messages: [aos], [system], the tools note (never cut)."""
    parts = ['[aos]']
    s = (req.get('system') or '').strip('\n')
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


def head_fit(s, k):
    """The longest start of s that is at most k UTF-16 units (never half a character)."""
    if k <= 0:
        return ''
    return s.encode('utf-16-le')[:2 * k].decode('utf-16-le', 'ignore')


def paste(req, msgs=None, cut=0, at=0):
    """The whole prompt for msgs (default: all of history); cut = how many older messages were left out, the marker
    line after the first `at` of msgs (1: after a compact summary kept at the front)."""
    msgs = req['history'] if msgs is None else msgs
    body = [render(m) for m in msgs]
    if cut:
        body.insert(at, f'[aos: {cut} earlier messages cut to fit the page limit]')
    return '\n\n'.join([head_text(req)] + body + [tail(req.get('tools'))])


def summary_first(hist):
    """1 when history starts with a compact summary ("Replacing with the summary" in aos-spec/agent/compact: its fixed first line; no from) and more follows."""
    return int(len(hist) > 1 and hist[0].get('role') == 'user' and not hist[0].get('from')
               and bool(SUMMARY.match(hist[0].get('text') or '')))


def fit(req, limit):
    """-> (prompt, warning or None). limit None = no limit. Cuts the oldest whole messages (a marker line first), then
    the middle of the last one (its start and end kept, half the room each, a marker line between). A compact summary at
    the front stays, like the head; only when even then there is no room for the last one is it cut too. TooBig when the
    system text and the tools note alone leave no room ("Forced cutting from the front" in aos-spec/agent/wca/long)."""
    full = paste(req)
    if limit is None or chars(full) <= limit:
        return full, None
    s, n = summary_first(req['history']), len(req['history'])
    try:
        p, k, mid = cut(req, limit, s)
    except TooBig:
        if not s:
            raise
        p, k, mid = cut(req, limit, 0)
        s = 0
    return p, (f'cut {k} of {n} messages' + (' (the compact summary kept)' if s else '') +
               (' and the middle of the last one' if mid else '') + f' ({chars(full)} chars over a page limit of {limit})')


def cut(req, limit, s):
    """fit with the first s messages kept (s: 0, or 1 for a summary) -> (prompt, how many cut, the last one cut too)."""
    hist = req['history']
    base = chars(paste(req, hist[:s], 0)) + 2    # head, the kept summary, the closing note, the blank line before the last
    tail = [0]                                   # tail[i] = the sizes of the messages from i on (suffix sums: one pass, not one sum per k)
    for m in reversed(hist):
        tail.append(tail[-1] + chars(render(m)) + 2)
    tail.reverse()
    for k in range(1, len(hist) - s):            # k oldest messages after the kept ones dropped; the last is always kept
        marker = chars(f'[aos: {k} earlier messages cut to fit the page limit]') + 2
        if base + marker + tail[s + k] <= limit:
            return paste(req, hist[:s] + hist[s + k:], k, s), k, False
    k = len(hist) - 1 - s
    last = hist[-1]
    marker = chars(f'[aos: {k} earlier messages cut to fit the page limit]') + 2 if k else 0
    mark2 = '\n[aos: the middle of this message was cut to fit the page limit]\n'
    hd = render({**last, 'text': ''}).rstrip('\n')
    room = limit - base - marker - chars(hd) - 1 - chars(mark2)
    text = last.get('text') or ''
    if room < 1 or not text:
        raise TooBig(f'the system text and the tools note alone are {chars(paste(req, [], 0))} chars; '
                     f'the page limit is {limit}')
    cutm = {**last, 'text': head_fit(text, room // 2) + mark2 + tail_fit(text, room - room // 2)}   # "Forced cutting from the front": the middle of the last one
    return paste(req, hist[:s] + [cutm], k, s), k, True


def _calls(lst, n0, names=None):
    """A list read from the reply -> calls with ids w<n0>, w<n0+1>...; None when it is not a non-empty list of
    {"name": a non-empty string, "args": an object} (with names: or a name is not among them)."""
    if not (isinstance(lst, list) and lst and all(isinstance(c, dict) and isinstance(c.get('name'), str) and c['name']
                                                  and (names is None or c['name'] in names)
                                                  and isinstance(c.get('args', {}), dict) for c in lst)):
        return None
    return [{'id': f'w{n0 + i}', 'name': c['name'], 'args': c.get('args', {})} for i, c in enumerate(lst)]


def read_calls(text, tools, n0=1):
    """The page's reply -> (text outside the fence, calls, warning or None), "Tools" in aos-spec/agent/wca. With tools, one ```aos-calls
    fence that reads as [{"name", "args"}...] becomes calls with ids w<n0>, w<n0+1>... -- a name not in the list too (the
    agent answers it with an error); a fence that does not read so: the whole reply is the answer, with a warning."""
    m = FENCE.search(text) if tools else None
    if not m and tools:
        b = BARE.search(text)
        try:
            lst = aos_json.loads(b.group(1)) if b else None
        except ValueError:
            lst = None
        calls = _calls(lst, n0, {str(t['name']) for t in tools})
        if calls:
            return text[:b.start()].strip(), calls, None
    if not m:
        return text, [], None
    try:
        calls = _calls(aos_json.loads(m.group(1)), n0)
        why = 'not a list of {"name", "args"}'
    except ValueError as e:
        calls, why = None, f'not JSON ({e})'
    if not calls:
        return text, [], f'the reply had an aos-calls block that could not be read ({why}); taken as the answer'
    return (text[:m.start()] + text[m.end():]).strip(), calls, None
