# ecamedia.py: what eca-llm needs to hand pictures to a CLI: this round's sentences, each picture's check, its history entry.
# "Images to the CLI adapter" in aos-spec/agent/eca, "Do not drop images silently" in aos-spec/llm/media: this round's
# sentences as blocks (the words, then one line a picture with its path), the check that each file can be read before
# anything is started, and which history entry a picture belongs to for the error line.
import json
import os
import stat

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
    text = str(item.get('text', ''))
    lines = image_lines(item)
    if not lines:
        return text
    return '\n'.join(([text] if text.strip() else []) + lines)


def block_of(item):
    """One sentence as the -p prompt has it: "[from x] words" (just "[from x]" when only pictures), then the picture
    lines. A sentence without pictures is as it always was."""
    text, frm = str(item.get('text', '')), item.get('from')
    if not image_lines(item):
        return f'[from {frm}] {text}' if frm else text
    head = (f'[from {frm}]' + (' ' + text if text.strip() else '')) if frm else text
    return '\n'.join(([head] if head.strip() else []) + image_lines(item))


def prompt_of(req):
    return '\n\n'.join(block_of(i) for i in round_items(req))


def speakable(items):
    """The sentences eca-a2a puts in: with words or with pictures (an empty one is not a message)."""
    return [i for i in items if str(i.get('text', '')).strip() or media_of(i)]


def a2a_items(items):
    """-> [{"text": the sentence's body, "from"?}] for ecaa2arun.run (the body has the picture lines; "from" is the sender)."""
    return [{'text': body_of(i), 'from': i.get('from')} for i in speakable(items)]


def entry_of(req, path):
    """The history entry (1 from, as history ls shows it) of the last user line that has this picture, or 0."""
    n = 0
    for k, h in enumerate(req.get('history') or [], 1):
        if isinstance(h, dict) and h.get('role') == 'user' and any(m.get('path') == path for m in media_of(h)):
            n = k
    return n


def label(req, m):
    """"history entry 12: image/png "red.png"" for one picture (without the entry when no line is found)."""
    parts = []
    n = entry_of(req, m.get('path'))
    if n:
        parts.append(f'history entry {n}')
    what = str(m.get('mime') or 'image') + (' ' + json.dumps(str(m['name']), ensure_ascii=False) if m.get('name') else '')
    return (parts[0] + ': ' if parts else '') + what


def check(req, cli):
    """Before anything is started ("Images to the CLI adapter" in aos-spec/agent/eca): every picture of this round can be handed to cli. -> None, or the English
    line why not (exit 2, "Do not drop images silently" in aos-spec/llm/media). Not for codex and pi; a file that cannot be read by us."""
    for m in [m for i in round_items(req) for m in media_of(i)]:
        if cli != 'claude':
            return f'{cli} does not take images yet ({label(req, m)})'
        p = m.get('path')
        why = ''
        if not isinstance(p, str) or not os.path.isabs(p):
            why = f'{p}: not an absolute path'
        else:
            try:
                st = os.stat(p)
            except OSError as e:
                why = f'{p}: {e.strerror or e}'
            else:
                if not stat.S_ISREG(st.st_mode):
                    why = f'{p}: not a regular file'
                elif not os.access(p, os.R_OK):
                    why = f'{p}: Permission denied'
        if why:
            return f'cannot hand over an image ({label(req, m)}): {why}'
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
