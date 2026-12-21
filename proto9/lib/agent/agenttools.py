# agenttools.py: the tools of a running agent and the extension tools-call; a mixin of agent.Agent.
# The tooldefs sent to the model, running a tool call, "agent tools call" from outside, the "agent tools" calls, and
# the env of an llm call (llm_env; refused when eca-llm would go without AOS_AGENT_SELF, llm_selfless).
import json, os, tempfile, threading, time

import aoslib as L
import aoslater
from agentbase import SELF_ENV, TOOL_FAILED, TOOL_TIMEOUT, log, reply
from agent_state import RoundProcs
from agentsrc import tool_def, tool_get, tool_jsons, tool_lines, tool_run_words, tool_value


def stderr_away(name, fh):
    """A tool's stderr is not given to the model ("Only stdout is the result" in aos-spec/llm/tooldef: stdout is
    the result; a tool that wants the model to see an error prints it on stdout). Ours: it is dropped; the process log gets
    one line with how many bytes, not what they say ("What stays out of the log" in aos-spec/proc/log)."""
    try:
        n = fh.seek(0, os.SEEK_END)
        fh.close()
    except (OSError, ValueError):
        return
    if n:
        log(f'tool {name}: {n} bytes on stderr, not given to the model ("Only stdout is the result" in aos-spec/llm/tooldef)')


def watch_hangup(conn, ev, why):
    """The caller closed the whole connection (not just its writing half, which is how stdin ends) before the reply was
    read ("Cancelling tools call" in aos-spec/agent/tools-call) -> set ev (the tool is stopped). Ends when ev is set.
    A unix socket shows POLLHUP only when both halves are shut."""
    import select
    try:
        po = select.poll()
        po.register(conn.fileno(), select.POLLHUP | select.POLLERR)
    except (OSError, ValueError):
        return
    while not ev.is_set():
        try:
            r = po.poll(100)
        except OSError:
            return
        if any(m & (select.POLLHUP | select.POLLERR) for _, m in r):
            why['hup'] = True
            ev.set()
            return


class ToolsMixin:
    """tools, the extension tools-call and "agent tools ...": a mixin of agent.Agent."""

    def tooldefs(self):
        with self.cv:
            items = list(self.tools.items())
            descs = dict(self.descs)
        out = []
        for name, path in items:
            try:
                td = tool_def(path)
            except ValueError as e:
                self.warn(f'tool "{name}" left out of the model call: {e}')
                continue
            td['name'] = name
            if name in descs:
                td['description'] = descs[name]
            out.append(td)
        return out

    def tool_env(self):
        env = dict(os.environ)
        if self.proc:
            env[SELF_ENV] = self.proc
            env.update(self.kernel_env())     # as-kernel: ours (a subagent hangs under it); else the kernel over it
        return env

    def llm_env(self):
        """The llm gets AOS_AGENT_SELF and AOS_KERNEL too ("env when calling the llm" in aos-spec/agent/llm-self; the same
        as the tools, "Calling a tool" in aos-spec/agent; AOS_KERNEL: kernel_env, none when no kernel manages it). Only when the llm is run
        (exec): over .sock or .in/.out env does not cross ("Only argv and stdin go with a request" in aos-spec/base/req)."""
        env = dict(os.environ)
        if self.proc and self.has_ext('llm-self'):     # only with the extension
            env[SELF_ENV] = self.proc
            env.update(self.kernel_env())
        return env

    def llm_selfless(self, run, env, compact=False):
        """The llm call about to go out with env (llm_env, built for this call: a hook may have taken llm-self off since
        the line was read) when its llm is eca-llm and env does not name this agent -> why it is refused, or None.
        eca-llm then has no root: compact's call is refused (the CLI would write the summary without the entries it
        replaces: "No compacting without AOS_AGENT_SELF" in aos-spec/agent/eca/restart); a round on Claude Code, as
        the eca guard's mode says (ecaguardstart.selfless)."""
        import ecalib as E
        if not self.proc or env.get(SELF_ENV) == self.proc or E.split_llm(run or []) is None:
            return None
        if compact:
            return ('its llm is eca-llm and the call would go without AOS_AGENT_SELF (the extension llm-self is not '
                    'carried), so the CLI would not have the history to summarize; X agent ext add llm-self, then '
                    'compact again')
        import ecaguardstart as G
        return G.selfless(self.proc, run, env)

    def run_tool(self, r, c):
        """A tool call of the model: find, check the inputSchema ("Calling a tool" in aos-spec/agent), before_tool (-b may block or
        change the args), run, the event tool ("Event JSON of before_tool and tool" in aos-spec/agent/hook-tool). The history keeps the model's own args.
        Only the round thread calls it: the tool's process (and its blocking hooks) are the round's own children (RoundProcs)."""
        name, args, cid = c.get('name'), c.get('args', {}), c.get('id', '')
        with self.cv:
            path = self.tools.get(name)
        if not path:
            return f'error: no tool named "{name}"', False
        try:
            td = tool_def(path)
        except ValueError as e:
            return f'error: {e}', False
        errs = L.validate(args, td.get('inputSchema'))
        if errs:   # "Calling a tool" in aos-spec/agent: not run; the error goes back to the model as the result
            return 'invalid arguments: ' + '; '.join(errs), False
        blocked, args2, orig = self.gate_tool(name, cid, args, True)
        if blocked is not None:
            return f'blocked: {blocked[1]}', False
        t0 = time.time()
        ns = {}
        try:      # "Words with $" in aos-spec/base/req: replaced now, from our own env (not the tool's extra variables)
            words = tool_run_words(path)
        except aoslater.CannotCall as e:
            ns['why'] = str(e)
        if 'why' not in ns:
            err = tempfile.TemporaryFile()
            rc, out = L.run_capture(words[0], words[1:], json.dumps(args2, ensure_ascii=False).encode(), timeout=TOOL_TIMEOUT,
                                     cancel=r['cancel'], env=self.tool_env(), procs=RoundProcs(self, 'tool ' + str(name)), cwd=self.cwd, stderr=err,
                                     nostart=ns)
            stderr_away(name, err)
        sec = round(time.time() - t0, 3)
        r['tools_used'] += 1
        if 'why' in ns:      # "Cannot be called, and ran and failed" in aos-spec/base/req: its own layer, not an exit code
            rc, ok = None, False
            text = f'error: the tool could not be called ({ns["why"]}); it did not run'
        else:
            ok = rc == 0
            text = out.rstrip('\n') if ok else f'error (exit {rc}): {out.rstrip()}'
        self.fire('tool', {'name': name, 'args': args2, **({'orig_args': orig} if orig is not None else {}), 'id': cid,
                           'ok': ok, 'exit': rc, 'result': text, 'sec': sec})     # "sec": as in "The llm event" in aos-spec/agent/tokens
        return text, ok

    def tools_call(self, name, data, conn=None):
        """aos-spec/agent/tools-call: a tool called from outside (X agent tools call <name>, the args JSON on stdin): the same
        way as the model's (find, inputSchema, before_tool, run, the event tool) but apart from the rounds: not in the
        history, not counted in done's "tools", any number at once, busy or paused. -> (exit code, stdout, raw):
        0 = it ran and exited 0 (stdout = its stdout as it is); 4 = it ran and failed; other = it did not run."""
        with self.cv:
            if self.stopping:
                return 1, 'tools call: the agent is stopping, so it takes no new calls (the tool did not run)', False
            path = self.tools.get(name)
        if not path:
            return 1, f'tools call: no tool named "{name}" (agent tools ls lists them); the tool did not run', False
        try:
            args = json.loads(data) if data.strip() else {}
        except ValueError as e:
            return 1, f'tools call: the arguments on stdin are not JSON ({e}); the tool did not run', False
        if not isinstance(args, dict):
            return 1, 'tools call: the arguments on stdin are not a JSON object; the tool did not run', False
        try:
            td = tool_def(path)
        except ValueError as e:
            return 1, f'tools call: {e}; the tool did not run', False
        errs = L.validate(args, td.get('inputSchema'))
        if errs:
            return 1, 'tools call: invalid arguments: ' + '; '.join(errs) + '; the tool did not run', False
        with self.cv:
            self.ext_n += 1
            cid = f'ext-{self.ext_n}'      # "Events and ids of outside calls" in aos-spec/agent/tools-call: ours, apart from the model's ids (c<N>-<K>)
            ev = threading.Event()
            self.ext[cid] = ev
        try:
            blocked, args2, orig = self.gate_tool(name, cid, args)
            if blocked is not None:
                return 1, f'tools call: the before_tool hook "{blocked[0]}" blocked it: {blocked[1]}', False
            why = {}
            if conn is not None:      # "Cancelling tools call" in aos-spec/agent/tools-call: the caller closed the whole connection -> stop the tool
                threading.Thread(target=watch_hangup, args=(conn, ev, why), daemon=True).start()
            ns = {}
            t0 = time.time()
            try:      # "Words with $" in aos-spec/base/req
                words = tool_run_words(path)
            except aoslater.CannotCall as e:
                ns['why'] = str(e)
            if 'why' not in ns:
                err = tempfile.TemporaryFile()
                rc, out = L.run_capture(words[0], words[1:], json.dumps(args2, ensure_ascii=False).encode(),
                                         timeout=TOOL_TIMEOUT, cancel=ev, env=self.tool_env(), procs=self.children,
                                         cwd=self.cwd, nostart=ns, partial=True, stderr=err)
                stderr_away(name, err)
            sec = round(time.time() - t0, 3)
        finally:
            with self.cv:
                self.ext.pop(cid, None)
            ev.set()       # ends the hang-up watcher
        if 'why' in ns:      # "Cannot be called, and ran and failed" in aos-spec/base/req
            return 1, f'tools call: the tool could not be called ({ns["why"]}); it did not run', False
        ok = rc == 0
        text = out.rstrip('\n') if ok else f'error (exit {rc}): {out.rstrip()}'
        self.fire('tool', {'name': name, 'args': args2, **({'orig_args': orig} if orig is not None else {}), 'id': cid,
                           'ok': ok, 'exit': rc, 'result': text, 'sec': sec})
        if ok:
            return 0, out, True
        if rc in (124, 130):      # the agent ended it: what it printed, then a line saying so
            body = out
            why_ = ('it ran out of its time (%d s)' % TOOL_TIMEOUT if rc == 124 else
                    'the caller closed the connection' if why.get('hup') else 'the agent is stopping')
            body = body + ('' if not body or body.endswith('\n') else '\n')
            return TOOL_FAILED, body + f'tools call: the agent stopped the tool ({why_}); it may have done part of it.\n', True
        return TOOL_FAILED, out, True

    def h_tools(self, argv, stdin, out, conn=None):
        if not argv:
            raise L.UsageError('usage: agent tools add|rm|ls [-j]|get|call ...')
        sub, rest = argv[0], argv[1:]
        if sub == 'ls':
            p = L.AP('agent tools ls')
            p.add_argument('-j', '--json', action='store_true')     # "tools ls -j" in aos-spec/agent
            a = p.parse_args(rest)
            with self.cv:
                tools, descs = dict(self.tools), dict(self.descs)
            out.write(tool_jsons(tools, descs, self.warn) if a.json else tool_lines(tools, descs))
            return 0
        if sub in ('call', 'get', 'rm') and rest[:1] == ['--']:      # "To pass help as an argument instead, put it on stdin or after --" in aos-spec/base/call-help
            rest = rest[1:]
        if sub == 'call':     # the extension tools-call (only when the source lists it)
            if not self.has_ext('tools-call'):
                raise L.UsageError(self.ext_missing('tools call'))
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools call <name>   (the args JSON on stdin; none = {})')
            rc, text, raw = self.tools_call(rest[0], stdin.read().decode('utf-8', 'replace'), conn)
            if raw:            # "Exit codes of tools call" in aos-spec/agent/tools-call: 0 and 4 print what the tool printed, as it is
                out.write(text)
                return rc
            return reply(out, rc, text)
        if sub == 'get':
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools get <name>')
            with self.cv:
                tools, descs = dict(self.tools), dict(self.descs)
            rc, text = tool_get(tools, rest[0], descs)
            out.write(text)     # a failure is already "error: ..."
            return rc
        if sub == 'add':      # add [--name N] [--desc T] [--] <target> [argv...] ("Registered by a request" in aos-spec/base/req)
            p = L.AP('agent tools add', usage='agent tools add [--name N] [--desc D] [--] <target> [argv...]')
            p.add_argument('--name')
            p.add_argument('--desc', help='the description sent to the model instead of the tooldef\'s; "-" = read it from stdin')
            a, words = L.parse_later(p, rest)
            words, bad = L.later_words('agent tools add', words,
                                       'the agent calls roots, which are unix paths (give an absolute one)')
            if bad:
                return reply(out, *bad)
            if a.desc == '-':      # our own (from when blanks could not ride over .sock; now they can, "The first line" in aos-spec/base/req)
                a.desc = stdin.read().decode('utf-8', 'replace').strip()
            path = tool_value(words)      # kept unreplaced; read now with our env (later-detail.md)
            try:
                td = tool_def(path)
            except ValueError as e:
                return reply(out, 1, f'not a tool (tooldef v0.1.0): {e}')
            name = a.name or td['name']
            if not L.TOOL_NAME.fullmatch(name):     # the name sent to the model (tools ls -j), so "What the description holds" in aos-spec/llm/tooldef too
                return reply(out, 2, f'--name is 1-64 of A-Z a-z 0-9 _ - ("What the description holds" in aos-spec/llm/tooldef), '
                                     f'not {json.dumps(name)[:80]}')
            with self.cv:
                if name in self.tools:
                    return reply(out, 1, f'name "{name}" is taken (use --name)')
                self.tools[name] = path
                if a.desc is not None:
                    self.descs[name] = a.desc
            out.write(name + '\n')
            return 0
        if sub == 'rm':
            if len(rest) != 1:
                raise L.UsageError('usage: agent tools rm <name>')
            with self.cv:
                if rest[0] not in self.tools:
                    return reply(out, 1, f'no tool named "{rest[0]}"')
                del self.tools[rest[0]]
                self.descs.pop(rest[0], None)
            return 0
        raise L.UsageError(f'agent tools: unknown command "{sub}"')
