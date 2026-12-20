# ecaa2awire.py: eca-a2a's message on the wire: the envelope around a sentence, the sender's name, the socket write.
# Used by ecaa2arun.run to put a round's words into the screen CLI's inbox ("Each message names its sender", "Slash
# messages are not put in" in aos-spec/agent/eca/eca-a2a).
import json
import socket
import uuid

import ecaa2a as A

NOTIFY = 'aos-notify'      # the sender shown when a sentence has no "from"
NAME_MAX = 1024            # characters of a sender's name kept (a root); a longer one keeps its tail
CONNECT_S = 3              # seconds to connect to the inbox socket
# said inside every message: it is not a Claude session that wrote it, so no SendMessage back
NOTE = ('(put into this screen by aos for its agent, not sent by a Claude session: answer in your normal reply; do not '
        'use SendMessage for it)')


def sender(frm):
    """The name shown ("Each message names its sender" in eca-a2a): the sentence's "from", else aos-notify. What cannot go between the quotes of the
    envelope (" < > & and control characters) is dropped; a root is shown whole: past NAME_MAX characters only its tail
    is kept (the end of a root tells which agent), after "..."."""
    name = ''.join(c for c in str(frm or '') if c not in '"<>&' and ord(c) >= 32 and ord(c) != 127).strip()
    if len(name) > NAME_MAX:
        name = '...' + name[len(name) - NAME_MAX + 3:]
    return name or NOTIFY


def envelope(name, text, ident):
    """One message as Claude Code shows a cross-session one ("Message from @name"); not in its documentation (as
    seen with 2.1.340). The closing tag inside the text is broken up so it cannot end the message early."""
    body = text.replace('</cross-session-message', '< /cross-session-message')
    return f'{A.ENVELOPE_FROM}{ident}" from-name="{name}">\n{body}\n{NOTE}\n</cross-session-message>'


def wire(items):
    """items = [{"text", "from"?}] -> ([ids], the bytes for the socket: one JSON line a message)."""
    ids, lines = [], []
    for it in items:
        ident = uuid.uuid4().hex[:12]
        ids.append(ident)
        msg = {'type': 'user', 'message': {'role': 'user',
                                           'content': envelope(sender(it.get('from')), str(it.get('text', '')), ident)}}
        lines.append(json.dumps(msg, ensure_ascii=False) + '\n')
    return ids, ''.join(lines).encode('utf-8')


def deliver(path, data):
    """Connect, write all, close (the socket answers nothing, as seen). OSError when it cannot."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.settimeout(CONNECT_S)
        s.connect(path)
        s.sendall(data)
        s.shutdown(socket.SHUT_WR)
        try:
            s.settimeout(1)
            s.recv(4096)
        except OSError:
            pass
    finally:
        s.close()


def slashed(items):
    """A sentence starting with "/" (after blanks): not put in ("Slash messages are not put in" in eca-a2a)."""
    return [str(it.get('text', '')) for it in items if str(it.get('text', '')).lstrip().startswith('/')]
