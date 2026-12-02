"""For parts/tools.py: check a tool added with `tools add` and run it when the model calls it.

An added tool is {"name", "description", "parameters", "command": [program, fixed args...], "timeout_s"}. A call
runs the program in the agent's cwd under shellguard.py (the shell tool's guard, parts/shell.py), so the program
and everything it starts are killed on timeout, cancel, stop or when it exits. The program gets no shell parsing:
the guard's sh only runs `exec 'program' 'arg'...` with every word quoted, and the model's arguments come on stdin
as one line of JSON (a quoted here-document, so the shell does not touch it either)."""
import json
import math
import os
import re
import shlex
import shutil
import stat
from types import SimpleNamespace

from parts.files import open_regular
from parts.shell import shell as guarded

NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
NO_PARAMS = {"type": "object", "properties": {}}
MAX_TIMEOUT_S = 3600.0
MAX_ARGS_BYTES = 120000          # one argv string is at most 128 KiB on Linux; the here-document travels in one
STDERR_TAIL = 2000
EOF = "AOS_TOOL_ARGS_END"
KEYS = ("name", "description", "parameters", "command", "timeout_s")


class Bad(Exception):
    """A tool spec that cannot be added: the message says why."""


def check_name(name):
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise Bad("bad tool name %r: use letters, digits, _ and -, at most 64 characters" % (name,))
    return name


def default_name(prog):
    """The program's file name without its extension; characters a name cannot have become _."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", os.path.splitext(os.path.basename(prog))[0])[:64] or "tool"


def resolve_program(prog, cwd):
    """A program as given -> its absolute path. With a /: a path (relative ones from cwd); without: a file in cwd,
    else one on PATH. It must be an executable regular file."""
    if not isinstance(prog, str) or not prog or "\0" in prog:
        raise Bad("the program must be a non-empty string")
    if "/" in prog:
        path = os.path.normpath(os.path.join(cwd, prog))
    elif os.path.exists(os.path.join(cwd, prog)):
        path = os.path.join(cwd, prog)
    else:
        path = shutil.which(prog)
        if path is None:
            raise Bad("%s: no such program (not in %s, not on PATH)" % (prog, cwd))
        path = os.path.abspath(path)
    if not os.path.exists(path):
        raise Bad("%s: no such file" % path)
    if not os.path.isfile(path):
        raise Bad("%s: not a regular file" % path)
    if not os.access(path, os.X_OK):
        raise Bad("%s: not executable (chmod +x it)" % path)
    return path


def loose_program(path):
    """A warning when someone other than you (or root) could change what runs: the program is not yours or is
    writable by group or others, or its directory is (a sticky one like /tmp is fine). None when not."""
    for p, is_dir in ((path, False), (os.path.dirname(path), True)):
        try:
            st = os.stat(p)
        except OSError:
            return None
        loose = st.st_mode & 0o022 and not (is_dir and st.st_mode & stat.S_ISVTX)
        if st.st_uid not in (os.getuid(), 0) or loose:
            return ("warning: %s %s; whoever can change it chooses what runs here\n"
                    % (p, "is not yours" if not loose else "is writable by group or others"))
    return None


def check_params(p):
    if not isinstance(p, dict) or p.get("type") != "object":
        raise Bad("parameters must be a JSON schema object with \"type\": \"object\"")
    return p


def parse_params(text, cwd):
    """--params: JSON text (starts with {) or a file holding it."""
    if not text.lstrip().startswith("{"):
        path = os.path.join(cwd, text)
        try:
            with os.fdopen(open_regular(path, os.O_RDONLY), "rb") as f:   # a FIFO must not block the agent
                text = f.read(1 << 20).decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise Bad("--params %s: %s" % (path, getattr(e, "strerror", None) or e))
    try:
        return check_params(json.loads(text))
    except ValueError as e:
        raise Bad("--params is not JSON: %s" % e)


def check_timeout(t, default):
    if t is None:
        return float(default)
    if isinstance(t, str):
        try:
            t = float(t)
        except ValueError:
            raise Bad("timeout must be a number of seconds, got %r" % t)
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) or not 0 < t <= MAX_TIMEOUT_S:
        raise Bad("timeout must be a number of seconds above 0 and at most %g, got %r" % (MAX_TIMEOUT_S, t))
    return float(t)


def make_spec(d, cwd, default_timeout, check_program=True):
    """A spec from the command line or a definition file (also {"type":"function","function":{...}, "command",
    "timeout_s"}, the shape `tools get` prints) -> a checked spec with an absolute program path. Raises Bad."""
    if not isinstance(d, dict):
        raise Bad("a tool definition must be a JSON object")
    if isinstance(d.get("function"), dict):
        d = dict(d["function"], **{k: d[k] for k in ("command", "timeout_s") if k in d})
    extra = sorted(set(d) - set(KEYS) - {"type", "strict"})
    if extra:
        raise Bad("unknown key(s) %s (a tool has %s)" % (", ".join(extra), ", ".join(KEYS)))
    cmd = d.get("command")
    if isinstance(cmd, str):
        cmd = [cmd]
    if not isinstance(cmd, list) or not cmd or not all(isinstance(a, str) and "\0" not in a for a in cmd):
        raise Bad("command must be a non-empty list of strings: [program, args...]")
    prog = resolve_program(cmd[0], cwd) if check_program else cmd[0]
    name = check_name(d.get("name") or default_name(prog))
    desc = d.get("description")
    if desc is None:
        desc = "Runs the program %s (added with tools add). Arguments go to it as JSON on stdin." % os.path.basename(prog)
    if not isinstance(desc, str):
        raise Bad("description must be a string")
    params = check_params(d["parameters"]) if d.get("parameters") is not None else dict(NO_PARAMS)
    return {"name": name, "description": desc, "parameters": params, "command": [prog] + cmd[1:],
            "timeout_s": check_timeout(d.get("timeout_s"), default_timeout)}


def definition(spec):
    """What the model sees."""
    return {"type": "function", "function": {"name": spec["name"], "description": spec["description"],
                                             "parameters": spec["parameters"]}}


def _tail(text):
    text = text.rstrip()
    return text if len(text) <= STDERR_TAIL else "..." + text[-STDERR_TAIL:]


async def run_program(agent, spec, args):
    """Run the tool's program for one call -> the result string ("error: ..." when it failed)."""
    name = spec["name"]
    payload = json.dumps(args, ensure_ascii=True)
    if len(payload) > MAX_ARGS_BYTES:
        return "error: the arguments for %s are too large (%d bytes, at most %d)" % (name, len(payload), MAX_ARGS_BYTES)
    script = "exec %s <<'%s'\n%s\n%s\n" % (" ".join(shlex.quote(a) for a in spec["command"]), EOF, payload, EOF)
    st = SimpleNamespace(agent=agent, timeout=spec["timeout_s"], cap=agent.opts["output_cap"], spawned=0)
    out = json.loads(await guarded(st, {"command": script}))
    notes = [out[k] for k in ("not_killed", "warning") if k in out]
    if "truncated" in out:
        notes.insert(0, out["truncated"])
    err = _tail(out["stderr"])
    if "timed_out" in out or "killed" in out:
        msg = "error: %s did not finish: %s" % (name, out.get("timed_out") or out.get("killed"))
    elif out["exit_code"] is None:
        msg = "error: %s: no exit code" % name
    elif out["exit_code"] == 126 or out["exit_code"] == 127 and err.startswith(("sh:", "/bin/sh:")):
        msg = "error: %s: its program could not be started (%s)" % (name, spec["command"][0])
    elif out["exit_code"] != 0:
        msg = "error: %s exited with code %d" % (name, out["exit_code"])
    else:
        text = out["stdout"] or "(no output)"
        return text + "".join("\n[%s]" % n for n in notes)
    return msg + ("\nstderr:\n" + err if err else "") + "".join("\n[%s]" % n for n in notes)
