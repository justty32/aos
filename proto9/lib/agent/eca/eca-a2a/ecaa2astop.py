# ecaa2astop.py: has the turn of the screen's CLI ended at its Stop hook, or does it go on because another Stop hook blocked it?
# Claude Code runs all Stop hooks at once and ours is not told what the others answered ("The turn goes on after a Stop" in
# aos-spec/agent/eca/eca-a2a/events). So eca-a2a-hook keeps the Stop in X/eca/a2a/stopping (begin) and leaves a process of
# its own behind (detach, watch), which looks at what the CLI itself says next:
#   <CLAUDE_CONFIG_DIR or ~/.claude>/sessions/<the CLI's pid>.json, "status": busy or waiting while the turn goes on,
#     another word once it ended, some 10 ms after the last Stop hook (seen with 2.1.358; a background shell: shell);
#   its conversation file, a line system/turn_duration at each true end: read because the status stays busy while a
#     background subagent runs, and when a queued message starts the next turn at once (that turn's first line follows).
# Then take() takes the busy mark off and writes the stop line. The next hook of the CLI may be first: the same turn's Stop
# (stop_hook_active), StopFailure or Interrupt drops the kept Stop, a hook of another turn ends it. A CLI that says no
# status (another version): begin() is False, and the turn ends at the Stop hook as it did before.
import datetime
import json
import os
import time
import uuid

import ecaa2a as A
from aos_file import write_json

GOES_ON = ('busy', 'waiting')  # the CLI's status while a turn runs (waiting: on a person's yes); any other: no turn runs
AT_ONCE_S = 0.5                # an idle CLI this soon after the Stop: the turn ended (no other hook held it up)
IDLE_S = 1.0                   # later, idle alone does not tell: an Escape or an error may have ended the turn that went on, its
# hook comes a moment after the status; the conversation file says a true end within 0.1 s, and after this time idle counts all the same
NEXT_S = 0.3                   # after the end line: how long a queued message's turn has to show


def path(root):
    return os.path.join(root, 'eca', 'a2a', A.STOPPING)


def kept(root):
    """The Stop kept in X/eca/a2a/stopping ({"token", "prompt", "text", "at"}), or None."""
    try:
        with open(path(root)) as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def status(cli):
    """What the CLI with the pid cli says it does (its status), or None when it does not say."""
    conf = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')
    try:
        with open(os.path.join(conf, 'sessions', f'{cli}.json')) as fh:
            s = json.load(fh).get('status')
        return s if isinstance(s, str) and s else None
    except (OSError, ValueError, AttributeError):
        return None


def begin(root, p, at, cli):
    """The Stop hook (its JSON p, come at at) of the CLI with the pid cli: keep it -> what watch() needs, or False when that
    CLI says no status: nothing would tell the end."""
    if not cli or status(cli) is None:
        return False
    conv, size = p.get('transcript_path'), 0
    try:
        size = os.path.getsize(conv) if isinstance(conv, str) else 0
    except OSError:
        pass
    text, pid, token = p.get('last_assistant_message'), p.get('prompt_id'), uuid.uuid4().hex[:12]
    with A.locked(root):
        write_json(path(root), {'token': token, 'prompt': pid if isinstance(pid, str) else None,
                                'text': text if isinstance(text, str) else '', 'at': at}, ensure_ascii=True)
    return token, cli, conv if isinstance(conv, str) else '', size, at


def take(root, token=None, ended=True, mark=None):
    """The kept Stop (only the one with this token, when given) is decided, once, by who gets it here: ended: it was the end of its
    turn, the stop line is written, when someone reads it; else it goes with no line. mark: what becomes of the busy
    mark: None: off; a prompt_id: that turn runs now; False: left as it is. All of it under the lock, so that the next
    prompt's hook comes before or after the whole. -> whether there was one."""
    with A.locked(root):
        d = kept(root)
        if d is None or token and d.get('token') != token:
            return False
        try:
            os.remove(path(root))
        except OSError:
            return False
        if mark:
            A.busy_on(root, mark)
        elif mark is None:
            A.mark_busy(root, False)      # before the stop line: eca-llm's round ends on it, and the agent is free then
        row = {'at': round(time.time(), 3), 'ev': 'stop', 'text': d.get('text') or ''}
        if ended and A.wanted(root, row):
            A.put_held(root, row)
    return True


def by_hook(root, ev, p):
    """The next hook of the CLI came (its event ev, its JSON p) while a Stop is kept -> whether that Stop was a turn's end:
    not when it is the same turn's Stop again, its failure or its interrupt: the turn had gone on."""
    d = kept(root)
    if d is None:
        return False
    same = d.get('prompt') == p.get('prompt_id') and (ev != 'Stop' or bool(p.get('stop_hook_active')))
    if ev == 'UserPromptSubmit':
        if same and p.get('prompt_id'):      # typed or put in while the Stop hooks ran: it is queued, nothing is decided by it
            return False
        return take(root)
    if ev == 'SessionStart':
        return take(root)
    return take(root, ended=not same, mark=False) and not same


class Conv:
    """The CLI's conversation file from the Stop on: look() reads what is new -> .over: the end line of the turn was seen;
    .next: the prompt_id of a turn that began after it."""

    def __init__(self, f, pos, at, prompt):
        self.f, self.pos, self.at, self.prompt, self.buf = f, pos, at, prompt, b''
        self.over, self.next = False, None

    def look(self):
        try:
            with open(self.f, 'rb') as fh:
                fh.seek(self.pos)
                new = fh.read()
        except OSError:
            return
        self.pos += len(new)
        *lines, self.buf = (self.buf + new).split(b'\n')
        for line in lines:
            if b'turn_duration' not in line and not (self.over and b'promptId' in line):
                continue
            try:
                d = json.loads(line)
                if d.get('type') == 'system' and d.get('subtype') == 'turn_duration':
                    t = datetime.datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00')).timestamp()
                    self.over = self.over or t >= self.at - 0.01      # an earlier turn's line may be written late
                elif self.over and not self.next and d.get('type') == 'user' and not d.get('isSidechain') \
                        and d.get('promptId') != self.prompt:
                    self.next = d.get('promptId')
            except (ValueError, KeyError, TypeError, AttributeError):
                continue


def watch(root, token, cli, conv, size, at):
    """The process left behind by the Stop hook: until the kept Stop is decided, by the CLI's next hook or here -> True when it was the
    end and was taken here (the caller emits eca_stop). A CLI that died in the turn: no stop line, the turn did not end."""
    began, over, idle = time.monotonic(), None, None
    c = Conv(conv, size, at, (kept(root) or {}).get('prompt'))
    while (now := time.monotonic()) - began < A.BUSY_MAX_S:
        d = kept(root)
        if d is None or d.get('token') != token:
            return False
        alive, st = os.path.exists(f'/proc/{cli}'), status(cli)
        c.look()
        if c.over:
            over = over or now
            quiet = st not in GOES_ON and not A.queued(root)
            if c.next or quiet or not alive or now - over >= NEXT_S:
                return take(root, token, mark=c.next)
        elif not alive:
            take(root, token, ended=False)
            return False
        elif st in GOES_ON:
            idle = None
        else:
            idle = idle or now
            if now - began < AT_ONCE_S and not A.queued(root) or now - idle >= IDLE_S:
                return take(root, token)
        time.sleep(0.01 if now - began < 1 or over or idle else 0.05 if now - began < 10 else 0.25)
    return False


def detach(work):
    """Run work() in a process of its own that holds nothing of the hook's (the CLI waits for the hook's end and its output)."""
    if os.fork():
        return
    try:
        os.setsid()
        null = os.open(os.devnull, os.O_RDWR)
        for fd in (0, 1, 2):
            os.dup2(null, fd)
        os.closerange(3, 1024)
        work()
    except Exception:      # noqa: BLE001 -- nobody reads it; the next hook decides
        pass
    finally:
        os._exit(0)
