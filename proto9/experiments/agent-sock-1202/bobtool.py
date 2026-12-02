#!/usr/bin/env python3
# say - tool of a resident agent (agentd.py): connects to the agent's sock next to this file, sends one request.
# agentd.py copies this file into the agent's directory as say, ask, ctl, history.out and state.out
# (read+execute only), changing the TOOL line.
# Exit: 0 ok, 1 the agent answered with an error, 2 usage, 3 agent not reachable, 4 connection closed before the final line.
import json
import os
import socket
import sys

TOOL = "say"
HERE = os.path.dirname(os.path.realpath(__file__))
USAGE = {
    "say": "usage: say [-v] TEXT...  (or TEXT on stdin)\nDeliver a message to the agent; prints its id once accepted.",
    "ask": "usage: ask [-v] TEXT...  (or TEXT on stdin)\nDeliver a message and wait for the agent's final answer; "
           "prints it. -v: progress lines on stderr.",
    "ctl": "usage: ctl save | dump | state | stop | autosave SECONDS | autosave off\n"
           "  save      write the save file now (the agent reads it back when it starts again)\n"
           "  dump      print the conversation as JSONL on stdout (nothing is written to disk)\n"
           "  autosave  save every SECONDS, only when there is something new; off turns it off\n"
           "  state     print one JSON line: what the agent is doing now\n"
           "  stop      shut the agent down (the current turn is aborted); returns when it has stopped",
    "history.out": "usage: history.out\nPrint the conversation as JSONL on stdout (same as ctl dump).",
    "state.out": "usage: state.out\nPrint one JSON line: what the agent is doing now (same as ctl state).",
}


def die(code, msg):
    sys.stderr.write("%s: error: %s\n" % (TOOL, msg))
    sys.exit(code)


def connect():
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    path = os.path.join(HERE, "sock")
    old = os.open(".", os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.chdir(HERE)                     # relative name: unix socket paths are limited to 107 bytes
        s.connect("sock")
    except FileNotFoundError:
        die(3, "the agent is not running (no %s)" % path)
    except ConnectionRefusedError:
        die(3, "the agent is not running (%s is left over from a dead agent)" % path)
    except PermissionError:
        die(3, "no permission to connect to %s" % path)
    except OSError as e:
        die(3, "cannot connect to %s: %s" % (path, e.strerror))
    finally:
        os.fchdir(old)
        os.close(old)
    return s


def main():
    args = sys.argv[1:]
    if "-h" in args or "--help" in args:
        print(USAGE[TOOL])
        return 0
    verbose = "-v" in args
    args = [a for a in args if a != "-v"]
    if TOOL in ("say", "ask"):
        text = " ".join(args) if args else ("" if sys.stdin.isatty() else sys.stdin.read())
        if not text.strip():
            die(2, "nothing to send\n" + USAGE[TOOL])
        req = {"op": TOOL, "text": text}
    elif TOOL == "ctl":
        if not args:
            die(2, "no command\n" + USAGE[TOOL])
        req = {"op": "ctl", "cmd": " ".join(args)}
    else:
        if args:
            die(2, "no arguments expected\n" + USAGE[TOOL])
        req = {"op": "ctl", "cmd": "dump" if TOOL == "history.out" else "state"}
    cmd = req.get("cmd", "").split()[:1]
    s = connect()
    out = sys.stdout
    try:
        s.sendall((json.dumps(req, ensure_ascii=False) + "\n").encode())
        final = None
        for line in s.makefile("rb"):
            try:
                obj = json.loads(line)
            except ValueError:
                die(4, "the agent sent a line that is not JSON: %r" % line[:200])
            if "dump" in obj:
                out.write(json.dumps(obj["dump"], ensure_ascii=False) + "\n")
                continue
            if "event" in obj:
                if verbose:
                    sys.stderr.write(json.dumps(obj, ensure_ascii=False) + "\n")
                continue
            final = obj
            break
    except ConnectionError as e:
        die(4, "connection to the agent broke: %s" % e.strerror)
    finally:
        s.close()
    if final is None:
        die(4, "the connection closed before the agent answered (it stopped or died; the message may be lost)")
    if not final.get("ok"):
        if cmd == ["stop"] and final.get("status") == "stopping":
            print("stopping")
            return 0
        die(1, "%s: %s" % (final.get("status"), final.get("msg") or final.get("error")))
    if TOOL == "say":
        print(final.get("id"))
    elif TOOL == "ask":
        answer = final.get("answer") or ""
        out.write(answer if answer.endswith("\n") else answer + "\n")
    elif cmd == ["state"]:
        print(json.dumps(final, ensure_ascii=False))
    elif cmd == ["stop"]:
        print("stopped" + (" (saved first)" if final.get("saved") else ""))
    elif final.get("text"):
        print(final["text"])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        die(130, "interrupted; a message already accepted stays queued (see ctl state)")
    except BrokenPipeError:                # e.g. history.out | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(0)
