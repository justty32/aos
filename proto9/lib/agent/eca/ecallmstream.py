# ecallmstream.py: eca-llm's side of a Claude Code turn with stdin kept open: it starts the keeper (ecallmkeep.py), gives it the call, takes its reply.
# The keeper holds the CLI's pipes and events. The files of X/eca/interject/ between the two: ecainterject.py. One keeper
# a call: it ends with the call, so this waits for it. A CLI still on record from before is ended first.
import json
import os
import subprocess
import sys
import time
import uuid

import aos_kill as K
import ecaclaudellm as CL
import ecainterject as I
import ecallmslot as SL

ENTRY = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'eca-llm')
KEEP = '_keep'      # eca-llm's first word that makes it the keeper; its own, not in the usage or the help
POLL = 0.01         # seconds between two looks for the keeper's record or reply
LOST = 'the CLI ended before it answered: its keeper process is gone (killed?); what was left of the CLI was ended'


def start(spec):
    """The keeper, a child in a session of its own, spec (what to start) on a pipe. OSError: not started."""
    r, w = os.pipe()
    try:
        k = subprocess.Popen([sys.executable, ENTRY, KEEP, str(r)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, pass_fds=(r,), start_new_session=True)
    except OSError:
        os.close(w)
        raise
    finally:
        os.close(r)
    try:
        with os.fdopen(w, 'wb') as fh:
            fh.write(json.dumps(spec).encode())
    except BrokenPipeError:      # it ended already: seen by the wait for its reply
        pass
    return k


def answer_of(k, root, text):
    """Give the keeper k the call once its record is there -> the reply to it, or None when k ended without one."""
    cid, sent = str(uuid.uuid4()), False
    while True:
        gone = k.poll() is not None      # looked at first: a reply written just before its end is still found
        reply = I.reply(root)
        if reply is not None and reply.get('id') == cid:
            return reply
        if gone:
            return None
        if not sent:
            rec = I.record(root)
            if rec and rec['keeper'][0] == k.pid:
                sent = I.put_call(root, cid, text, I.limit(root))
        time.sleep(POLL)


def run(cmd, env, root, text):
    """The turn, text its prompt -> (exit code, [(the time it came, a result event)], stdout that is no event, stderr).
    OSError: not started."""
    if I.record(root) and I.end(root):
        CL.log(root, 'a CLI of an earlier call was still there: it and all it started were ended before this call')
    caller = K.proc_id(os.getpid())
    k = start({'cmd': cmd, 'env': env, 'root': root, 'kernel': SL.kernel, 'caller': caller, 'agent': I.agent(root)})
    reply = answer_of(k, root, text)
    if reply is None:
        I.end(root)      # by the record: a keeper killed -9 leaves its CLI behind
        k.wait()
        return 1, [], '', LOST
    I.drop_reply(root)      # the keeper waits for this, then removes its files and ends
    k.wait()
    if 'oserror' in reply:
        raise OSError(*reply['oserror'])
    return reply['rc'], [(at, d) for at, d in reply['results']], reply['other'], reply['err']
