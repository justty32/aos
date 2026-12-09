"""The command line: read the options, build the agent, set it up, serve until it stops."""
import argparse
import asyncio
import math
import os
import signal
import sys

from core.agent import Agent
from core.brain_fake import FakeBrain
from core.brain_http import HttpBrain
from core.definition import AUTOSAVE_MIN_S, DEF_DECL, parse_autosave, read_definition, read_small
from core.errors import SetupError
from core.settings import take_api_key
from core.text import log


def brain_maker(a):
    """make_brain(settings) for Agent: the brain once the settings (address, model) are known."""
    def make(settings):
        if a.brain == "echo":
            return FakeBrain()
        url, model = settings.get("llm_url"), settings.get("model")
        missing = []
        if not url:
            missing.append("the model's address (give --llm-url URL or set OPENAI_BASE_URL, e.g. "
                           "http://localhost:4000/v1)")
        if not model:
            missing.append("the model's name (give --model NAME or set AOS_AGENT_MODEL)")
        if missing:
            raise SetupError("missing " + " and ".join(missing) + " (or put them in a --def file, or start where "
                             "a save has them); or use --brain echo to try it without a model")
        withheld = settings.key_withheld()
        if withheld:
            log(withheld)
        try:
            return HttpBrain(url, model, settings.secret(), a.llm_timeout)
        except ValueError as e:
            raise SetupError(str(e))
    return make


def ask_terminal(question):
    """Ask on the terminal (stderr, stdin); True for y or yes."""
    sys.stderr.write(question)
    sys.stderr.flush()
    return sys.stdin.readline().strip().lower() in ("y", "yes")


def autosave_arg(s):
    try:
        return parse_autosave(s.strip()) or 0
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def positive(s):
    try:
        v = float(s)
    except ValueError:
        v = -1
    if not (v > 0 and math.isfinite(v)):
        raise argparse.ArgumentTypeError("needs a number of seconds > 0")
    return v


class Interrupted(BaseException):
    pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run a resident agent working in the current directory (its work "
                                             "area; the model's tools work there). Its per-process directory holds "
                                             "the tools say/ask/ctl/history.out/state.out, the socket sock and the "
                                             "write-only pipes say.in and ctl.in; the work area's .aos/agent/ holds "
                                             "running, proc -> /proc/PID, use -> the per-process directory, and the "
                                             "save. Start: neither --def nor --load = read .aos/agent's save if "
                                             "there is one; --def = a new agent; --load = that save. Writes "
                                             "nothing to disk while working unless asked (ctl save, autosave). "
                                             "Runs in the foreground. Needs Python >= 3.11 on Linux.",
                                 epilog="Environment: OPENAI_BASE_URL, OPENAI_API_KEY, AOS_AGENT_MODEL (options win); "
                                        "the key is removed from the environment at start, so commands run by the "
                                        "shell tool do not get it. Proxy variables (HTTP_PROXY, HTTPS_PROXY, "
                                        "NO_PROXY, ...) are not used. For https, OpenSSL honours SSL_CERT_FILE "
                                        "and SSL_CERT_DIR.")
    ap.add_argument("--dir", help="a fixed per-process directory instead of $XDG_RUNTIME_DIR/aos/proc/PID: new or "
                                  "empty the first time (then it gets a marker, .aos/agentd); not a symlink; "
                                  "owner-only; kept (read-only) after a stop")
    ap.add_argument("--def", dest="definition", metavar="PATH",
                    help="the definition: a JSON file (keys system or system_file, model, llm_url, name, autosave; "
                         "all optional), or a directory whose " + DEF_DECL + " names that file; starts a new "
                         "agent unless --load is given too")
    ap.add_argument("--agent-dir", metavar="DIR", help="the work area's directory for this agent (default .aos/agent; "
                                                       "e.g. .aos/agents/NAME for a second agent in the same folder)")
    ap.add_argument("--name", help="the agent's name (default: from --def or the save, else --dir's base name, else "
                                   "agent)")
    ap.add_argument("--brain", choices=("http", "echo"), default="http",
                    help="http = an OpenAI-compatible endpoint; echo = in-process fake that echoes (for trying it)")
    ap.add_argument("--llm-url", help="base URL of the endpoint; POSTs to URL/chat/completions, or to URL itself "
                                      "if it ends in /chat/completions (default: $OPENAI_BASE_URL; no built-in "
                                      "default)")
    ap.add_argument("--model", help="model name (default: $AOS_AGENT_MODEL; no built-in default)")
    ap.add_argument("--llm-timeout", type=positive, default=300.0,
                    help="seconds one model call may take in total (default 300)")
    ap.add_argument("--system", metavar="FILE", help="file with the system prompt")
    ap.add_argument("--autosave", type=autosave_arg, metavar="SECONDS|off",
                    help="save every SECONDS (>= %g) when there is something new (default: from --def or the "
                         "save file, else off)" % AUTOSAVE_MIN_S)
    ap.add_argument("--save-dir", metavar="DIR", help="the default save directory: autosave, ctl save/load without "
                                                      "DIR and the read at start use it; made (owner only) if "
                                                      "missing; a relative DIR is taken from the current directory "
                                                      "(default: the agent directory, .aos/agent)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--load", metavar="DIR", help="at start, read the save in DIR (it must have one) instead of the "
                                                 "default save directory's")
    g.add_argument("--no-load", action="store_true", help="start with an empty conversation even if there is a save")
    ap.add_argument("--shell-timeout", type=positive, default=60, help="seconds a shell command may run (default 60)")
    ap.add_argument("--output-cap", type=int, default=65536, help="bytes kept per tool output stream (default 65536)")
    a = ap.parse_args(argv)
    if sys.version_info < (3, 11):
        sys.stderr.write("agentd: error: needs Python 3.11 or newer (this is %d.%d)\n" % sys.version_info[:2])
        return 1
    # Until serve() takes over the signals: during setup a signal aborts it (setup cleans up after itself);
    # between setup and serving it is remembered and serve() starts the shutdown at once.
    phase = {"setup": True, "signal": None}

    def early(sig, frame):
        if phase["signal"] is None:
            phase["signal"] = signal.Signals(sig).name
            if phase["setup"]:
                raise Interrupted(phase["signal"])
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, early)
    agent = None
    try:
        key = take_api_key()                     # also with --brain echo: the shell tool never sees it
        system = None
        if a.system:
            try:                                     # a regular file, at most MAX_DEF: a FIFO does not hang the
                system = read_small(a.system, "--system").decode("utf-8")   # start (review 4, L9)
            except UnicodeDecodeError:
                raise SetupError("--system %s is not UTF-8 text" % a.system)
            if not system.strip():                   # (review 3, L7) not silently an empty system prompt
                raise SetupError("--system %s is empty; give a file with the system prompt, or leave --system out "
                                 "for the default one" % a.system)
        definition = read_definition(a.definition, os.getcwd()) if a.definition else None
        agent = Agent(a.dir, None, system, a.name, a.shell_timeout, a.output_cap, a.autosave,
                      save_dir=a.save_dir, load=False if a.no_load else a.load, definition=definition,
                      agent_dir=a.agent_dir, model=a.model, llm_url=a.llm_url, make_brain=brain_maker(a),
                      ask_user=ask_terminal if os.isatty(0) and os.isatty(2) else None, api_key=key)
        agent.life.early = phase
        agent.setup()
        phase["setup"] = False
    except (SetupError, OSError, UnicodeError, Interrupted) as e:
        if agent is not None and agent.running_fd is not None:   # the signal came just after setup finished
            agent.abandon()
        try:
            if isinstance(e, Interrupted):
                sys.stderr.write("agentd: stopped by %s while starting; nothing left running\n" % e)
            else:
                sys.stderr.write("agentd: error: %s\n" % e)
        except Exception:
            pass
        return 1
    asyncio.run(agent.serve())
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):   # stopped already; a late signal changes nothing
        signal.signal(sig, signal.SIG_IGN)
    log("stopped")
    return 0
