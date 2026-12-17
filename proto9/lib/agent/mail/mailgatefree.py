# mailgatefree.py: whether the agent of mail_gate is free to be told now, and how big its context is; asking it with aos req.
# "Free" = line 1 of <agent>/agent/status is idle and no turn of the CLI in its eca screen is running (the mark
# <agent>/eca/busy, the screen still open, no Esc after it in the conversation). The context: an eca on claude: the last
# assistant message of Claude Code's conversation file, its usage input + cache read + cache write; else "agent tokens
# -j": last.ctx, or (not an eca) last.in. Not known = not over. req and say are the calls to the agent, shared by mail_gate.
import calendar, glob, json, os, subprocess, time

import aospath

AOS = aospath.prog('aos')
BUSY_FILE = 'busy'            # <agent>/eca/busy: eca-a2a-hook's mark of a turn running in the screen (ecaa2a.BUSY)
BUSY_MAX_S = 3 * 3600         # an older mark is a CLI that died or hung in a turn: not busy
TAIL_BYTES = (256 << 10, 4 << 20)     # how much of the conversation file's end is read (the second when the first is not enough)
INTERRUPTED = '[Request interrupted by user'


# ---------- the agent ----------
def req(agent, argv, data=b''):
    try:
        p = subprocess.run([AOS, 'req', agent] + argv, input=data, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def say(agent, frm, text):
    rc, _ = req(agent, ['agent', 'say', '--from', frm], (text + '\n').encode())
    if rc == 2 and frm != agent:     # a sender's root say does not take (as mail_notify): say it --from the agent itself
        rc, _ = req(agent, ['agent', 'say', '--from', agent], (text + '\n').encode())
    return rc


def idle(agent):
    """Line 1 of <agent>/agent/status; one that cannot be read counts as idle (better told than held for nothing)."""
    try:
        with open(os.path.join(agent, 'agent', 'status')) as fh:
            return fh.readline().strip() in ('idle', '')
    except OSError:
        return True


def whole(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def screen_open(agent):
    """The eca screen of this agent is still there (ecalib.screen_open: its own tmux server); True when that cannot be
    asked (the mark then counts until BUSY_MAX_S)."""
    try:
        import ecalib
        return ecalib.screen_open(agent)
    except Exception:      # noqa: BLE001 -- a check that cannot run must not stop the hook
        return True


def iso_s(t):
    """Claude Code's "2026-12-12T07:23:05.026Z" -> seconds since the epoch, or None."""
    try:
        s = str(t)
        frac = s[19:].rstrip('Z')
        return calendar.timegm(time.strptime(s[:19], '%Y-%m-%dT%H:%M:%S')) + (float(frac) if frac[:1] == '.' else 0)
    except (ValueError, TypeError):
        return None


def conversation(agent):
    """The file of the Claude Code conversation this eca goes on with (X/eca/session.json, "Same conversation" in aos-spec/agent/eca):
    <CLAUDE_CONFIG_DIR or ~/.claude>/projects/<the folder it ran in>/<session>.jsonl (the newest if more), or None."""
    try:
        with open(os.path.join(agent, 'eca', 'session.json')) as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    sid = d.get('session') if isinstance(d, dict) and d.get('cli') == 'claude' else None
    if not isinstance(sid, str) or not sid or '/' in sid:
        return None
    conf = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
    fs = glob.glob(os.path.join(glob.escape(conf), 'projects', '*', glob.escape(sid) + '.jsonl'))
    try:
        return max(fs, key=os.path.getmtime) if fs else None
    except OSError:
        return None


def tail_entries(path, size):
    """The JSON objects of the last size bytes of the file, last first (a line cut at the start is left out).
    -> (entries, the whole file was read)."""
    try:
        with open(path, 'rb') as fh:
            fh.seek(0, 2)
            end = fh.tell()
            fh.seek(max(0, end - size))
            data = fh.read(size)
    except OSError:
        return [], True
    lines = data.split(b'\n')
    if end > size:
        lines = lines[1:]
    out = []
    for line in reversed(lines):
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out, end <= size


def scan(path, look):
    """look(entry) -> a result or None (go on), over the conversation's entries last first, from the file's end only
    (TAIL_BYTES). -> the first result, or None."""
    for size in TAIL_BYTES:
        es, whole_file = tail_entries(path, size)
        for e in es:
            r = look(e)
            if r is not None:
                return r
        if whole_file:
            break
    return None


def main_turn(e):
    """A user or assistant entry of the main conversation (not a subagent's)."""
    return e.get('type') in ('user', 'assistant') and not e.get('isSidechain') and isinstance(e.get('message'), dict)


def interrupted_after(agent, at):
    """The conversation's last user or assistant entry is "[Request interrupted by user...]", written at or after at
    (an Esc in the screen ends the turn and Claude Code runs no Stop hook for it)."""
    path = conversation(agent)
    if not path:
        return False

    def look(e):
        if not main_turn(e):
            return None
        if e['type'] != 'user':
            return False
        c = e['message'].get('content')
        texts = [c] if isinstance(c, str) else [x.get('text') for x in c if isinstance(x, dict)] if isinstance(c, list) else []
        t = iso_s(e.get('timestamp'))
        return any(isinstance(x, str) and x.startswith(INTERRUPTED) for x in texts) and t is not None and t >= at
    return scan(path, look) is True


def screen_busy(agent):
    """A turn of the CLI in the eca screen is running (see the head of this file)."""
    p = os.path.join(agent, 'eca', BUSY_FILE)
    try:
        at = os.stat(p).st_mtime
    except OSError:
        return False
    try:
        with open(p) as fh:
            v = json.load(fh).get('at')
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            at = v
    except (OSError, ValueError, AttributeError):
        pass
    if time.time() - at > BUSY_MAX_S:
        return False
    if not screen_open(agent):
        return False
    return not interrupted_after(agent, at)


def free(agent):
    """Told at once: the agent is idle and no turn runs in its eca screen."""
    return idle(agent) and not screen_busy(agent)


# ---------- the context ----------
def context(agent):
    """-> the tokens of the agent's context now, or None (not known)."""
    path = conversation(agent)
    if path:
        def look(e):
            if e.get('type') == 'system' and e.get('subtype') == 'compact_boundary':
                return -1          # compacted after the last answer: not known until the next one
            if not main_turn(e) or e['type'] != 'assistant' or e.get('isApiErrorMessage'):
                return None
            u = e['message'].get('usage')
            if not isinstance(u, dict):
                return None
            n = sum(u.get(k) for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')
                    if whole(u.get(k)))
            return n if n > 0 else None
        n = scan(path, look)
        if n is not None:
            return n if n >= 0 else None
    rc, out = req(agent, ['agent', 'tokens', '-j'])
    try:
        last = json.loads(out.strip().splitlines()[-1]).get('last') if rc == 0 else None
    except (ValueError, IndexError, AttributeError):
        last = None
    if not isinstance(last, dict):
        return None
    if whole(last.get('ctx')):
        return last['ctx']
    # an eca's "in" adds up every API round trip of a turn (far bigger than the context): not used
    if not os.path.isdir(os.path.join(agent, 'eca')) and whole(last.get('in')):
        return last['in']
    return None
