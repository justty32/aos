# llmkbody.py: the stdin of one llm call read whole, at most BODY_MAX bytes and within BODY_WAIT s ("stdin" in aos-spec/llm/kernel/impl/call); else Bad (2).
import time

from aos_serve import TooSlow
from llmkbase import Bad

BODY_MAX = 32 << 20     # ours: far over what any model takes in; as much as a mailbox holds unread (aos-spec/agent/mail/main/detail)
BODY_WAIT = 60          # ours: s for all of it, as the first line has (aos_serve.LINE_WAIT)


def read(stdin, most=BODY_MAX, wait=BODY_WAIT):
    """stdin (a call's: aos_serve's _Raw in a BufferedReader; another file is only held to its size) -> its bytes. The time
    limit is taken off again at the end: the connection goes on as the reply's."""
    raw = getattr(stdin, 'raw', None)
    timed = hasattr(raw, 'end') and hasattr(raw, '_sock')
    if timed:
        raw.end = time.monotonic() + wait
    try:
        got = stdin.read(most + 1)
    except TooSlow:
        raise Bad(f'stdin did not come whole within {wait:g} s: nothing was sent (collect it first, then call)') from None
    finally:
        if timed:
            raw.end = None
            raw._sock.settimeout(None)
    if len(got) > most:
        raise Bad(f'stdin is larger than {most} bytes: nothing was sent')
    return got
