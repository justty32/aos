#!/usr/bin/env python3
# say - tool of a resident agent (agentd.py): connects to the agent's sock next to this file, sends one request.
# agentd.py copies this file into the agent's directory as say, ask, ctl, history.out and state.out
# (owner read+execute only), changing the TOOL line and the first line (python3 -I). Reads no environment variables.
# Exit: 0 ok, 1 the agent answered with an error, 2 usage, 3 agent not reachable, 4 connection closed before the
# final line, 5 local trouble (stdin unreadable, stdout broken other than a closed pipe, own location unknown),
# 130 interrupted.
import sys
if sys.path and not sys.flags.isolated:
    del sys.path[0]                        # never import from the agent's directory (e.g. a json.py dropped there)
import json  # noqa: E402
import os  # noqa: E402
import socket  # noqa: E402

TOOL = "say"
MAX_LINE = 1048576
USAGE = {
    "say": "usage: say [-v] [--] TEXT...  (or TEXT on stdin)\nDeliver a message to the agent; prints its id once "
           "accepted.",
    "ask": "usage: ask [-v] [--] TEXT...  (or TEXT on stdin)\nDeliver a message and wait for the agent's final "
           "answer; prints it. -v: progress lines on stderr.",
    "ctl": "usage: ctl save [DIR] | load [DIR] | dump | state | cancel | stop | autosave SECONDS | autosave off\n"
           "  save      write the save now: into DIR, or into the default save directory (read back at start)\n"
           "  load      replace the conversation in memory with the save in DIR (default: the default save\n"
           "            directory); unsaved turns are discarded; refused while the agent is busy\n"
           "            (a relative DIR is taken from your current directory)\n"
           "  dump      print the conversation as JSONL on stdout (nothing is written to disk)\n"
           "  autosave  save every SECONDS, only when there is something new; off turns it off\n"
           "  state     print one JSON line: what the agent is doing now\n"
           "  cancel    abort the current turn; queued messages still run\n"
           "  stop      shut the agent down (the current turn is aborted); returns when it has stopped",
    "history.out": "usage: history.out\nPrint the conversation as JSONL on stdout (same as ctl dump).",
    "state.out": "usage: state.out\nPrint one JSON line: what the agent is doing now (same as ctl state).",
}


class StdoutGone(Exception):
    pass


def die(code, msg):
    try:
        sys.stderr.write("%s: error: %s\n" % (TOOL, msg))
        sys.stderr.flush()
    except Exception:
        pass
    raise SystemExit(code)


def out(text):
    """Write to stdout; a reader that went away (history.out | head) is not an error."""
    try:
        sys.stdout.buffer.write(text.encode("utf-8", "replace"))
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


def main():
    args = sys.argv[1:]
    verbose = False
    while args and args[0].startswith("-") and args[0] != "-":   # options only before the text
        a = args.pop(0)
        if a == "--":
            break
        if a in ("-h", "--help"):
            out(USAGE[TOOL] + "\n")
            return 0
        if a == "-v" and TOOL in ("say", "ask"):
            verbose = True
            continue
        die(2, "unknown option %s (put -- before text that starts with -)\n%s" % (a, USAGE[TOOL]))
    for a in args:
        try:
            a.encode("utf-8")
        except UnicodeEncodeError:
            die(2, "an argument is not valid UTF-8 text")
    try:
        here = os.path.dirname(os.path.realpath(__file__))
    except OSError as e:
        die(5, "cannot find where this tool lives: %s" % e.strerror)
    if TOOL in ("say", "ask"):
        if args:
            text = " ".join(args)
        elif sys.stdin is None or sys.stdin.isatty():
            die(2, "nothing to send\n" + USAGE[TOOL])
        else:
            try:
                data = sys.stdin.buffer.read()
            except OSError as e:
                die(5, "cannot read stdin: %s" % e.strerror)
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                die(2, "stdin is not valid UTF-8 text")
        if not text.strip():
            die(2, "nothing to send\n" + USAGE[TOOL])
        req = {"op": TOOL, "text": text}
    elif TOOL == "ctl":
        if not args:
            die(2, "no command\n" + USAGE[TOOL])
        if args[0] in ("save", "load") and len(args) > 1:
            path = " ".join(args[1:])       # the rest is one directory name, spaces included
            if not path.strip():
                die(2, "empty directory name\n" + USAGE[TOOL])
            if not os.path.isabs(path):     # the agent would take it from its own cwd: send it absolute
                try:
                    path = os.path.join(os.getcwd(), path)
                except OSError as e:
                    die(5, "cannot find the current directory to resolve %s: %s" % (path, e.strerror))
            args = [args[0], path]
        req = {"op": "ctl", "cmd": " ".join(args)}
    else:
        if args:
            die(2, "no arguments expected\n" + USAGE[TOOL])
        req = {"op": "ctl", "cmd": "dump" if TOOL == "history.out" else "state"}
    cmd = req.get("cmd", "").split()[:1]
    s = connect(here)
    final = None
    try:
        try:
            s.sendall((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
        except (BrokenPipeError, ConnectionResetError):
            pass                           # e.g. a request over MAX_LINE: the agent answered and closed; read it
        for line in s.makefile("rb"):
            try:
                obj = json.loads(line)
            except ValueError:
                die(4, "the agent sent a line that is not JSON: %r" % line[:200])
            if "dump" in obj:
                out(json.dumps(obj["dump"], ensure_ascii=False) + "\n")
                continue
            if "event" in obj:
                if verbose:
                    sys.stderr.write(json.dumps(obj, ensure_ascii=False) + "\n")
                continue
            final = obj
            break
    except (ConnectionError, socket.timeout) as e:
        die(4, "connection to the agent broke: %s" % (getattr(e, "strerror", None) or e))
    finally:
        s.close()
    if final is None:
        die(4, "the connection closed before the agent answered (it stopped or died; the message may be lost)")
    if not final.get("ok"):
        if cmd == ["stop"] and final.get("status") == "stopping":
            out("stopping\n")
            return 0
        label = final.get("error") if final.get("status") == "error" else final.get("status")
        die(1, "%s: %s" % (label, final.get("msg") or final.get("error")))
    if TOOL == "say":
        out("%s\n" % final.get("id"))
    elif TOOL == "ask":
        answer = final.get("answer")
        if not isinstance(answer, str):
            answer = "" if answer is None else json.dumps(answer, ensure_ascii=False)
        out(answer if answer.endswith("\n") else answer + "\n")
    elif cmd == ["state"]:
        out(json.dumps(final, ensure_ascii=False) + "\n")
    elif cmd == ["stop"]:
        out("stopped" + (" (saved first)" if final.get("saved") else "") + "\n")
    elif final.get("text"):
        out(final["text"] + "\n")
    return 0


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
        try:
            sys.stderr.write("%s: error: interrupted; a message already accepted stays queued (see ctl state)\n"
                             % TOOL)
        except Exception:
            pass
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
