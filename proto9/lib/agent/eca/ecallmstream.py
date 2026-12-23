# ecallmstream.py: eca-llm's side of a Claude Code turn with stdin kept open: it hands the call to the CLI that stays, or starts a keeper with it.
# The keeper (ecallmkeep.py) holds the CLI's pipes and events. The files of X/eca/interject/ between the two: ecainterject.py.
# "The next round goes into it" and "What cannot go in ends it" in aos-spec/agent/eca/background: the call goes into the CLI
# on record when its keeper is alive, the conversation is the same and it would be started the same way now: argv without
# the conversation's flags (--session-id, --resume, --allow-account-switch, --system-prompt-snapshot off) and without
# --add-dir of this round's pictures, the settings file (with the skills folder it names), the env added, the working
# folder. Else that CLI is ended first and X/log says which part differed.
import hashlib
import json
import os
import subprocess
import sys
import time
import uuid

import aos_kill as K
import ecaclaudellm as CL
import ecainterject as I
import ecallmrun as R
import ecallmslot as SL

ENTRY = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'eca-llm')
KEEP = '_keep'      # eca-llm's first word that makes it the keeper; its own, not in the usage or the help
POLL = 0.01         # seconds between two looks for the keeper's record or reply
SHUT_WAIT = 10.0    # seconds a call waits for a CLI that was closing to end, before it ends it
END_WAIT = 5.0      # seconds waited for the keeper of a CLI that has ended to be gone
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


def digest(data):
    return hashlib.sha256(data).hexdigest()[:16]


def settings_bytes(path):
    """The settings file's bytes, and those of the skills folder it names (a CLI that stays was handed them too)."""
    try:
        with open(path, 'rb') as fh:
            data = fh.read()
    except OSError:
        return b''
    try:
        plugin = json.loads(data)['env']['CLAUDE_CODE_PLUGIN_DIRS']
        for d, subs, files in os.walk(plugin):
            subs.sort()
            for n in sorted(files):
                with open(os.path.join(d, n), 'rb') as fh:
                    data += b'\0' + os.path.join(d, n).encode() + b'\0' + fh.read()
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return data


def started_as(cmd, added, dirs):
    """cmd (the CLI's argv), added (env), dirs (--add-dir of this round's pictures) -> (the conversation, {part: hash})."""
    cmd, mine = list(cmd), ['--add-dir'] + list(dirs)
    for i in range(len(cmd)):
        if dirs and cmd[i:i + len(mine)] == mine:
            del cmd[i:i + len(mine)]
            break
    session, system, settings, rest, i = '', '', b'', [], 0
    while i < len(cmd):
        a, v = cmd[i], cmd[i + 1] if i + 1 < len(cmd) else ''
        if a in ('--session-id', '--resume'):
            session, i = v, i + 2
        elif a == '--system-prompt-snapshot' and v == 'off':
            i += 2
        elif a == '--append-system-prompt':
            system, i = v, i + 2
        elif a == '--settings':
            settings, i = settings_bytes(v), i + 2
        else:
            if a != '--allow-account-switch':
                rest.append(a)
            i += 1
    parts = {'llm line': json.dumps([rest, SL.kernel]), 'system': system, 'env': json.dumps(added, sort_keys=True),
             'working folder': os.getcwd()}
    how = {k: digest(v.encode('utf-8', 'surrogateescape')) for k, v in parts.items()}
    return session, dict(how, settings=digest(settings))


def answer_of(k, root, text, caller):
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
                sent = I.put_call(root, cid, text, I.limit(root), caller)
        time.sleep(POLL)


def wait_gone(procs, seconds):
    """-> True once none of procs is alive, False after seconds."""
    until = time.monotonic() + seconds
    while any(K.proc_alive(x) for x in procs if x):
        if time.monotonic() >= until:
            return False
        time.sleep(POLL)
    return True


def go_in(root, rec, text, caller):
    """Hand the call to the keeper on record, rec. -> (the reply, None), (None, 'start': start a CLI) or (None, 'lost': the
    call was picked up and not answered)."""
    keeper, cid = rec['keeper'], str(uuid.uuid4())
    if not I.put_call(root, cid, text, I.limit(root), caller):      # it is closing (or just gone)
        if not wait_gone(rec.values(), SHUT_WAIT):
            R.end_staying(root, f'its stdin was closed and it had not ended {SHUT_WAIT:g} s later')
        return None, 'start'
    while True:
        gone = not K.proc_alive(keeper)
        reply = I.reply(root)
        if reply is not None and reply.get('id') == cid:
            return reply, None
        if gone:
            return None, 'start' if I.call_waits(root, cid) else 'lost'
        time.sleep(POLL)


def lost(root):
    I.end(root)      # by the record: a keeper killed -9 leaves its CLI behind
    return 1, [], '', LOST


def result_of(reply):
    return reply['rc'], [(at, d) for at, d in reply['results']], reply['other'], reply['err']


def run(cmd, env, root, text, added=None, dirs=(), anew=None):
    """The turn, text its prompt -> (exit code, [(the time it came, a result event)], stdout that is no event, stderr).
    added: the env added for this start; dirs: --add-dir of this round's pictures; anew: why this call may not go into a CLI
    that stays (None: it may, when it would be started the same way). OSError: not started."""
    session, how = started_as(cmd, added or {}, dirs)
    caller = K.proc_id(os.getpid())
    rec = I.record(root)
    if rec and K.proc_alive(rec['keeper']):
        was, parts = I.how_of(root)
        differ = [k for k in how if parts.get(k) != how[k]]
        why = anew or (f'this round is on another conversation' if was != session else
                       f'it would now be started differently ({", ".join(differ)})' if differ else None)
        if why:
            R.end_staying(root, why)
        else:
            reply, then = go_in(root, rec, text, caller)
            if then == 'lost':
                return lost(root)
            if reply:
                I.drop_reply(root)
                if not reply.get('stays'):
                    wait_gone([rec['keeper']], END_WAIT)
                return result_of(reply)
    if I.record(root) and I.end(root):
        CL.log(root, 'a CLI of an earlier call was still there: it and all it started were ended before this call')
    k = start({'cmd': cmd, 'env': env, 'root': root, 'kernel': SL.kernel, 'caller': caller, 'agent': I.agent(root),
               'session': session, 'how': how, 'stay': os.environ.get('AOS_ECA_STAY') != '0'})
    reply = answer_of(k, root, text, caller)
    if reply is None:
        res = lost(root)
        k.wait()
        return res
    I.drop_reply(root)      # a keeper whose CLI has ended waits for this, then removes its files and ends
    if not reply.get('stays'):
        k.wait()
    if 'oserror' in reply:
        raise OSError(*reply['oserror'])
    return result_of(reply)
