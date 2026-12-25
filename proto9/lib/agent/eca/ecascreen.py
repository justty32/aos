# ecascreen.py: every call the eca makes on its screen (tmux on unix) is here so another system replaces only this module ("One module holds what differs" in aos-spec/impl/py/os).
import hashlib
import json
import os
import shlex
import shutil
import signal
import stat
import subprocess
import time


def screen_name(root):
    """The tmux session of the screen ("open" in aos-spec/agent/eca/main-screen) for the agent at root (ours: one per root, a name tmux takes, no dots or colons).
    It is also the name of the tmux server it runs on (tmux -L <name>: one server per screen, never the user's default
    server), so that server can be ended alone, nothing of the user's with it."""
    return 'aos-eca-' + hashlib.sha1(root.encode()).hexdigest()[:10]


def tmux_argv(root):
    """tmux on the screen's own server (tmux -L <screen name>; its socket is $TMUX_TMPDIR/tmux-<uid>/<name>)."""
    return ['tmux', '-L', screen_name(root)]


def attach_cmd(root):
    """What a person types to see the screen (printed by eca open, peek status, eca-llm's messages). Through aos, not tmux:
    an agent shut in a namespace has its tmux socket in a /tmp of its own."""
    return f'aos call {shlex.quote(root)} eca open -a'


def screen_keys(key='C-]'):
    """The tmux words set on the screen's own server: prefix key (C-] unless the person at the screen chose another, "leave
    keys" in ecatty; twice sends one to the CLI), no Ctrl-b, and the detach keys on the status line."""
    return ('set-option', '-g', 'prefix', key, ';', 'set-option', '-g', 'prefix2', 'None', ';', 'unbind-key', 'C-b',
            ';', 'bind-key', key, 'send-prefix', ';', 'set-option', '-g', 'status-right', f' detach: Ctrl-{key[2:].upper()} d ')


SCREEN_KEYS = screen_keys()      # set when the screen opens; attach() and attach_on() below set them again


def attach(name, key='C-]'):
    """Put the person's terminal on the screen NAME (session NAME on the server tmux -L NAME) and never return: the one
    piece "aos exec X eca open -a" uses ("open -a" in aos-spec/agent/eca). The prefix is set
    again (a screen opened before it was set at open); inside tmux ($TMUX set) it attaches nested, TMUX cleared for this
    one command. The exit code is tmux attach's (0 after a detach); 127 when tmux cannot be run."""
    subprocess.run(['tmux', '-L', name] + list(screen_keys(key)), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    env = dict(os.environ)
    nested = env.pop('TMUX', '') != ''
    print(f'attaching to {name}{", nested in your tmux" if nested else ""}; detach: Ctrl-{key[2:].upper()} d', flush=True)
    try:
        os.execvpe('tmux', ['tmux', '-L', name, 'attach', '-t', '=' + name], env)
    except OSError as e:
        print(f'error: cannot run tmux: {e}', flush=True)
        os._exit(127)


def attach_on(root, fd, term, key='C-]'):
    """A tmux client on the screen, its terminal the pty end fd (-> Popen): what the request "eca tty" relays ("open -a" in aos-spec/agent/eca). The keys are set
    again, as attach() does; -u: UTF-8 whatever the agent's locale; a session of its own; TERM is the caller's (xterm-256color if not known here), TMUX is not passed on. No pty.fork: threads."""
    set_keys(root, key)
    name = screen_name(root)
    env = _cli_env()
    env.pop('TMUX', None)
    env['TERM'] = term
    try:
        if subprocess.run(['infocmp', term], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode != 0:
            env['TERM'] = 'xterm-256color'
    except (OSError, subprocess.TimeoutExpired):      # no infocmp: tmux says it itself
        pass
    return subprocess.Popen(['tmux', '-u', '-L', name, 'attach', '-t', '=' + name], stdin=fd, stdout=fd, stderr=fd, env=env, start_new_session=True)


def _cli_env():
    import ecalib
    return ecalib.cli_env()


def tmux(root, *argv, more_env=None):
    """tmux on the screen's own server (tmux_argv: tmux -L <screen name>, never the user's default server); the
    server it starts keeps no Claude Code session's names in its env (ecalib.FOREIGN_ENV). more_env: on top of it."""
    try:
        p = subprocess.run(tmux_argv(root) + list(argv), env=dict(_cli_env(), **(more_env or {})), stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def _quiet(root, *argv, timeout=20):
    """-> (exit code, stdout); 127 when tmux cannot be run or hangs."""
    try:
        p = subprocess.run(tmux_argv(root) + list(argv), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return 127, ''
    return p.returncode, p.stdout.decode('utf-8', 'replace')


def _pane(root):
    return '=' + screen_name(root) + ':'


def missing():
    """Return why the screen cannot be started (tmux missing, or no folder it can make its socket in), else an empty string."""
    if shutil.which('tmux') is None:
        return 'tmux is not on PATH'
    d = os.environ.get('TMUX_TMPDIR') or '/tmp'
    if not (os.path.isdir(d) and os.access(d, os.W_OK | os.X_OK)):
        return f'{d} is not a writable folder, so tmux cannot make its socket there'
    return ''


BUS = 'DBUS_SESSION_BUS_ADDRESS'
NO_BUS = 'unix:path=/dev/null/no-bus'      # nothing can be there: connecting fails at once


def start(root, name, cwd, env, cmd):
    """Start session name on the screen's own server, with cmd (one shell string, its first word a program) in its pane and the env pairs set on it; return (rc, tmux's output).
    Under a memory or cpu cap (aos_cgcap): a tmux built with systemd asks it for a scope of its own for every pane,
    outside the cap. The server started here gets a bus address that leads nowhere, so it cannot ask; the panes get the
    original value back (or none), the first one and those opened later; a value env itself names stays.
    tmux takes a last ";" of an argument as a separator of commands; written "\\;" it stays part of the value."""
    import aos_cgcap  # here, not at the top: ecalib (eca-llm, the hook) imports this module
    under_cap, bus = aos_cgcap.capped() is not None, _cli_env().get(BUS)
    given = any(k == BUS for k, _ in env)
    if under_cap and bus is not None and not given:
        env = list(env) + [(BUS, bus)]
    elif under_cap and not given:
        cmd = f'env -u {BUS} {cmd}'
    def word(w):
        return w[:-1] + '\\;' if w.endswith(';') else w
    rc, out = tmux(root, 'new-session', '-d', '-s', name, '-x', '200', '-y', '50', '-c', cwd, *[a for k, v in env for a in ('-e', word(f'{k}={v}'))], cmd,
                   more_env={BUS: NO_BUS} if under_cap else None)
    if under_cap and rc == 0:      # the server's own env stays as it is; this is what later panes get
        tmux(root, 'set-environment', '-g', *(['-u', BUS] if bus is None else [BUS, word(bus)]))
    return rc, out


LINE_OPT = '@aos-cli'      # a user option of the screen's server: the llm line it was opened with, gone when the screen is


def keep_line(root, words):
    """Keep words (the CLI and its flags, as peek prints them) on the screen's server; return (rc, output). A JSON list
    ends in "]", never in the ";" tmux would take as a separator; non-ASCII is not escaped, so it does not outgrow tmux's limit."""
    return tmux(root, 'set-option', '-g', LINE_OPT, json.dumps(words, ensure_ascii=False))


def kept_line(root):
    """-> the list keep_line stored, or None (tmux cannot say, nothing kept, not a list of strings)."""
    rc, out = _quiet(root, '-u', 'show-options', '-gqv', LINE_OPT, timeout=5)      # -u: else a C locale gets "_" for non-ASCII
    try:
        words = json.loads(out) if rc == 0 else None
    except (ValueError, RecursionError):
        return None
    return words if isinstance(words, list) and all(isinstance(w, str) for w in words) else None


def set_keys(root, key='C-]'):
    """Set the prefix (screen_keys) and the detach hint on the status line; return (rc, output)."""
    return tmux(root, *screen_keys(key))


def screen_open(root):
    """The screen is still there (tmux has that session), whether anyone is attached or not."""
    if not root or shutil.which('tmux') is None:
        return False
    try:
        p = subprocess.run(tmux_argv(root) + ['has-session', '-t', '=' + screen_name(root)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return p.returncode == 0


def up(root):
    """Check whether the agent's screen session is still there, using the CLI environment."""
    return tmux(root, 'has-session', '-t', '=' + screen_name(root))[0] == 0


def text(root, escapes, timeout=20):
    """The screen's visible text: with escapes (for the input box), or with wrapped lines joined (for the panel)."""
    return _quiet(root, 'capture-pane', '-p', '-e' if escapes else '-J', '-t', _pane(root), timeout=timeout)


def keys(root, *k, literal=False):
    """Send keys to the screen; return the exit code, or 127 when tmux cannot be run."""
    return _quiet(root, 'send-keys', '-t', _pane(root), *(['-l', '--'] if literal else []), *k)[0]


def escape(root):
    """Send one Escape to the screen and return the exit code; launch and timeout exceptions propagate."""
    p = subprocess.run(tmux_argv(root) + ['send-keys', '-t', screen_name(root), 'Escape'], env=_cli_env(),
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    return p.returncode


def gone(root):
    """True only when tmux itself says there is no screen session; a tmux that cannot be run (127) is not an answer."""
    return tmux(root, 'has-session', '-t', '=' + screen_name(root))[0] not in (0, 127)


def _session(root, what):
    """A time of the screen's session (tmux format name what) in seconds since the epoch, or None."""
    rc, out = _quiet(root, 'list-sessions', '-F', f'#{{session_name}} #{{{what}}}')
    for row in out.split('\n') if rc == 0 else []:
        w = row.split()
        if len(w) == 2 and w[0] == screen_name(root) and w[1].isdigit():
            return int(w[1])
    return None


def activity(root):
    """When a person last typed in, attached to or left the screen (send-keys do not move it), or None."""
    return _session(root, 'session_activity')


def created(root):
    """When the screen was opened, or None."""
    return _session(root, 'session_created')


def panes(root):
    """[(pid, start time)] of the processes in the screen's panes; [] when there are none or tmux cannot say."""
    import aos_lib as L  # here, not at the top: ecalib (eca-llm, the hook) imports this module
    rc, out = _quiet(root, 'list-panes', '-a', '-F', '#{pane_pid}')
    return [x for x in (L.proc_id(int(w)) for w in out.split() if w.isdigit()) if x] if rc == 0 else []


def note(root, text):
    """Put text on the left of the screen's status line ('' : tmux's own again)."""
    if text:
        tmux(root, 'set-option', '-g', 'status-left-length', '100', ';', 'set-option', '-g', 'status-left', text.replace('#', '##'))
    else:
        tmux(root, 'set-option', '-g', '-u', 'status-left', ';', 'set-option', '-g', '-u', 'status-left-length')


def drop_socket(root):
    """After the screen's tmux server was ended: its socket file ($TMUX_TMPDIR or /tmp, tmux-<uid>/<screen name>) when
    tmux left it there -- only a socket, ours, with no server answering on it. Nothing else is touched; an error is
    left as it is (the next eca open makes a new server all the same)."""
    p = os.path.join(os.environ.get('TMUX_TMPDIR') or '/tmp', f'tmux-{os.getuid()}', screen_name(root))
    try:
        st = os.lstat(p)
        if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
            return
        if tmux(root, 'list-sessions')[0] == 0:      # a server answers there again: not ours to take away
            return
        os.remove(p)
    except OSError:
        pass


def end_cli(panes, below, waits=(5.0, 3.0, 2.0)):
    """panes: [(pid, start time)] of the CLIs in the panes, taken when the server was listed, so a pid that ended and
    was given out again is never signalled. The CLI gets SIGHUP from tmux but may take seconds to end (Claude Code
    does): wait up to waits[0] s, then SIGTERM (waits[1] s), then SIGKILL with what is below it then (waits[2] s), so
    close returns with the CLI (and the aos-mcp it started) gone (ours). below ({pid: start time}) gets what was below
    the CLIs all along (looked at every 0.1 s while waiting): once a CLI ends, what it left running (a shell command in
    a session of its own) goes to init and can no longer be found below it."""
    import aos_lib as L  # here, not at the top: ecalib (eca-llm, the hook) imports this module
    def look():
        below.update(L.procs_below(*[x[0] for x in panes if L.proc_alive(x)]))
    for sig, wait in zip((None, signal.SIGTERM, signal.SIGKILL), waits):
        left = [x for x in panes if L.proc_alive(x)]
        if not left:
            return
        look()
        if sig == signal.SIGKILL:
            L.stop_kill(left)
        elif sig is not None:
            L.kill_procs(left, sig)
        end = time.time() + wait
        while time.time() < end and any(L.proc_alive(x) for x in left):
            time.sleep(0.1)
            look()


def close(root, waits=(5.0, 3.0, 2.0)):
    """Close the screen, the conversation kept (eca close, and the eca stopping): its tmux server ended whole (the
    server is the screen's own), then the CLI in it waited for (end_cli), then the socket file tmux left taken away
    (drop_socket). What the CLI had started and left running (a shell command in a session of its own) goes with
    it: what was below it while it ran down, stopped and looked at again (stop_kill: what those started meanwhile
    too). The server already gone (the CLI quit by itself just now): the same, without the error. (0, '') or (rc,
    what went wrong: the server is still there, or tmux could not be run to tell)."""
    import aos_lib as L  # here, not at the top: ecalib (eca-llm, the hook) imports this module
    rc, out = tmux(root, 'list-panes', '-a', '-F', '#{pane_pid}')
    panes = [x for x in (L.proc_id(int(w)) for w in out.split() if w.isdigit()) if x] if rc == 0 else []
    below = dict(L.procs_below(*[x[0] for x in panes]))     # looked up while the CLI is still their parent
    rc, msg = tmux(root, 'kill-server')
    # gone only when tmux itself says no server (list-sessions fails); 127 = tmux not run or no answer: not known
    if rc != 0 and tmux(root, 'list-sessions')[0] in (0, 127):
        return rc, f'tmux kill-server exited {rc}: {msg.strip()[:300]}'
    end_cli(panes, below, waits)
    L.stop_kill(below.items())
    drop_socket(root)
    return 0, ''
