# agentclaude.py: which llm an agent runs now, whether its eca carries claude (claude_on, the one test) and the llm argv with the agent's own eca-llm flags; a mixin of agent.Agent (eca's PLUG).
# "Claude Code ecas carry claude by default" in aos-spec/agent/eca/claude/main: a declared eca whose llm, as run now (its
# $AOS_... words replaced; as set when they cannot be now), is eca-llm claude carries claude unless its eca level has
# it in "ext-deleted"; listed, it is carried whatever the llm. eca-llm is told what the agent decided by flags of its
# own that only the agent puts in (ecalib.AGENT_FLAGS, --a2a-unlisted): ones written into the line by hand are dropped
# (ecalib.agent_free). Every test reads the line under the agent's lock (an RLock; agent llm set takes it too), so one
# call decides everything from one line.
import ecalib

UNLISTED = '--a2a-unlisted'      # eca-a2a is not carried at the eca level
CARRIED, CLI_COMPACT = '--claude-carried', '--cli-compact'      # it carries claude; this call runs /compact


class ClaudeLineMixin:
    """The llm line as the agent looks at it, and claude's default: a mixin of agent.Agent (eca's PLUG)."""

    def llm_seen(self):
        """The llm line as run now (llm_run: $AOS_... words replaced), or as set when it cannot be replaced now; [] when
        none. What every "is it eca-llm, which CLI" looks at: eca_cli, eca_a2a, claude's default, compact."""
        with self.cv:
            llm = list(self.llm)
            run = self.llm_run(llm)[0] if llm else None
        return run if run is not None else llm

    def claude_default(self):
        """The eca level's default (ExtList defaults): claude while the llm is eca-llm claude."""
        e = ecalib.split_llm(self.llm_seen())
        return ['claude'] if e and e[0] == 'claude' else []

    def claude_on(self):
        """Does it carry claude: the one test, everywhere (help, the screen, compact, what eca-llm is told). A
        declared eca whose eca level lists claude, or carries it by default and has not taken it off ("X eca ext ls")."""
        with self.cv:
            d = getattr(self, 'extd', None) or self.ext_plug()
            return self.ext_here('eca') and 'claude' in d['eca'].names()

    def eca_shown(self, llm):
        """(PLUG 'at' llm_shown) llm, the line as set -> the words "agent llm" prints: the values of eca-llm's --env hidden."""
        return ecalib.shown(llm)

    def eca_flags(self, run):
        """(PLUG 'at' llm_argv) run: the llm argv as called now (agentext.llm_run_argv, under the agent's lock) -> run with
        eca-llm's own flags after the CLI's name, the agent's alone (any in the line are dropped): --a2a-unlisted when
        eca-a2a is not carried, --claude-carried when claude_on (an agent with a root); compact's call adds --cli-compact
        itself. Not eca-llm: run as it is."""
        if ecalib.split_llm(run) is None:
            return run
        run = ecalib.agent_free(run)
        run[2:2] = ([UNLISTED] if not self.a2a_on() else []) + ([CARRIED] if self.proc and self.claude_on() else [])
        return run
