# llmkhost.py: what the llm part (llmkpart.LLMPart) needs of whoever carries it -- X's root, whether X is stopping, the log, and two ways to reach people.
# "as-llm" in aos-spec/llm/kernel: the llm part is a domain at X's level; X is a stand-alone llm kernel (llm-kernel, a
# proc and nothing else) or an agent that carries llm (agentextllm). Host is the stand-alone's; a carrier makes a
# subclass. The part touches nothing of its carrier except through this object.
import os

import aoslib as L


class Host:
    """What the llm part needs of X. root: X's root (absolute). The part asks stopping() on every turn of its queue and on
    its tick; it writes its log lines with log(); say() and mail() are how it tells somebody when the line goes bad."""
    has_agent = False      # X also has the agent domain: say() reaches X's own agent ("as-llm" in aos-spec/llm/kernel)

    def __init__(self, root, stopping=None):
        self.root = os.path.abspath(root)
        self._stopping = stopping or (lambda: False)

    def stopping(self):
        """X (the object) is stopping: the part stops too ("When the llm kernel stops" in aos-spec/llm/kernel)."""
        return bool(self._stopping())

    def log(self, msg):
        """One line in X's one log: "<time> llm: <msg>" ("The llm kernel's log" in aos-spec/llm/kernel; the same line when
        an agent carries it, as a carried kernel's "kernel:" lines in aos-spec/proc/kernel/log)."""
        L.logline('llm', msg)

    def say(self, text):
        """Tell X's own agent one line in X's own name (the notices, llmknote; only when has_agent). -> True when its agent
        took it, False when not now (tried again). A stand-alone L has nobody to tell: its log only."""
        return False

    def mail(self, to, status, title, text):
        """Send one letter as X, from X's mailbox (only when has_agent). -> True sent, False not now (kept, tried again),
        None refused for good (dropped). A stand-alone L has no mailbox: its log only."""
        return False

    def busy(self):
        """X's agent is not free to be told now (a round runs, or a turn in its screen): the notices wait."""
        return False
