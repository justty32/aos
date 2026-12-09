#!/usr/bin/env python3
# client.py - the tool of a resident agent (agentd.py). agentd copies this file into the agent's per-process
# directory once for every tool name (say, ask, ctl, history.out, state.out, ...): the same program under each
# name, owner read+execute only, first line changed to "#!<python> -I". It knows no command: it sends its own
# name, its arguments and the directory it runs in to the sock next to it, gives its stdin when the agent asks,
# and does what the reply lines say ("out" -> stdout, "err" -> stderr, "prompt" -> read a line, the last line's
# "exit" -> its exit code). --raw as the first argument: print every reply line as it is instead (any other
# argument, --json too, goes to the agent).
# Its own exit codes: 3 agent not reachable, 4 connection closed before the last line (or a line that is not
# JSON), 5 local trouble (stdin unreadable, stdout broken other than a closed pipe, own location unknown),
# 130 interrupted. Reads no environment variables.
import sys
if sys.path and not sys.flags.isolated:
    del sys.path[0]                        # never import from the agent's directory (e.g. a json.py dropped there)
import json  # noqa: E402
import os  # noqa: E402
import socket  # noqa: E402

TOOL = "tool"


class StdoutGone(Exception):
    pass


def die(code, msg):
    err("%s: error: %s\n" % (TOOL, msg))
    raise SystemExit(code)


def err(text):
    try:
        sys.stderr.buffer.write(text.encode("utf-8", "replace"))
        sys.stderr.flush()
    except Exception:
        pass


def out(text):
    """Write to stdout; a reader that went away (history.out | head) is not an error."""
    try:
        sys.stdout.buffer.write(text.encode("utf-8", "replace"))
        sys.stdout.buffer.flush()          # listen --follow, chat: each line shows when it comes
    except BrokenPipeError:
        raise StdoutGone()
    except OSError as e:
        die(5, "cannot write to stdout: %s" % e.strerror)


def connect(here):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    path = os.path.join(here, "sock")
    try:
        os.chdir(here)                     # relative name: unix socket paths are limited to 107 bytes
        s.connect("sock")
    except FileNotFoundError:
        die(3, "the agent is not running (no %s)" % path)
    except ConnectionRefusedError:
        die(3, "the agent is not running (%s is left over from a dead agent)" % path)
    except PermissionError:
        die(3, "no permission to connect to %s" % path)
    except OSError as e:
        die(3, "cannot connect to %s: %s" % (path, e.strerror))
    return s


def send(s, obj):
    try:
        s.sendall((json.dumps(obj) + "\n").encode("ascii"))   # \u escapes keep bytes that are not UTF-8 visible
    except (BrokenPipeError, ConnectionResetError):
        pass                               # e.g. too long a line: the agent answered and closed; read that


def read_stdin():
    if sys.stdin is None or sys.stdin.isatty():
        return None
    try:
        data = sys.stdin.buffer.read()
    except OSError as e:
        die(5, "cannot read stdin: %s" % e.strerror)
    return data.decode("utf-8", "surrogateescape")    # the agent says so if it is not UTF-8


def read_line(prompt):
    try:
        if sys.stdin is not None and sys.stdin.isatty():
            try:
                import readline  # noqa: F401  (line editing for input())
            except ImportError:
                pass
            try:
                return input(prompt)
            except KeyboardInterrupt:      # Ctrl-C at a prompt (chat) ends the input like Ctrl-D
                err("\n")
                return None
        line = sys.stdin.readline() if sys.stdin is not None else ""
        return line[:-1] if line.endswith("\n") else (line or None)
    except EOFError:
        return None
    except OSError as e:
        die(5, "cannot read stdin: %s" % e.strerror)


def main():
    global TOOL
    try:
        me = os.path.realpath(__file__)
    except OSError as e:
        die(5, "cannot find where this tool lives: %s" % e.strerror)
    TOOL, here = os.path.basename(me), os.path.dirname(me)
    args = sys.argv[1:]
    raw = args[:1] == ["--raw"]
    if raw:
        args = args[1:]
    try:
        cwd = os.getcwd()
    except OSError:
        cwd = None                         # the agent answers 5 if it needs it
    s = connect(here)
    final, said = None, False
    try:
        send(s, {"op": TOOL, "args": args, "stdin": None, "cwd": cwd, "lazy_stdin": True})
        for line in s.makefile("rb"):
            try:
                obj = json.loads(line)
                if not isinstance(obj, dict):
                    raise ValueError
            except ValueError:
                die(4, "the agent sent a line that is not JSON: %r" % line[:200])
            if raw:
                out(line.decode("utf-8", "replace"))
            else:
                if isinstance(obj.get("out"), str):
                    out(obj["out"])
                if isinstance(obj.get("err"), str):
                    sys.stdout.flush()
                    err(obj["err"])
                    said = True
            if obj.get("read_stdin"):
                send(s, {"stdin": read_stdin()})
            if isinstance(obj.get("prompt"), str):
                sys.stdout.flush()
                got = read_line(obj["prompt"])
                send(s, {"eof": True} if got is None else {"line": got})
            if "ok" in obj:
                final = obj
                break
    except (ConnectionError, socket.timeout) as e:
        die(4, "connection to the agent broke: %s" % (getattr(e, "strerror", None) or e))
    finally:
        s.close()
    if final is None:
        die(4, "the connection closed before the agent answered (it stopped or died; the message may be lost)")
    code = final.get("exit")
    if not isinstance(code, int) or isinstance(code, bool):
        code = 0 if final.get("ok") else 1
        if code and not said and not raw:  # an answer from before the request was read (e.g. too long)
            label = final.get("error") if final.get("status") == "error" else final.get("status")
            err("%s: error: %s: %s\n" % (TOOL, label, final.get("msg") or final.get("error")))
    return code


def quiet_stdout():
    try:
        fd = os.open(os.devnull, os.O_WRONLY)
        os.dup2(fd, sys.stdout.fileno())
    except OSError:
        pass


if __name__ == "__main__":
    try:
        code = main()
        sys.stdout.flush()
    except StdoutGone:
        code = 0
        quiet_stdout()
    except BrokenPipeError:                # the final flush hit a reader that went away
        code = 0
        quiet_stdout()
    except KeyboardInterrupt:
        err("%s: error: interrupted; a message already accepted stays queued (see ctl state)\n" % TOOL)
        code = 130
    except SystemExit as e:
        code = e.code
        try:
            sys.stdout.flush()
        except BrokenPipeError:
            quiet_stdout()
        except OSError:
            pass
    sys.exit(code)
