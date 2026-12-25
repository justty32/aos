# agentecacall.py: "No open while running outside the screen" in aos-spec/agent/eca: a screen and a model call without it never run together; a mixin of agent.Agent.
# llm_begin / llm_end mark a model call in flight (every agent's rounds and compact call them; compact's llm_begin has a time limit); eca open claims the
# screen only while none is (screen_claim), and no call starts while the screen is opening. A round's call on an eca
# also takes in sentences said meanwhile (agentinterject.py) from llm_begin to llm_end.
import threading, time

OPEN_WAIT = 600        # "No open while running outside the screen" in aos-spec/agent/eca: eca open --wait with no number waits at most 600 s for the model call to end


class CallMixin:
    """The model call in flight, as eca open sees it."""

    # ----- "No open while running outside the screen" in aos-spec/agent/eca: a screen and a model call without it never run together -----
    # What counts: a model call in flight (llm_begin .. llm_end) while the screen is not open. It is a round's call
    # (agentround) or compact's summary (agentcompact: eca-llm runs the same CLI conversation for it). Not counted:
    # messages waiting in the inbox with no round running, and a round between two calls (its before_llm hooks, paused,
    # its tools: an eca's CLI calls its tools itself, inside the call, so for an eca a tool running is a call in flight):
    # eca-llm looks at the screen when it starts, so a call started after the screen opened goes into the screen
    # (eca-a2a) or is blocked ("Blocked while the screen is open"), never a second CLI. A call that started while the screen was open (into the
    # screen) and is still waiting when the screen went ("close") counts too: refused the same (ours, rare).
    round_waits = False      # (self.cv) a round's llm_begin waits for the screen to be opened (agentyield: its round has stopped there)

    def llm_begin(self, what, until=None):
        """Before the llm is run (what: 'round' | 'compact'): wait while eca open is opening the screen (seconds at most),
        then mark the call in flight. Every agent does this; only an eca's open looks at it. -> True.
        until (time.monotonic(); compact's "Time limit before the model call" in aos-spec/agent/compact): when the agent is stopping or
        the time is up (also while waiting for the screen: in steps of 0.5 s or what is left) -> False, the call is not marked
        and the caller does not call llm_end."""
        if hasattr(self, 'screen_let_go'):
            self.screen_let_go()
            self.screen_old_end()
        with self.cv:
            while getattr(self, 'screen_opening', False) and not self.stopping:
                if until is not None and until - time.monotonic() <= 0:
                    return False
                self.round_waits = self.round_waits or what == 'round'
                self.cv.wait(0.5 if until is None else max(min(0.5, until - time.monotonic()), 0.01))
            if what == 'round':
                self.round_waits = False
            if until is not None and (self.stopping or time.monotonic() >= until):
                return False
            calls = getattr(self, 'llm_calls', None)
            if calls is None:
                calls = self.llm_calls = []
            # a list in case two ever overlap (compact waits for the stop, so they should not); 'cli': which CLI the llm line names now
            line = getattr(self, 'eca_cli', lambda: None)()      # (compact-hold's stand-in for an agent has none)
            calls.append({'what': what, 'since': time.time(), 'tid': threading.get_ident(), 'cli': line and line[0]})
            self.llm_call = calls[0]
            had, self.kept_bg = getattr(self, 'kept_bg', None), None      # a CLI on record is this call's now
        if had:
            self.update_state()
        self.interject_begin(what)      # "Joining a running turn" in aos-spec/agent/eca (agentinterject.py)
        return True

    def llm_end(self):
        self.interject_end()
        with self.cv:
            calls = getattr(self, 'llm_calls', [])
            me = next((c for c in calls if c['tid'] == threading.get_ident()), calls[0] if calls else None)
            if me is not None:
                calls.remove(me)
            self.llm_call = calls[0] if calls else None      # still set while another call runs
            self.cv.notify_all()
        if not self.llm_call and hasattr(self, 'kept_watch'):
            self.kept_watch()      # a CLI that stayed after this call (agentkept.py)

    def screen_release(self):
        """(not with self.cv held) Give the claim of screen_claim back."""
        with self.cv:
            self.screen_opening = False
            self.cv.notify_all()

    def call_words(self, c):
        """(what, since when) of the call c in flight, for a refusal."""
        since = time.strftime('%H:%M:%S', time.localtime(c['since']))
        return ('round' if c['what'] == 'round' else 'compact (its summary)'), since

    def busy_refusal(self, c):
        """The refusal of an open that does not wait, while the call c runs."""
        what, since = self.call_words(c)
        return (f'eca open: a {what} is running without the screen (since {since}); open it when the {what.split()[0]} is done, or: '
                f'eca open --wait [S] (waits for it, at most S s, {OPEN_WAIT} by default). Nothing opened: the screen and that model '
                f'call would work on the same conversation at once')

    def screen_claim(self, wait, end=None):
        """(not with self.cv held) None = the screen may open now (no model call is in flight; none starts until it is
        open: screen_opening), else why not (English). wait: None = refuse at once; S = wait at most S s (cv.wait gives
        the lock up while it waits), or until end (time.time()) when given: one deadline with other waits."""
        if end is None and wait is not None:
            end = time.time() + wait
        with self.cv:
            while True:
                c = getattr(self, 'llm_call', None)
                if c is None and not getattr(self, 'screen_opening', False):
                    self.screen_opening = True
                    return None
                if self.stopping:
                    return 'eca open: the agent is stopping; nothing opened'
                if c is not None:
                    what, since = self.call_words(c)
                    if end is None:
                        return self.busy_refusal(c)
                    if time.time() >= end:
                        return (f'eca open --wait: waited {wait:g} s and the {what} is still running without the screen '
                                f'(since {since}; its model call may take up to {self.llm_limit():g} s); nothing opened. '
                                f'Wait longer: eca open --wait <seconds>')
                self.cv.wait(0.5 if end is None else max(0.01, min(0.5, end - time.time())))

