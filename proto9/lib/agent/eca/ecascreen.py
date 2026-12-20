# ecascreen: the eca screen's name, its own tmux server, the keys set on it, and attaching a terminal to it.
import hashlib
import os
import shutil
import subprocess


def screen_name(root):
    """The tmux session of the screen ("open" in aos-spec/agent/eca/main-screen) for the agent at root (ours: one per root, a name tmux takes, no dots or colons).
    It is also the name of the tmux server it runs on (tmux -L <name>: one server per screen, never the user's default
    server), so that server can be ended alone, nothing of the user's with it."""
    return 'aos-eca-' + hashlib.sha1(root.encode()).hexdigest()[:10]


def tmux_argv(root):
    """tmux on the screen's own server (tmux -L <screen name>; its socket is $TMUX_TMPDIR/tmux-<uid>/<name>)."""
    return ['tmux', '-L', screen_name(root)]


def attach_cmd(root):
    """What a person types to see the screen (printed by eca open, peek status, eca-llm's messages)."""
    n = screen_name(root)
    return f'tmux -L {n} attach -t {n}'


# set on the screen's own server when it opens: prefix Ctrl-] (Ctrl-] Ctrl-] sends one to
# the CLI), no Ctrl-b, and the detach keys on the status line; attach() below sets them again
SCREEN_KEYS = ('set-option', '-g', 'prefix', 'C-]', ';', 'set-option', '-g', 'prefix2', 'None', ';', 'unbind-key', 'C-b',
               ';', 'bind-key', 'C-]', 'send-prefix', ';', 'set-option', '-g', 'status-right', ' detach: Ctrl-] d ')


def attach(name):
    """Put the person's terminal on the screen NAME (session NAME on the server tmux -L NAME) and never return: the one
    piece "aos exec X eca open -a" uses ("open -a" in aos-spec/agent/eca). The prefix is set
    again (a screen opened before it was set at open); inside tmux ($TMUX set) it attaches nested, TMUX cleared for this
    one command. The exit code is tmux attach's (0 after a detach); 127 when tmux cannot be run."""
    subprocess.run(['tmux', '-L', name] + list(SCREEN_KEYS), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    env = dict(os.environ)
    nested = env.pop('TMUX', '') != ''
    print(f'attaching to {name}{", nested in your tmux" if nested else ""}; detach: Ctrl-] d', flush=True)
    try:
        os.execvpe('tmux', ['tmux', '-L', name, 'attach', '-t', '=' + name], env)
    except OSError as e:
        print(f'error: cannot run tmux: {e}', flush=True)
        os._exit(127)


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
