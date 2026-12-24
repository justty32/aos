"""userask: the shared part of the tools user_ask and user_notify: the arguments JSON becomes `<user node> attention ask|notify --from $AOS_AGENT_SELF ...`.

"Tools" in aos-spec/agent/attention: for agents with no shell. The user node is $AOS_USER_KERNEL (the node or a door
to it: its kernel may name it, aos-spec/proc/kernel/user.md); when that is not set, the nearest `kernel/procs/user`
found going up from $AOS_AGENT_SELF. What the call printed is printed as it
is. Its exit code is given back but for 3 (taken, the answer comes later as a letter), which a tool gives as 0: an
agent shows every other exit of a tool to its model as a failure, and taken is not one. 2 = the item is not well
formed, the lines say what to fix; 5 = over a limit."""
TAKEN = 3
import json
import os
import subprocess
import sys

from aos_tool import toolio
from aos_tool.mail import _aos

FLAGS = ("kind", "level", "by", "topic", "replace")


def user_node(me):
    u = os.environ.get("AOS_USER_KERNEL", "")
    if u.startswith("/"):
        return u
    d = me
    while d and d != "/":
        d = os.path.dirname(d)
        if os.path.isdir(os.path.join(d, "kernel", "procs", "user")):
            return os.path.join(d, "kernel", "procs", "user")
    return None


def main(op, here):
    """op = ask | notify; here = the tool's own folder."""
    toolio.start("user_" + op)
    a = toolio.arguments(here)
    me = os.environ.get("AOS_AGENT_SELF", "")
    if not me.startswith("/"):
        toolio.die("SelfMissing", "AOS_AGENT_SELF is not set (an agent sets it when it runs its tools)")
    u = user_node(me)
    if u is None:
        toolio.die("UserMissing", "AOS_USER_KERNEL is not set and no kernel/procs/user is above " + me)
    aos = _aos()
    if aos is None:
        toolio.die("AosMissing", "no aos: neither $AOS_HOME/bin/aos nor aos on PATH")
    argv = (["check"] if a.get("check") else []) + [op, "--from", me]
    for k in FLAGS:
        if k in a:
            argv += ["--" + k, str(a[k])]
    try:
        p = subprocess.run([aos, "req", u, "attention"] + argv, input=json.dumps(a["item"], ensure_ascii=False).encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except subprocess.TimeoutExpired:
        toolio.die("CallFailed", "timed out after 120 s")
    except OSError as e:
        toolio.die("CallFailed", "calling %s: %s" % (u, getattr(e, "strerror", None) or e))
    if p.returncode in (126, 127):          # aos itself could not reach the user node: its stderr line starts with "aos: "
        for line in p.stderr.decode("utf-8", "replace").splitlines():
            if line.startswith("aos: "):
                toolio.die("UserDown", line[5:])
    sys.stdout.buffer.write(p.stdout + p.stderr)
    sys.stdout.flush()
    sys.exit(0 if p.returncode == TAKEN else p.returncode)
