# agenttimeout.py: the llm time limit of an agent: the limit, "X agent llm timeout", and the reminder before a cut-off (or given-way) round.
# A mixin of agent.Agent; "The llm time limit" in aos-spec/agent (timeout.md), and eca's own default in
# aos-spec/agent/eca/timeout. The round that calls the llm and kills it at the limit is in agentround.py.
from agentbase import ECA_LLM_TIMEOUT, LLM_TIMEOUT

# "Reminder when sent again": put in front of the words of a round cut off by the time limit when they go again
CUT_NOTE = '(the last try at this was cut off after {:g} s; check what is already done before doing it again)'
# the same for a round stopped because a person opened the screen ({:g}: the seconds its model call had run)
YIELD_NOTE = ('(a person opened your screen {:.0f} s into this and it was stopped; a tool shown as killed or interrupted may have run; '
              'what was asked may have been finished in the screen since: look at the conversation and the files, do not repeat what is done, then answer)')


class TimeoutMixin:
    """The limit of one model call, set, printed, and the reminder put before a round it cut off (or one that gave way)."""

    def llm_default(self):
        """The default limit: a declared eca's 10800 ("The CLI adapter's limit" in aos-spec/agent/eca/timeout; whether it
        is an eca is its declaration, not its llm), else 300."""
        return ECA_LLM_TIMEOUT if self.ext_here('eca') else LLM_TIMEOUT

    def llm_limit(self):
        """The seconds one llm call may take: the one set, else the default ("Where the limit comes from" in
        aos-spec/agent/timeout). S/agent/llm-timeout is set at the first start (apply_source); "X agent llm timeout" sets
        it later and is kept in save.json, which a start reads after the source, so the command wins."""
        with self.cv:
            t = self.llm_timeout
        if isinstance(t, (int, float)) and not isinstance(t, bool) and t > 0:
            return t
        return self.llm_default()

    def h_llm_timeout(self, rest, out):
        """X agent llm timeout [<seconds> | default] ("llm timeout" in aos-spec/agent/timeout) -- print the limit (and where
        it comes from), set one (kept across a restart: save.json), or go back to the default."""
        from agentbase import reply
        if not rest:
            with self.cv:
                t = self.llm_timeout
            eca = self.ext_here('eca')
            dflt = self.llm_default()
            if isinstance(t, (int, float)) and not isinstance(t, bool) and t > 0:
                out.write(f'{t:g} s (set; "agent llm timeout default" goes back to {dflt:g} s)\n')
            else:
                out.write(f'{dflt:g} s (the default{" of an eca" if eca else ""})\n')
            return 0
        if len(rest) == 1 and rest[0] == 'default':
            with self.cv:
                self.llm_timeout = None
            return 0
        try:
            v = float(rest[0]) if len(rest) == 1 else 0.0
        except ValueError:
            v = 0.0
        if not 0 < v < float('inf'):
            return reply(out, 2, 'usage: agent llm timeout [<seconds> | default]   (seconds: a number more than 0)')
        with self.cv:
            self.llm_timeout = int(v) if v == int(v) else v
        return 0

    @staticmethod
    def timed_out(rc, sec, limit, ns):
        """run_capture killed the llm at the limit (124 after the limit; an llm that exits 124 by itself earlier is not)."""
        return rc == 124 and 'why' not in ns and sec >= limit

    def cut_note(self, r, req):
        """(with self.cv held) "Reminder when sent again" in aos-spec/agent/timeout: the words of a round cut off by the time limit go to the model again with
        CUT_NOTE as a line in front of the round's first sentence (the cut one's go first), both in "round" and in its
        entry of the history sent -- only in what is sent, not in the history kept (it is not something anyone said).
        A round that gave way while its call ran (r['yielded']) gets YIELD_NOTE instead, but not before a "/" command."""
        first = next((i for i in r['ids'] if i in r['entries']), None)
        if first is None:
            return
        e, y = r['entries'][first], r.get('yielded')
        if y and y.get('ran') is not None:
            if str(e.get('text', '')).lstrip().startswith('/'):      # a note in front and it would no longer be a command
                return
            note = YIELD_NOTE.format(y['ran']) + '\n'
        elif r.get('cut'):
            note = CUT_NOTE.format(r['cut']) + '\n'
        else:
            return
        for k, h in enumerate(self.history):
            if h is e:
                req['history'][k]['text'] = note + str(req['history'][k].get('text', ''))
                break
        for item in req['round']:
            if item['id'] == first:
                item['text'] = note + item['text']
                break
