# ecaquota.py: "X eca quota [-t S]", the agent's side of aos-eca-usage (aos-spec/agent/eca/eca-usage): /usage typed into its own idle screen and the panel read; a mixin of agent.Agent.
# It runs in the agent, which holds the screen's tmux also when it is shut in; the state it must see first is asked by calling the agent's own methods, never by a
# request to itself. Exit codes and the JSON line are those of "Exit codes of eca-usage".
import io
import json
import select
import threading
import time

import aos_lib as L
import ecaa2a as A2A
import ecausage as U
from agentbase import reply

TYPE_GAP = 1.0      # between typing /usage and Enter (the autocomplete list settles; as tried by hand)
POLL = 0.5
WAIT_MAX = 120      # -t at most: one reading holds the others off this long
WAIT = 15.0         # -t: how long to wait for the panel's windows after Enter


def ready(x, st):
    """Everything that must hold before a key is typed. -> None or why not (English)."""
    cli = st.get('cli', '').split()
    if not cli or cli[0] != 'claude':
        return f'the screen\'s CLI is {cli[0] if cli else "unknown"}, not Claude Code: /usage is a Claude Code command'
    if st['state'] != 'idle':
        return f'the agent is not idle (agent status: {st["state"] or "unknown"}); try when it is'
    if not st.get('screen', '').startswith('open'):
        return f'no screen open (open one with: aos req {x} eca open)'
    if st.get('a2a', '').startswith('on') and A2A.is_busy(x):
        return 'the CLI in the screen is in a turn (its hooks\' mark X/eca/busy is there: a prompt taken in, no stop yet); try when it is idle'
    rc, screen = U.capture(x, True)
    if rc != 0:
        return f'cannot read the screen (tmux capture-pane exited {rc})'
    if U.busy_shown(screen):
        return f'the CLI in the screen is in a turn ("{U.BUSY_MARK}" on the screen); try when it is idle'
    box = U.input_state(screen)
    if box == 'typed':
        return 'the screen\'s input box has text in it (someone is typing there); nothing typed over it'
    if box != 'empty':
        return 'cannot find Claude Code\'s empty input box on the screen (a dialog or a panel open?); attach to look'
    return None


def hung_up(stdin):
    """Has the caller closed the connection (a caller that only ended its stdin has not)."""
    try:
        p = select.poll()
        p.register(stdin.fileno(), 0)
        return any(e & (select.POLLHUP | select.POLLERR) for _, e in p.poll(0))
    except (AttributeError, OSError, ValueError):      # over .in/.out: not known
        return False


def measure(x, wait, gone):
    """Type /usage, wait for the windows (no longer once gone()), Escape if the panel is there. -> (0, windows) or (rc, why)."""
    if U.keys(x, U.COMMAND, literal=True) != 0:
        return 4, 'tmux send-keys failed; nothing may have been typed'
    time.sleep(TYPE_GAP)
    rc, screen = U.capture(x, True)
    if rc != 0 or not U.typed_shown(screen):
        U.keys(x, *['BSpace'] * len(U.COMMAND))      # take back only what was typed; Enter is never pressed
        return 1, (f'"{U.COMMAND}" did not show alone in the input box after typing it (someone typed at the same '
                   f'time?); took it back with {len(U.COMMAND)} backspaces, nothing sent')
    if U.keys(x, 'Enter') != 0:
        return 4, 'tmux send-keys Enter failed'
    end, last, wins, text = time.time() + wait, None, [], ''
    try:
        while time.time() < end and not gone():
            time.sleep(POLL)
            rc, text = U.capture(x, False)
            wins = U.parse_usage(text) if rc == 0 else []
            if wins and wins == last:      # the same twice in a row: the panel has settled
                return 0, wins
            last = wins
    finally:
        rc, screen = U.capture(x, True)      # close the panel; where the input box is back, an Escape could stop a person's turn
        if rc != 0 or not (U.busy_shown(screen) or U.input_state(screen) in ('empty', 'typed')):
            U.keys(x, 'Escape')
    if wins:
        return 0, wins
    if 'Usage' in text:
        return 4, f'the panel showed but no usage window ("<title>" / "N% used" / "Resets ...") could be read in {wait:g} s'
    return 4, f'the usage panel did not show within {wait:g} s after /usage'


class QuotaMixin:
    """eca quota: one reading of the panel at a time."""

    def eca_quota(self, cli, words, stdin, out):
        p = L.AP('eca quota')
        p.add_argument('-t', type=float, default=WAIT)
        a = p.parse_args(words)
        if not 0 < a.t <= WAIT_MAX:
            return reply(out, 2, f'eca quota: -t wants seconds > 0, at most {WAIT_MAX}, not {a.t:g}')
        if cli is None:
            return reply(out, 1, 'the llm of this eca is no CLI adapter: there is no /usage to read; nothing typed')
        lock = self.__dict__.setdefault('quota_lock', threading.Lock())      # two readings would type into each other
        if not lock.acquire(blocking=False):
            return reply(out, 1, 'another eca quota is reading the panel now; nothing typed')
        try:
            text = io.StringIO()
            self.eca_peek(cli, 'status', text)      # the lines "eca peek status" answers
            lines = text.getvalue().splitlines()
            st = {'state': lines[0].strip()}
            for ln in lines[1:]:
                k, _, v = ln.partition(': ')
                st[k] = v.strip()
            x = self.root()
            why = ready(x, st)
            if why:
                return reply(out, 1, why + '; nothing typed')
            rc, got = measure(x, a.t, lambda: self.stopping or hung_up(stdin))
            if rc:
                return reply(out, rc, got)
            out.write(json.dumps({'at': int(time.time()), 'windows': got}, ensure_ascii=False) + '\n')
            return 0
        finally:
            lock.release()
