# agentkept.py: the CLI that stays after its round (on record in X/eca/interject/cli): the agent sees it, says it in status, ends it; a mixin of agent.Agent.
# "A CLI that stays", "What ends it" and "Refused while it stays" of the background branch of aos-spec/agent/eca. A record is
# one of a CLI that stays only while no model call is in flight (during a call it is that call's keeper, ecallmkeep.py).
# Seen at the end of a call and whenever a request asks (eca open | close, agent clear | compact); while one is there a
# thread looks every KEPT_POLL s and as soon as it ends, and there is none otherwise. Ended: eca close, the agent stopping,
# its start (one left by a killed agent), a call cancelled or out of time. Nothing here waits on a process or a file with self.cv held. The llm
# time limit on it is the keeper's, not the agent's. "Its own turns": what one said (X/eca/own/<n>.json, the keeper's) is
# taken in once, into history and as the event background_done: at each look, so also at the end of a call, and at start.
import json
import os
import select
import threading
import time

import aos_kill as K
import aos_time
import ecainterject as I
from agentbase import log, reply

KEPT_POLL = 1.0      # seconds between two looks while a CLI stays; its end is seen at once (kept_wait)
WAIT_POLL = 0.2      # seconds between two looks of eca open --wait
END_WAIT = 5.0       # seconds waited for what was ended to be gone
BACKGROUND_TEXT = 'only background work left'       # status's words while jobs run
BACKGROUND_ENV = 'AOS_ECA_BACKGROUND_TEXT'          # of the agent process: other words
OWN_TURN_TEXT = 'a turn of the CLI\'s own'
NAMED = 3           # background tasks named in the status line


def named(tasks):
    out = [f'{x["type"]} {x["what"]}' for x in tasks[:NAMED]]
    if len(tasks) > NAMED:
        out.append(f'and {len(tasks) - NAMED} more')
    return f'{len(tasks)} ({"; ".join(out)})'


def status_line(b):
    """b = {"since", "tasks", "turn"} -> the "background:" line: "background: <words> since <UTC>[: the jobs]"."""
    if b.get('turn'):
        words = OWN_TURN_TEXT
    elif b['tasks']:
        words = ' '.join(os.environ.get(BACKGROUND_ENV, '').split()) or BACKGROUND_TEXT
    else:
        words = 'a CLI stays'      # nothing said of what it does
    return f'background: {words} since {aos_time.utc_iso(b["since"])}' + (f': {named(b["tasks"])}' if b['tasks'] else '')


def what_runs(b):
    """For a refusal or a log line."""
    parts = ([OWN_TURN_TEXT] if b.get('turn') else []) + ([named(b['tasks'])] if b['tasks'] else [])
    return ', '.join(parts) or 'nothing listed'


class KeptMixin:
    """The CLI that stays, as the agent sees it."""

    kept_bg = None          # (self.cv) what status says of it between calls, None: none
    kept_looking = False    # (self.cv) the thread runs
    kept_lock = threading.Lock()      # one ending at a time (one agent a process)
    own_lock = threading.Lock()       # one take-in at a time
    own_in = set()                    # (own_lock; one agent a process) files taken in that no save has kept yet: not removed, not taken in again

    def own_take(self):
        """(self.cv not held) Take in X/eca/own/*.json, in order: one history entry, saved, the event, then the file removed.
        Not while stopping (they are taken in at the next start)."""
        if not self.proc or not self.ext_here('eca'):
            return
        with self.own_lock:
            for path in I.own_files(self.proc):
                if path in self.own_in:      # in the history already, only its save did not go through
                    if self.save() is None:
                        I.remove(path)
                        self.own_in.discard(path)
                    continue
                try:
                    with open(path, encoding='utf-8') as fh:
                        d = json.load(fh)
                    at, text = str(d['at']), str(d['text'])
                except (OSError, ValueError, KeyError, TypeError):
                    I.remove(path)
                    continue
                with self.cv:
                    if self.stopping:
                        return
                    if not os.path.exists(path):      # agent clear dropped it
                        continue
                    self.history.append({'role': 'assistant', 'text': text})
                why = self.save()
                self.fire('background_done', {'at': at, 'text': text})
                if why:      # not on disk yet: the file stays until a save works, so a cut loses nothing
                    self.own_in.add(path)
                else:
                    I.remove(path)

    def kept(self):
        """(self.cv not held) -> the record {"keeper", "cli"} with one of the two alive (pid AND start time), or None. A
        record with neither is removed: nothing is signalled."""
        if not self.proc or not self.ext_here('eca'):
            return None
        rec = I.record(self.proc)
        if rec is None:
            return None
        if any(x and K.proc_alive(x) for x in rec.values()):
            return rec
        I.clear_dead(self.proc)
        return None

    def kept_about(self):
        """(a record is there) -> {"since", "tasks", "turn"}: what the keeper's "background" file says, else since the record."""
        return I.background(self.proc) or {'since': I.record_since(self.proc) or time.time(), 'tasks': [], 'turn': False}

    def kept_look(self):
        """(self.cv not held) Set what status says. -> False when nothing stays (or a call is in flight)."""
        rec = None if getattr(self, 'llm_call', None) else self.kept()
        b = self.kept_about() if rec else None
        self.own_take()      # after the record was looked at: a keeper writes these before it removes it
        with self.cv:
            if getattr(self, 'llm_call', None):      # begun meanwhile: its own
                b = None
            changed, self.kept_bg = b != self.kept_bg, b
        if changed:
            self.update_state()
        return b is not None

    def kept_wait(self):
        """(self.cv not held) Sleep until the next look: KEPT_POLL at most, less when what stays ends, so status does not name
        a CLI that is gone."""
        rec = I.record(self.proc)
        # the keeper first: it removes the folder, then ends; the CLI only when the keeper is gone
        x = next((rec[k] for k in ('keeper', 'cli') if rec[k] is not None and K.proc_alive(rec[k])), None) if rec else None
        if x is None:
            time.sleep(WAIT_POLL)      # nothing to wait on
            return
        try:
            fd = os.pidfd_open(x[0])
        except (AttributeError, OSError):
            time.sleep(WAIT_POLL)
            return
        try:
            if K.proc_alive(x):      # after the open: the pid may have gone to another process
                p = select.poll()
                p.register(fd, select.POLLIN)
                p.poll(KEPT_POLL * 1000)
        finally:
            os.close(fd)

    def kept_watch(self):
        """(self.cv not held) Look now; while something stays, one thread goes on looking."""
        if not self.kept_look():
            return
        with self.cv:
            if self.kept_looking or self.stopping:
                return
            self.kept_looking = True

        def run():
            try:
                while not self.stopping:
                    self.kept_wait()
                    if not self.kept_look():
                        break
            finally:
                with self.cv:
                    self.kept_looking = False
            if not self.stopping and self.kept_look():      # one that came as the thread ended
                self.kept_watch()
        threading.Thread(target=run, daemon=True).start()

    def kept_end(self, why, wait=END_WAIT):
        """(self.cv not held) End the keeper, the CLI and all below them, wait until they are gone (at most wait s), say it in
        X/log. -> what ran (English), or None when nothing was on record."""
        with self.kept_lock:
            rec = self.kept()
            if rec is None:
                return None
            what = what_runs(self.kept_about())
            tops = [x for x in rec.values() if x and K.proc_alive(x)]
            procs = tops + K.procs_below(*[x[0] for x in tops])
            I.end(self.proc)
            until = time.monotonic() + wait
            while any(K.proc_alive(x) for x in procs) and time.monotonic() < until:
                time.sleep(0.02)
            left = [str(x[0]) for x in procs if K.proc_alive(x)]
            log(f'eca: the CLI on record was ended ({why}); it ran: {what}'
                + (f'; still there after {wait:g} s: pid {" ".join(left)}' if left else ''))
        self.kept_look()
        return what

    # ----- "Refused while it stays" -----
    def kept_stays(self):
        """(self.cv not held) -> (since as UTC, what runs) of a CLI that stays, or None. Noticing one starts the looking."""
        if getattr(self, 'llm_call', None) or self.kept() is None:
            return None
        b = self.kept_about()
        self.kept_watch()
        return aos_time.utc_iso(b['since']), what_runs(b)

    def kept_refusal(self, verb):
        """(self.cv not held; PLUG 'at' cli_stays) -> why agent <verb> (clear, compact) is refused while a CLI stays, else None."""
        got = self.kept_stays()
        if got is None:
            return None
        return (f'cannot {verb}: a CLI stays since {got[0]}, running: {got[1]}; run "eca close" first (it ends that work), then '
                f'{verb} again; nothing changed')

    def kept_close(self, out):
        """eca close with no screen: end the CLI that stays; refused while the agent is busy, as with a screen."""
        busy = 'eca close: it is answering (agent status: busy); close it after this round'
        with self.cv:
            if self.state == 'busy':
                return reply(out, 1, busy)
        refused = self.screen_claim(None)      # no call starts while it is ended
        if refused:
            return reply(out, 1, busy)
        try:
            what = self.kept_end('closed by eca close')
        finally:
            self.screen_release()
        out.write('no screen open\n' if what is None else
                  f'closed the CLI that stayed and what ran in it ({what}); the conversation is kept\n')
        return 0

    def kept_claim(self, wait, end):
        """(self.cv not held) screen_claim, and no CLI stays: None = the screen may open now (claimed), else why not. With
        wait, one deadline (end) for the model call and the staying CLI; while that one is waited for the claim is given
        up, so rounds can go on."""
        while True:
            refused = self.screen_claim(wait, end)
            if refused:
                return refused
            got = self.kept_stays()
            if got is None:
                return None
            self.screen_release()
            if end is None:
                return (f'eca open: a CLI stays since {got[0]}, running: {got[1]}; nothing opened. End it: eca close; or: eca open '
                        f'--wait [S] (waits for it, at most S s)')
            if time.time() >= end:
                return (f'eca open --wait: waited {wait:g} s and a CLI still stays since {got[0]}, running: {got[1]}; nothing opened. '
                        f'End it: eca close; or wait longer: eca open --wait <seconds>')
            time.sleep(WAIT_POLL)

    def kept_procs(self):
        """(self.cv not held; PLUG 'at' call_procs) {pid: what} of the processes of a round's call in flight that are not its
        children: the keeper holding its CLI (compact's "asked from inside the round" goes by parents)."""
        c = getattr(self, 'llm_call', None)
        if not c or c['what'] != 'round' or not self.proc or not self.ext_here('eca'):
            return {}
        rec = I.record(self.proc)
        return {rec['keeper'][0]: 'the model call'} if rec and K.proc_alive(rec['keeper']) else {}

    def kept_start(self):
        """At the agent's start (PLUG's screen_after_start): say which process the keeper is to watch; a CLI on record now was
        left by an earlier run (no call of this one is in flight under the claim): ended."""
        if not self.proc or not self.ext_here('eca'):
            return
        I.set_agent(self.proc, self.llm_limit())
        self.own_take()      # said while this agent was stopped, or left by an earlier run
        if self.screen_claim(None):
            return      # a call runs already: its eca-llm ended what was on record
        try:
            self.kept_end('left by an earlier run of this agent')
        finally:
            self.screen_release()
        self.own_take()      # what the one ended had said meanwhile
