# ecamedia.py: what eca-llm needs to hand pictures to a CLI: this round's sentences, each picture's check, its history entry.
# "Images to the CLI adapter" in aos-spec/agent/eca, "Do not drop images silently" in aos-spec/llm/media: this round's
# sentences as blocks (the words, then one line a picture with its path), the check before anything is started that each
# picture can go (judged as opened, oaimedia.read_media, as by an llm that sends the bytes), and which history entry a
# picture belongs to for the error line. Claude Code opens the path again itself, with its own file tool: the check is of
# what was there when the call came.
import json
import os

from oaimedia import Room, read_media
from oailib import MediaError

READ_LINE = '[aos] Read each image file above with your file tool before you answer.'
DENY_TOOLS = ('Read',)          # the tool of Claude Code whose refusal on a picture of this round is reported


def round_items(req):
    """This round's sentences, each {"text", "from"?, "media"?} ("round in the llm call" in aos-spec/agent/park; without it, the user lines after
    the last assistant line of "history": the same sentences the round was made of)."""
    rnd = req.get('round')
    if isinstance(rnd, list) and rnd:
        items = rnd
    else:
        items = []
        for h in req.get('history') or []:
            if isinstance(h, dict) and h.get('role') == 'assistant':
                items = []
            elif isinstance(h, dict) and h.get('role') == 'user':
                items.append(h)
    return [i for i in items if isinstance(i, dict)]


def media_of(item):
    m = item.get('media')
    return [x for x in m if isinstance(x, dict)] if isinstance(m, list) else []


def image_lines(item):
    """The lines that give the pictures of one sentence (nothing when it has none), one a picture, then the request."""
    media = media_of(item)
    out = []
    for k, m in enumerate(media, 1):
        kind = str(m.get('mime') or 'image')
        if m.get('name'):
            kind += ', ' + json.dumps(str(m['name']), ensure_ascii=False)
        out.append(f'[aos image {k}/{len(media)}] {m.get("path", "")} ({kind})')
    return out + [READ_LINE] if out else []


def body_of(item):
    """The sentence's words and then its picture lines (no "[from ..]"); what eca-a2a puts in one message."""
    text = str(item.get('text') or '')
    lines = image_lines(item)
    if not lines:
        return text
    return '\n'.join(([text] if text.strip() else []) + lines)


def block_of(item):
    """One sentence as the -p prompt has it: "[from x] words" (just "[from x]" when only pictures), then the picture
    lines. A sentence without pictures is as it always was."""
    text, frm = str(item.get('text') or ''), item.get('from')
    if not image_lines(item):
        return f'[from {frm}] {text}' if frm else text
    head = (f'[from {frm}]' + (' ' + text if text.strip() else '')) if frm else text
    return '\n'.join(([head] if head.strip() else []) + image_lines(item))


def prompt_of(req):
    return '\n\n'.join(block_of(i) for i in round_items(req))


def speakable(items):
    """The sentences eca-a2a puts in: with words or with pictures (an empty one is not a message)."""
    return [i for i in items if str(i.get('text') or '').strip() or media_of(i)]


def a2a_items(items):
    """-> [{"id", "text": the sentence's body, "from"?}] for ecaa2arun (the body has the picture lines; "from" is the sender;
    "id", the agent's, is what a later try and the agent find the message in X/eca/a2a/put by)."""
    return [{'id': i.get('id'), 'text': body_of(i), 'from': i.get('from')} for i in speakable(items)]


def entry_of(req, path):
    """The history entry (1 from, as history ls shows it) of the last user line that has this picture, or 0."""
    n = 0
    for k, h in enumerate(req.get('history') or [], 1):
        if isinstance(h, dict) and h.get('role') == 'user' and any(m.get('path') == path for m in media_of(h)):
            n = k
    return n


def place_of(req, item, k, got):
    """The label of the picture of round item k (item) that failed, got pictures of it having passed: "history entry 12:
    image/png "red.png"", or "round item k: ..." when no line of history has these pictures."""
    media = item.get('media')
    m = media[got] if isinstance(media, list) and got < len(media) and isinstance(media[got], dict) else {}
    hist = req.get('history') or []
    n = next((j for j, h in enumerate(hist, 1) if h is item), 0)      # without "round" the item is the line itself
    if not n:
        n = next((j for j in range(len(hist), 0, -1) if hist[j - 1].get('role') == 'user'
                  and hist[j - 1].get('media') == media), 0) or (entry_of(req, m['path']) if m.get('path') else 0)
    what = str(m.get('mime') or 'image') + (' ' + json.dumps(str(m['name']), ensure_ascii=False) if m.get('name') else '')
    return (f'history entry {n}' if n else f'round item {k}') + ': ' + what


def check(req, cli):
    """Before anything is started ("Images to the CLI adapter" in aos-spec/agent/eca): every picture of this round can be
    handed to cli. -> None, or the English line why not (exit 2, "Do not drop images silently" in aos-spec/llm/media).
    Not for codex and pi; for claude not a "media" that oaimedia.read_media refuses (one Room for the call)."""
    room = Room()
    for k, item in enumerate(round_items(req), 1):
        media = item.get('media')
        if not media:
            continue
        if cli != 'claude':
            return f'{cli} does not take images yet ({place_of(req, item, k, 0)})'
        got = 0
        try:
            for _ in read_media(k, media, room):
                got += 1
        except MediaError as ex:
            return f'cannot hand over an image ({place_of(req, item, k, got)}): {ex.why}'
    return None


def dirs_of(req):
    """The folders the pictures of this round are in, once each, in order (for --add-dir)."""
    out = []
    for i in round_items(req):
        for m in media_of(i):
            d = os.path.dirname(str(m.get('path') or ''))
            if d and d not in out:
                out.append(d)
    return out


def denied(req, result):
    """Claude Code's JSON result said (permission_denials) it was refused a Read of a picture of this round -> the picture, else None."""
    paths = {os.path.realpath(str(m.get('path'))): m for i in round_items(req) for m in media_of(i) if m.get('path')}
    den = result.get('permission_denials') if isinstance(result, dict) else None
    for d in den if isinstance(den, list) else []:
        inp = d.get('tool_input') if isinstance(d, dict) else None
        f = inp.get('file_path') if isinstance(inp, dict) else None
        if isinstance(f, str) and d.get('tool_name') in DENY_TOOLS and os.path.realpath(f) in paths:
            return paths[os.path.realpath(f)]
    return None
