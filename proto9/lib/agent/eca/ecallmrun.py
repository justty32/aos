# ecallmrun.py: where eca-llm starts a CLI process for a turn without the screen (spawn, the one place), a run to its end, and the tail of its output.
# agy is the exception: its ACP server is started by ecaagy.py.
import subprocess

TAIL = 8               # lines of the CLI's own output kept in a failure


def spawn(cmd, env):
    """Start the CLI of a turn without the screen: cmd (its argv) with env, stdin, stdout and stderr piped to us."""
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)


def run(cmd, data, env):
    """One CLI run to its end, data (bytes) on its stdin -> (exit code, stdout, stderr) as text. OSError: not started."""
    with spawn(cmd, env) as p:
        out, err = p.communicate(data)
    return p.returncode, out.decode('utf-8', 'replace'), err.decode('utf-8', 'replace')


def tail(text):
    """The last TAIL non-empty lines of a CLI's output, on one line (for a failure's reason)."""
    lines = [x for x in text.strip().splitlines() if x.strip()]
    return ' | '.join(lines[-TAIL:])[:1500]
