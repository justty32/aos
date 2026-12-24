# eca_claude_compact.py: an eca on Claude Code compacting through the CLI's own /compact; a mixin of agent.Agent.
# compact (agentcompact) asks at its points (eca's PLUG 'at'): compact_by_cli at the call's entry (eca-llm --fresh: nothing to compact;
# else whether the CLI compacts), compact_cli_start once it holds the agent (the checks of aos-spec/agent/eca/claude/compact, then
# --cli-compact into the line), compact_cli_end after the model call however it ended.
from agentclaude import CLI_COMPACT


class ClaudeCompactMixin:
    """compact through Claude Code's own /compact (eca's plug): a mixin of agent.Agent."""

    def cli_compact_way(self, run):
        """(PLUG 'at' compact_by_cli) run: the line as called now (llm_run_argv) -> (why, cli): why "nothing to compact: ..." when it is
        eca-llm --fresh (cli False), else ''; cli: the CLI compacts (cli_compacts)."""
        import ecalib as E
        o = E.a2a_of(run or [])
        if o and o.get('fresh'):     # eca-llm --fresh: every round is a new conversation, there is none to shorten
            return ('nothing to compact: its llm is eca-llm --fresh (a new conversation every round; notes.md is its '
                    'memory), so the history is left as it is'), False
        return '', self.cli_compacts(run)

    def cli_compacts(self, run):
        """run (llm_run_argv) is eca-llm claude told --claude-carried, the compact item is on (by default: "compact is on
        by default" in aos-spec/agent/eca/claude/compact) and nothing keeps it from working (ecaclaude.compact_why)."""
        import ecaclaude as C
        import ecalib as E
        e, o = E.split_llm(run or []), E.a2a_of(run or [])
        return bool(self.proc and e and o and o['claude']) and not C.compact_why(*e) and C.compact_on(self.proc)

    def cli_compact_start(self, run):
        """(PLUG 'at' compact_cli_start) compact holds the agent and the CLI compacts -> (exit code, why) of cli_compact_check; when
        nothing stops it, --cli-compact goes into run first (eca-llm runs /compact: decided here, not again on its side)."""
        import ecalib as E
        rc, why = self.cli_compact_check((E.a2a_of(run or []) or {}).get('env'))
        if not why:
            run.insert(2, CLI_COMPACT)
        return rc, why

    def cli_compact_check(self, env=None):
        """aos-spec/agent/eca/claude/compact, before anything is done (-k was refused already) -> (exit code, why) or (0, ''): the screen open (1);
        no conversation yet (0, "nothing to compact", no event). env: the llm line's --env."""
        import ecalib as E
        from ecaclaudellm import SCREEN_COMPACT
        if self.screen_up():
            return 1, SCREEN_COMPACT
        sid = E.read_session(self.proc, 'claude')
        if not sid or not E.claude_saved(sid, env):
            return 0, 'nothing to compact: Claude Code has no conversation for this agent yet'
        return 0, ''

    def cli_compact_end(self):
        """(PLUG 'at' compact_cli_end) the call that ran /compact is over, however it ended (killed by the time limit or a stop,
        failed): eca-llm may not have cleared its marks."""
        import ecaclaudellm
        ecaclaudellm.compact_clear(self.proc)
