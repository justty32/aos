# eca_ext.py: what carrying eca does to the agent's ext lists, llm argv and calls; a mixin of agent.Agent.
# eca's PLUG 'ext' (agenteca.py) names these: X ext add eca's folder (eca_take_on, after agentext.dom_take_on wrote its register), what
# X ext rm eca says (note_eca_off), what X agent ext rm llm-self says on eca-llm (eca_note_llm_self); its 'at': X/eca/.exec at the start
# (eca_loaded), eca-llm without AOS_AGENT_SELF (eca_selfless). eca-a2a, an extension of the eca level: a2a_on, ext_a2a.
import ecalib


class EcaExtMixin:
    """eca's switches and its answers at the body's points (eca's PLUG): a mixin of agent.Agent."""

    def eca_take_on(self):
        """X ext add eca, after its register is written (agentext.dom_take_on): its folder X/eca/ and the attach program
        X/eca/.exec ("Where eca's things are")."""
        if self.proc:
            ecalib.eca_dir(self.proc)

    def eca_loaded(self):
        """(PLUG 'at' ext_loaded) X/eca/.exec from the start ("Where eca's things are")."""
        if self.proc and self.ext_here('eca'):
            ecalib.eca_dir(self.proc)

    def note_eca_off(self):
        """X ext rm eca leaves an open screen as it is (removing is a declaration only); say how to end it."""
        if not self.proc or not self.screen_up():
            return ''
        return ('its eca screen is still open and "X eca close" no longer answers; it closes when the agent stops, or '
                f'"X ext add eca" then "X eca close", or: {" ".join(ecalib.tmux_argv(self.root()))} kill-server')

    def eca_note_llm_self(self):
        """What X agent ext rm llm-self says when the llm is eca-llm (a wca's: agentwca.wca_note_llm_self)."""
        if self.eca_cli() is not None:
            return 'eca-llm needs llm-self: from its next call it gets no AOS_AGENT_SELF (no kept conversation, no tools)'
        return ''

    def eca_selfless(self, run, env, compact=False):
        """(PLUG 'at' llm_selfless) the llm call about to go out with env, which does not name this agent
        (agenttools.llm_selfless) -> why it is refused, or None. eca-llm then has no root: compact's call is refused (the CLI
        would write the summary without the entries it replaces: "No compacting without AOS_AGENT_SELF" in
        aos-spec/agent/eca/restart); a round on Claude Code, as the eca guard's mode says (ecaguardstart.selfless). Not
        eca-llm: None."""
        if ecalib.split_llm(run or []) is None:
            return None
        if compact:
            return ('its llm is eca-llm and the call would go without AOS_AGENT_SELF (the extension llm-self is not '
                    'carried), so the CLI would not have the history to summarize; X agent ext add llm-self, then '
                    'compact again')
        import ecaguardstart as G
        return G.selfless(self.proc, run, env)

    def a2a_on(self):
        """eca-a2a is an extension of the eca level: carried only by a declared eca that lists it."""
        with self.cv:
            return self.ext_here('eca') and 'eca-a2a' in self.extl.get('eca', ())

    def ext_a2a(self, opts):
        """eca-llm's own options as the screen sees them (agenteca): eca-a2a off when it is not carried."""
        if opts and opts.get('a2a') and not self.a2a_on():
            opts = dict(opts, a2a=False, off=ecalib.UNLISTED_WHY)
        return opts
