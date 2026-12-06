# quad_lib: the parts of quad-agent kept apart -- the entry's three ways of being called (resident, --once, as a tool) with depth and deadline, and its kernel side and own tools/ folder; split out to keep quad-agent under 300 lines.
"""Imported by quad-agent (same folder). Not a program.
How quad-agent was called, told by "am I in my own cell" (AOS_NAME_PID is my PID), never by guessing the arguments:
  in my cell, no arguments                               resident (K/exec S)
  in my cell, --once --depth=N --deadline=T JSON          short-lived: answer JSON's "text" once, print it, end
  not in my cell, one argument JSON                       called as a tool (aos-call S JSON, through tool-call):
        hand it to the caller's kernel side: exec $AOS_SELF/exec S --once --depth=N+1 --deadline=T JSON
JSON is one object with "text" (a non-empty string), else exit 2. Depth: N = $QUAD_DEPTH of the calling agent (0 if
unset; a --once agent gives its own to its tools), at most MAX_DEPTH, else 125. Deadline T (seconds since the epoch):
$QUAD_DEADLINE of the calling agent, else now + its tool timeout - 1 (the helper ends just before the caller would
kill the tool; killing the tool would not reach the helper, which runs in the caller's kernel)."""
import json, os, shlex, socket, subprocess, sys, time

MAX_DEPTH = 3                                  # proposed 12-06
KERNEL_WAIT = 5.0                              # seconds my kernel side gets to come up or go down
USAGE = ("usage: K/exec S                                          (resident)\n"
         "       K/exec S --once --depth=N --deadline=T '{\"text\": ...}'   (short-lived, prints the answer)\n"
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


def parse_once(args):
    """--once --depth=N --deadline=T JSON -> (depth, deadline, text); exit 2 on bad usage, 125 past the depth
    limit, 124 past the deadline."""
    if len(args) != 4 or args[0] != "--once" or not args[1].startswith("--depth=") or not args[2].startswith("--deadline="):
        print(USAGE, file=sys.stderr, end="")
        sys.exit(2)
    try:
        depth, deadline = int(args[1][8:]), float(args[2][11:])
    except ValueError:
        print(USAGE, file=sys.stderr, end="")
        sys.exit(2)
    text = text_of(args[3])
    if depth > MAX_DEPTH:
        fail(125, "DepthLimit", f"depth {depth} is past the limit {MAX_DEPTH}; not starting")
    if time.time() >= deadline:
        fail(124, "Deadline", "the deadline has passed before I started")
    return depth, deadline, text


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
        deadline = float(os.environ.get("QUAD_DEADLINE") or time.time() + max(tool_timeout - 1, 1))
    except ValueError:
        fail(2, "EnvBad", "QUAD_DEPTH or QUAD_DEADLINE is not a number")
    if depth > MAX_DEPTH:
        fail(125, "DepthLimit", f"depth {depth} is past the limit {MAX_DEPTH}; not starting")
    os.execv(kx, [kx, S, "--once", f"--depth={depth}", f"--deadline={deadline:.3f}", args[0]])


# ---- the kernel side and P/tools (cuts 1, 2) ----
def kernel_up(KERNEL, P, quiet):
    """start aos-kernel on my own folder; return it once its .sock answers, or None (it is then ended)."""
    kp = subprocess.Popen([KERNEL, P], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL if quiet else None)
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
