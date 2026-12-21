# agentcalls.py: the calls a running agent answers on PROC/.sock and PROC/agent/.sock, dispatched to its parts; a mixin of agent.Agent.
# The proc's own calls (ctl stop, state, src, log, cwd), the kernel domain handed to kernlib, "ext", "eca", "wca",
# "attention", "llm" (the llm part, agentextllm) and "agent ..." to the parts.
import os

import aoslib as L
import aoslater
import userstate
from agentbase import ASK_TIMEOUT, from_check, not_absolute, read_file, read_text, reply


class CallsMixin:
    """the calls (aos-spec/proc and its log; "agent ..." and "agent history ..."): a mixin of agent.Agent."""

    # ----- the calls -----
    def handle(self, argv, stdin, out):
        """PROC/.sock: the proc's own (ctl stop|pause|resume, state, status, src, log, cwd), the kernel domain (aos-spec/proc/kernel/as-kernel:
        it is a kernel for its subagents) and the agent domain. Whatever changed is saved (kept across a restart). "llm ..."
        (as-llm in aos-spec/llm/kernel) goes to the llm part at once: no lock of the agent's, nothing to save, so it is
        answered while a round runs, a call from that round too."""
        if argv[:1] == ['llm']:
            return self.h_llm(argv[1:], stdin, out)
        try:
            return self.handle1(argv, stdin, out)
        finally:
            self.save()

    def handle1(self, argv, stdin, out):
        usage = ('usage: ctl stop | status | src | log | cwd [set <abs>] | ext ls|add ... | kernel ... | agent ... | eca ... (an eca) | '
                 'wca ... (a wca) | llm ... (carries llm) | help')
        if not argv:
            raise L.UsageError(usage)
        rc = self.help_check(argv, out, lambda a: self.handle1(a, stdin, out))      # "help" in aos-spec/base/call
        if rc is not None:
            return rc
        head, rest = argv[0], argv[1:]
        if head == 'ctl':     # "ctl stop" in aos-spec/proc
            u = ('usage: ctl stop   (the proc\'s ctl; pause, resume, cancel, retry are "agent ctl ...")')
            if rest == ['stop']:
                self.stop()
                return 0
            if rest[:1] in (['pause'], ['resume']):     # "X ctl pause is not agent ctl pause" in aos-spec/agent: this agent does not do the proc's pause / resume
                return reply(out, 2, f'ctl {rest[0]} is not supported by this agent; "agent ctl {rest[0]}" is a different '
                                     'thing')
            raise L.UsageError(u)
        if head == 'cwd':     # "cwd and cwd set" in aos-spec/proc/cwd (optional): cwd, cwd set <abs>
            if not rest:
                out.write((self.cwd or os.getcwd()) + '\n')
                return 0
            if rest[0] == 'set' and len(rest) == 2:
                bad = L.path_check('cwd set', rest[1], 'a cwd is a unix folder (give an absolute path)')
                if bad:
                    return reply(out, *bad)
                c = os.path.normpath(rest[1])
                if not os.path.isdir(c):
                    return reply(out, 1, f'cwd set: {c} is not a folder')
                with self.cv:
                    self.cwd = self.cwd_set = c
                if self.timer is not None:      # "Due" in aos-spec/agent/timer: a target it runs itself runs in the agent's cwd now
                    self.timer.set_cwd(c)
                return 0
            raise L.UsageError('usage: cwd | cwd set <absolute folder>')
        if head == 'ext':        # X ext: the domains on X ("Each level manages its own" in aos-spec/base/ext; extdom.py, agentext.ext_plug)
            return self.ext_call('X', rest, out)
        if rest[:1] == ['ext'] and self.ext_here(head):     # X <subdomain> ext (registered in agentext.DOMS)
            return self.ext_call(head, rest[1:], out)
        if head == 'kernel':     # X ext has kernel: X kernel exec ... (three cuts); else no kernel here ("How to carry it" in aos-spec/proc/kernel/as-kernel)
            if self.kernel is None:
                raise L.UsageError(self.ext_missing('kernel'))
            return self.kernel.cmd(rest, stdin, out)
        if head in ('state', 'status'):    # the proc's state (= the file PROC/state); the agent's is "agent status"
            out.write(read_file(os.path.join(self.proc, 'state')) if self.proc else 'running\n')
            return 0
        if head == 'src':      # `src`, `src diff`, `src merge` (agentfollow; "Following the source" in aos-spec/agent)
            return self.h_src(rest, out)
        if head == 'log' and not rest:     # "How to read it" in aos-spec/proc/log: the last 20 lines (at most 1 KB, from a whole line)
            b = L.log_tail(L.find_log(self.proc)) if self.proc else None     # "Finding the file" in aos-spec/proc/log: X/log, then X/log.*
            if b is None:
                return reply(out, 1, f'{self.root()} keeps no log (no {self.root()}/log nor {self.root()}/log.*: started '
                                     'without --log, or with a name X log does not find)')
            out.write(b)
            return 0
        if head == 'agent':
            return self.h_agent(rest, stdin, out)
        if head == 'eca' and rest[:1] == ['claude'] and self.ext_here('eca'):      # X eca claude ext (aos-spec/agent/eca/claude)
            import ecaclaude, ecalib      # help first; not carried (claude_on): its own "does not carry claude", 2
            on, ext = self.claude_on(), rest[1:2] == ['ext']
            if ext or not on:
                why = ecaclaude.compact_why(*(ecalib.split_llm(self.llm_seen()) or (None, []))) if on else ''
                return ecaclaude.ext_call(self.proc, self.src, rest[2:] if ext else [], out, on, why)
        if head == 'eca':          # the screen, for an agent that declared eca (agenteca.py; non-zero when it did not)
            return self.h_eca(rest, stdin, out)
        if head == 'wca': return self.h_wca(rest, stdin, out)      # "wca session", "wca new" in aos-spec/agent/wca (agentwca.py)
        if head == 'attention': return self.h_attention(rest, stdin, out)      # aos-spec/agent/attention (attention_plug.py)
        if head == 'llm': return self.h_llm(rest, stdin, out)      # "help llm" comes here (as-llm in aos-spec/llm/kernel; agentextllm.py)
        raise L.UsageError(f'unknown call "{" ".join(argv)}" (nothing done); {usage}')     # "Unknown calls" in aos-spec/proc

    def h_agent(self, argv, stdin, out):
        if not argv:
            raise L.UsageError('usage: agent say|ask|listen|chat|ctl|status|history|clear|system|llm|tools|hook|emit|goal|tokens|'
                               'compact|timer|mail|ext ...')
        sub, rest = argv[0], argv[1:]
        if sub in ('say', 'ask'):
            p = L.AP(f'agent {sub}')
            p.add_argument('--queue', action='store_true')
            p.add_argument('--from', dest='frm')     # "--from" in aos-spec/agent/from: who said it (an absolute root; not checked)
            p.add_argument('--image', action='append', default=[])     # "Attaching images" in aos-spec/agent/image: a picture, an absolute path; can be given again
            if sub == 'ask':
                p.add_argument('-t', '--timeout', type=float, default=ASK_TIMEOUT)
                p.add_argument('-k', '--keep-waiting', action='store_true')    # "ask on a failed llm call" in aos-spec/agent: do not end when the round stops
            # "say" in aos-spec/agent (its details): the words may be several; a word starting with "-" is
            # read as a flag wherever it is (before, after or among the words: "hi -t 5 there" = the words "hi there",
            # 5 s); after "--" all is words; one quoted argument ("fix the -t bug") is one word; an unknown -x is a usage
            # error ("say" in aos-spec/agent).
            p.add_argument('text', nargs='*')
            a = L.parse_words(p, rest)
            if sub == "ask" and a.timeout <= 0:
                raise L.UsageError('agent ask: -t must be more than 0 seconds')
            if a.frm is not None and from_check(a.frm):
                return reply(out, *from_check(a.frm))
            frm = os.path.normpath(a.frm) if a.frm else None
            text = read_text(a.text, stdin)
            if not text.strip() and not a.image:      # "Attaching images" in aos-spec/agent/image: with a picture the words can be none
                raise L.UsageError(f'agent {sub}: empty message (give it in argv or on stdin)')
            media = []
            if a.image:      # taken in before the message is: one that is not right = the message is not taken (exit 2)
                rc, media = self.media_take(a.image)
                if rc:
                    return reply(out, rc, media)
            if sub == 'ask':
                rc, ans = self.ask(text, a.queue, a.timeout, a.keep_waiting, frm, media)
                return reply(out, rc, ans)
            return reply(out, *self.say(text, a.queue, frm=frm, media=media))
        if sub == 'listen':
            if not rest:
                return reply(out, *self.listen_next())
            if len(rest) > 1:
                raise L.UsageError('usage: agent listen [<id>]')
            return reply(out, *self.listen(rest[0]))
        if sub == 'chat':
            p = L.AP('agent chat')
            p.add_argument('-k', '--keep-waiting', action='store_true')    # "chat on a failed llm call" in aos-spec/agent: as ask -k
            p.add_argument('--from', dest='frm')       # "--from" in aos-spec/agent/from: for every line it reads
            a = p.parse_args(rest)
            if a.frm is not None and from_check(a.frm):
                return reply(out, *from_check(a.frm))
            return self.chat(stdin, out, a.keep_waiting, os.path.normpath(a.frm) if a.frm else None)
        if sub == 'ctl':
            usage = ('usage: agent ctl pause [-t S] | resume | cancel [<id>] | retry [<id>]   (no stop here: the proc\'s '
                     '"ctl stop" does that)')
            if not rest or rest[0] not in ('pause', 'resume', 'cancel', 'retry'):
                raise L.UsageError(usage)
            if rest[0] in ('cancel', 'retry') and len(rest) == 2 and not rest[1].startswith('-'):
                return reply(out, *self.ctl(rest[0], mid=rest[1]))
            if rest[0] != 'pause':
                if len(rest) != 1:
                    raise L.UsageError(usage)
                return reply(out, *self.ctl(rest[0]))
            p = L.AP('agent ctl pause')
            p.add_argument('-t', '--timeout', type=float)       # "ctl pause" in aos-spec/agent: none = no limit
            a = p.parse_args(rest[1:])
            if a.timeout is not None and a.timeout <= 0:
                raise L.UsageError('agent ctl pause: -t must be more than 0 seconds')
            return reply(out, *self.ctl('pause', a.timeout))
        if sub in ('status', 'state'):
            with self.cv:
                out.write(self.state_text + userstate.status_line(self.proc))     # "user-state" in aos-spec/agent/attention
            return 0
        if sub == 'history':
            return self.h_history(rest, stdin, out)
        if sub == 'clear':      # "clear" in aos-spec/agent: a new conversation (agenthist.py); not an extension
            return self.h_clear(rest, out)
        if sub == 'system':
            if not rest:
                with self.cv:
                    s = self.system
                out.write(s if not s or s.endswith('\n') else s + '\n')
                return 0
            if rest == ['set']:
                text = stdin.read().decode('utf-8', 'replace')
                with self.cv:
                    self.system = text
                return 0
            raise L.UsageError('usage: agent system [set]')
        if sub == 'llm':
            if not rest:
                with self.cv:
                    out.write(aoslater.text(self.llm) + '\n' if self.llm else '\n')     # unreplaced ("Words with $")
                return 0
            if rest[0] == 'timeout':        # "llm timeout" in aos-spec/agent/timeout: how long one llm call may take
                return self.h_llm_timeout(rest[1:], out)
            if rest[:2] == ['set', '--']:    # "--" before the path is taken and dropped (argparse habit)
                rest = ['set'] + rest[2:]
            if rest[0] == 'set' and len(rest) >= 2:   # everything after the path is kept as the llm's own argv (not parsed here)
                # "Registered by a request" in aos-spec/base/req: an absolute path or a replaced word ($AOS_...), kept as
                # written; target checked with it replaced now (later-detail.md), all replaced again at each call
                why = aoslater.refused(rest[1:])
                if why:
                    return reply(out, 2, f'agent llm set: {why}; nothing set')
                bad = None if aoslater.is_replaced(rest[1]) else not_absolute('agent llm set', rest[1])
                if bad:
                    return reply(out, *bad)
                words = [rest[1] if aoslater.is_replaced(rest[1]) else os.path.normpath(rest[1])] + rest[2:]
                try:
                    path = aoslater.replace(words[:1])[0]       # only target is checked now ("Registered by a request")
                except aoslater.CannotCall as e:
                    return reply(out, 1, f'cannot call {words[0]}: {e}')
                if not L.runnable(path):
                    return reply(out, 1, f'cannot call {path}')
                with self.cv:
                    self.llm = words
                self.llm_unwarn()       # agent/source.md: fixed with llm set, the start's warning goes
                return 0
            raise L.UsageError('usage: agent llm [set <path> [args...] | timeout [<seconds> | default]]')
        if sub == 'tools':
            return self.h_tools(rest, stdin, out, getattr(out, 'c', None))
        if sub == 'hook':
            return self.h_hook(rest, out)
        if sub in ('goal', 'compact') and not self.has_ext(sub):     # not in the ext list ("Extensions at the agent level" in aos-spec/agent/ext)
            raise L.UsageError(self.ext_missing(sub))
        if sub == 'goal':
            return self.h_goal(rest, stdin, out)
        if sub == 'tokens':      # "tokens" in aos-spec/agent/tokens
            p = L.AP('agent tokens')
            p.add_argument('-j', '--json', action='store_true')
            a = p.parse_args(rest)
            out.write(self.tokens(a.json))
            return 0
        if sub == 'compact':     # extension compact
            if rest == ['--who']:      # compact_auto's question, not in help: only as the one word (never a flag, nor a note)
                return reply(out, *self.compact(None, '', True))
            p = L.AP('agent compact')
            p.add_argument('-k', '--keep', type=int)      # none: COMPACT_KEEP (agentcompact; claude's compact item takes no -k)
            p.add_argument('note', nargs='*')
            a = L.parse_words(p, rest, 'note')     # "say" in aos-spec/agent: flags among or after the words too, -- as say/ask
            if a.keep is not None and a.keep < 0:
                raise L.UsageError('agent compact: -k must be 0 or more')
            return reply(out, *self.compact(a.keep, read_text(a.note, stdin), caller=L.peer_pid()))      # the caller's pid: a request from inside the round is refused
        if sub == 'timer':       # "Where timer accepts requests" in aos-spec/agent/timer: handed to the timer proc, its trailer is ours
            if self.timer is None:
                return reply(out, 1, 'agent timer: this agent has no timer proc (a one-shot agent has none)')
            data = stdin.read() if stdin is not None and rest[:1] == ['add'] else b''     # only add keeps a stdin ("timer add" in aos-spec/agent/timer)
            rc, text = self.timer.call(rest, data)
            out.write(text)
            return rc
        if sub == 'ext':         # X agent ext: goal, compact, tools-call, llm-self, aos-mcp
            return self.ext_call('agent', rest, out)
        if sub == 'mail':        # "Requests of the mailbox owner" in aos-spec/agent/mail
            return self.h_mail(rest, stdin, out)
        if sub == 'emit':
            if len(rest) != 1:
                raise L.UsageError('usage: agent emit <event>   (the content on stdin)')
            return reply(out, *self.emit(rest[0], stdin.read()))
        raise L.UsageError(f'agent: unknown command "{sub}"')
