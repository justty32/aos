# quad_lib: the parts of quad-agent kept apart -- the entry's three ways of being called (resident, --once, as a tool) with depth, deadline and call chain, its kernel side, own tools/ folder (and the pruning of broken mounts), funcs/, and the environment kept for what it starts; split out to keep quad-agent under 300 lines.
"""Imported by quad-agent (same folder). Not a program.
How quad-agent was called, told by "am I in my own cell" (AOS_NAME_PID is my PID), never by guessing the arguments:
  in my cell, no arguments                               resident (K/exec S)
  in my cell, --once --depth=N --deadline=T [--chain=C] JSON   short-lived: answer JSON's "text" once, print it, end
  not in my cell, one argument JSON                       called as a tool (aos-call S JSON, through tool-call):
        hand it to the caller's kernel side: exec $AOS_SELF/exec S --once --depth=N+1 --deadline=T --chain=C JSON
JSON is one object with "text" (a non-empty string), else exit 2. Depth: N = $QUAD_DEPTH of the calling agent (0 if
unset), at most MAX_DEPTH, else 125. Deadline T (seconds since the epoch): $QUAD_DEADLINE of the calling agent minus
HOP (each hop down ends a little earlier, so its answer, even an error, is back in time), else now + the tool timeout
- 1 - HOP (killing the tool would not reach the helper, which runs in the caller's kernel).
Chain C (cut 5): $QUAD_CHAIN of the calling agent, a JSON list of the running folders waiting on this call (the caller
first); a quad agent passes it on to its tools, and func-client refuses an ask to one already on it (a cycle)."""
import json, os, shlex, socket, subprocess, sys, time

MAX_DEPTH = 3                                  # proposed 12-06
KERNEL_WAIT = 5.0                              # seconds my kernel side gets to come up or go down
HOP = 1.0                                      # cut 5: a call handed one level down gets its deadline this much earlier
GRACE = 0.3                                    # cut 5: a tool is killed this long after its call's deadline
HERE = os.path.dirname(os.path.realpath(__file__))
USAGE = ("usage: K/exec S                                          (resident)\n"
         "       K/exec S --once --depth=N --deadline=T [--chain=JSON] '{\"text\": ...}'   (short-lived, prints the answer)\n"
         "       aos-call S '{\"text\": ...}'                        (as a tool: runs in the caller's kernel side)\n")


def fail(code, kind, msg):
    print(f"quad: error: {kind} {msg}", file=sys.stderr)
    sys.exit(code)


def text_of(arg):
    """the "text" of one JSON object, or exit 2."""
    try:
        v = json.loads(arg)
    except ValueError as e:
        fail(2, "ArgumentsBad", f"not JSON ({e}); want one JSON object with \"text\"")
    if not isinstance(v, dict) or not isinstance(v.get("text"), str) or not v["text"].strip():
        fail(2, "ArgumentsBad", "want one JSON object with \"text\", a non-empty string")
    return v["text"]


def chain_of(text):
    """a chain as JSON text -> a list of strings, or None if it is not one."""
    try:
        c = json.loads(text or "[]")
    except ValueError:
        return None
    return c if isinstance(c, list) and all(isinstance(x, str) for x in c) else None


def parse_once(args):
    """--once --depth=N --deadline=T [--chain=JSON] JSON -> (depth, deadline, chain, text); exit 2 on bad usage,
    125 past the depth limit, 124 past the deadline."""
    flags = dict(a[2:].split("=", 1) for a in args[1:-1] if a.startswith("--") and "=" in a)
    if (len(args) not in (4, 5) or args[0] != "--once" or len(flags) != len(args) - 2
            or not {"depth", "deadline"} <= set(flags) <= {"depth", "deadline", "chain"}):
        print(USAGE, file=sys.stderr, end="")
        sys.exit(2)
    try:
        depth, deadline = int(flags["depth"]), float(flags["deadline"])
    except ValueError:
        print(USAGE, file=sys.stderr, end="")
        sys.exit(2)
    chain = chain_of(flags.get("chain"))
    if chain is None:
        fail(2, "ArgumentsBad", "--chain is not a JSON list of strings")
    text = text_of(args[-1])
    if depth > MAX_DEPTH:
        fail(125, "DepthLimit", f"depth {depth} is past the limit {MAX_DEPTH}; not starting")
    if time.time() >= deadline:
        fail(124, "Deadline", "the deadline has passed before I started")
    return depth, deadline, chain, text


def as_tool(S, args, tool_timeout):
    """called as a tool: exec the caller's kernel side with S --once ...; never returns."""
    if len(args) != 1:
        print(USAGE, file=sys.stderr, end="")
        sys.exit(2)
    text_of(args[0])
    caller = os.environ.get("AOS_SELF", "")
    kx = f"{caller}/exec"
    if not caller or not os.path.isfile(kx) or not os.access(kx, os.X_OK):
        fail(125, "NoKernel", f"the caller ({caller or 'no $AOS_SELF'}) has no kernel side to start me in "
                              f"(no runnable {kx if caller else '$AOS_SELF/exec'})")
    try:
        depth = int(os.environ.get("QUAD_DEPTH") or 0) + 1
        deadline = float(os.environ.get("QUAD_DEADLINE") or time.time() + max(tool_timeout - 1, 1)) - HOP
    except ValueError:
        fail(2, "EnvBad", "QUAD_DEPTH or QUAD_DEADLINE is not a number")
    chain = chain_of(os.environ.get("QUAD_CHAIN"))
    if chain is None:
        fail(2, "EnvBad", "QUAD_CHAIN is not a JSON list of strings")
    if depth > MAX_DEPTH:
        fail(125, "DepthLimit", f"depth {depth} is past the limit {MAX_DEPTH}; not starting")
    os.execv(kx, [kx, S, "--once", f"--depth={depth}", f"--deadline={deadline:.3f}", f"--chain={json.dumps(chain)}", args[0]])


# ---- small parts of quad-agent's loop (moved here in cut 5 to keep it under 300 lines) ----
def link(target, path):
    if os.path.lexists(path):
        os.unlink(path)
    os.symlink(target, path)


def args_text(a):
    """a call's arguments as the JSON text a tool gets (the model's own text is kept as it is)."""
    return a if isinstance(a, str) else json.dumps({} if a is None else a)


class Item:
    """one thing someone said; conn is the asker's socket (ask) or None (say); done(ok, text): --once's own.
    chain, deadline, depth: what came with an ask (cut 5); a say waits on nothing, so it brings none."""
    def __init__(self, text, conn, done=None, chain=(), deadline=None, depth=0):
        self.text, self.conn, self.done = text, conn, done
        self.chain, self.deadline, self.depth = list(chain), deadline, depth

    def answer(self, ok, text):
        if self.conn:
            reply(self.conn, {"ok": ok, "text": text})
        if self.done:
            self.done(ok, text)


def reply(conn, obj):
    try:
        conn.sendall((json.dumps(obj) + "\n").encode())
    except OSError:
        pass                                   # the asker went away
    conn.close()


# ---- one tool call's context (cut 5), the environment passed on (cut 5), the kernel side and P/tools (cuts 1, 2) ----
def call_ctx(P, base, items, tool_timeout):
    """cut 5: what one tool call of mine gets, from my own (base: depth, deadline or None, chain) and what came with
    the asks of this round (items: .depth, .deadline, .chain). Returns (env, kill timeout, deadline-bound?):
    env QUAD_DEPTH = the deepest; QUAD_CHAIN = me, then all waiting on this round (each once, in order);
    QUAD_DEADLINE = the earliest of theirs and now + tool_timeout - 1. The tool is killed GRACE after theirs
    (deadline-bound) when that comes before now + tool_timeout - 1, else at tool_timeout."""
    depth, deadline, chain = base
    real = os.path.realpath(P)
    seen = [real]
    for c in [chain] + [it.chain for it in items]:
        seen += [x for x in c if x not in seen]
    dls = [d for d in [deadline] + [it.deadline for it in items] if d is not None]
    now = time.time()
    dl = min(dls + [now + tool_timeout - 1])
    bound = bool(dls) and min(dls) < now + tool_timeout - 1
    env = {"QUAD_DEPTH": str(max([depth] + [it.depth for it in items])), "QUAD_DEADLINE": f"{dl:.3f}",
           "QUAD_CHAIN": json.dumps(seen)}
    return env, max(dl - now + GRACE, 0.1) if bound else tool_timeout, bound


def kept_env(env=None):
    """cut 5, proposed: the environment that goes on to what I start (through my kernel side) and to my tools --
    only the names and prefixes in env-keep.json next to this file; the rest (API keys, say) stays with me and my llm.
    A missing or broken env-keep.json keeps nothing but PATH (and says so once on stderr)."""
    env = os.environ if env is None else env
    try:
        with open(f"{HERE}/env-keep.json") as f:
            k = json.load(f)
        names, prefixes = set(k["names"]), tuple(k["prefixes"])
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"quad: warning: env-keep.json not read ({e}); keeping PATH only", file=sys.stderr)
        names, prefixes = {"PATH"}, ()
    return {n: v for n, v in env.items() if n in names or n.startswith(prefixes)}


def kernel_up(KERNEL, P, quiet):
    """start aos-kernel on my own folder, with kept_env() (what it starts gets that, not all of mine); return it once
    its .sock answers, or None (it is then ended)."""
    kp = subprocess.Popen([KERNEL, P], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL if quiet else None, env=kept_env())
    end = time.monotonic() + KERNEL_WAIT
    while time.monotonic() < end and kp.poll() is None:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        try:
            cwd = os.getcwd()
            os.chdir(P)                        # relative connect: socket paths stop at 107 bytes
            s.connect(".sock")
            return kp
        except OSError:
            time.sleep(0.02)
        finally:
            os.chdir(cwd)
            s.close()
    kernel_down(kp)
    return None


def kernel_down(kp):
    """SIGTERM my kernel (it kills what it started), wait KERNEL_WAIT s, then SIGKILL."""
    if kp is None or kp.poll() is not None:
        return
    kp.terminate()
    try:
        kp.wait(KERNEL_WAIT)
    except subprocess.TimeoutExpired:
        kp.kill()
        kp.wait()


def place_kernel_entry(P):
    """P/.aos/kernel/exec (spec rules 13, 14): hands everything to P/exec; P written in, so a link to it works too."""
    os.makedirs(f"{P}/.aos/kernel", exist_ok=True)
    tmp = f"{P}/.aos/kernel/.exec.new"
    with open(tmp, "w") as f:
        f.write(f"#!/bin/sh\nexec {shlex.quote(P + '/exec')} \"$@\"\n")
    os.chmod(tmp, 0o755)
    os.replace(tmp, f"{P}/.aos/kernel/exec")


def own_tools(S, P):
    """P/tools: a folder of my own, one link per member of S/tools (dot names left out), to S resolved."""
    os.makedirs(f"{P}/tools", exist_ok=True)
    st = os.path.realpath(f"{S}/tools")
    for n in sorted(os.listdir(st)) if os.path.isdir(st) else []:
        if not n.startswith("."):
            p = f"{P}/tools/{n}"
            if os.path.lexists(p):
                os.unlink(p)
            os.symlink(f"{st}/{n}", p)


def prune_mounts(P):
    """cut 5: my tools that lead into some running agent's funcs/ (mount, give) and are broken now (it ended, its cell
    is gone): take them and their NAME.json away. Returns the names taken."""
    T, out = f"{P}/tools", []
    for n in sorted(os.listdir(T)) if os.path.isdir(T) else []:
        p = f"{T}/{n}"
        if (not n.endswith(".json") and os.path.islink(p) and not os.path.exists(p)
                and "/funcs/" in os.readlink(p)):
            os.unlink(p)
            if os.path.lexists(f"{p}.json"):
                os.unlink(f"{p}.json")
            out.append(n)
    return out


# ---- funcs/: what a running quad agent offers as tools (cut 4; user 12-06 question 3 a) ----
TEXT = {"type": "object", "properties": {"text": {"type": "string", "minLength": 1}}, "required": ["text"],
        "additionalProperties": False}
NONE = {"type": "object", "properties": {}, "additionalProperties": False}
FUNCS = {                                      # the four built in: name -> (description, inputSchema)
    "ask": ("Ask this running agent one question and wait for its answer.", TEXT),
    "say": ("Hand this running agent one sentence; do not wait (its answer shows up in its own conversation).", TEXT),
    "prompts": ("Read this running agent's conversation so far.", NONE),
    "state": ("Read this running agent's state (name, pid, stage, queue).", NONE),
}


def write(path, text, mode=0o644):
    tmp = f"{os.path.dirname(path)}/.{os.path.basename(path)}.new"
    with open(tmp, "w") as f:
        f.write(text)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def place_funcs(S, P, client):
    """P/funcs: the four built in (small sh files with P written in: they work from a link anywhere), each with its
    NAME.json; then S/funcs' own (a sh file that runs S/funcs/NAME with QUAD_FUNC_OF=P; NAME.json -> S's). Only
    names with a NAME.json are taken from S/funcs; a built-in name there is left out (the built-in one stays)."""
    F = f"{P}/funcs"
    os.makedirs(F, exist_ok=True)
    for n, (d, schema) in FUNCS.items():
        write(f"{F}/{n}", f"#!/bin/sh\nexec {shlex.quote(client)} {shlex.quote(P)} {n} \"$@\"\n", 0o755)
        write(f"{F}/{n}.json", json.dumps({"name": n, "description": d, "inputSchema": schema}, indent=2) + "\n")
    sf = os.path.realpath(f"{S}/funcs")
    for n in sorted(os.listdir(sf)) if os.path.isdir(sf) else []:
        if n.startswith(".") or n.endswith(".json") or n in FUNCS or not os.path.exists(f"{sf}/{n}.json"):
            continue
        write(f"{F}/{n}", f"#!/bin/sh\nQUAD_FUNC_OF={shlex.quote(P)} exec {shlex.quote(f'{sf}/{n}')} \"$@\"\n", 0o755)
        if os.path.lexists(f"{F}/{n}.json"):
            os.unlink(f"{F}/{n}.json")
        os.symlink(f"{sf}/{n}.json", f"{F}/{n}.json")
