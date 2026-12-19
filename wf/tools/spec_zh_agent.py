# Sends one page to the standing fsm agent spec-translator (spec-zh gen --via ROOT) and returns its answer.
"""Pages go one at a time (a lock): an agent gives one answer to all messages taken into one round, so pages never overlap.
Before the first page of a run: `agent system set` with spec_zh_system.md, so the agent follows the same rules as the
direct calls. Before each page: `agent history rm 1-`, so the page is seen alone (no earlier pages in the context; the
agent's automatic compact is only a safety net for someone talking to it by hand). The answer is the stdout of
`agent ask --queue -t T`. A stopped round (ask exit 3: llm failed, or still running at -t) is dropped with `ctl cancel`."""
import os
import subprocess
import threading

LOCK = threading.Lock()
SET = set()      # roots whose system text was set in this run


def req(root, words, stdin, timeout, failed):
    """-> the CompletedProcess of `aos req ROOT agent WORDS...`; raises failed(reason) when it cannot run."""
    aos = os.path.join(os.environ.get('AOS_HOME') or os.path.expanduser('~/aos/home'), 'bin', 'aos')
    try:
        return subprocess.run([aos, 'req', root, 'agent', *words], input=stdin, capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        raise failed(f'agent {words[0]}: timeout after {timeout} s') from None
    except OSError as e:
        raise failed(f'cannot run aos req: {e.strerror}') from e


def why(p):
    """-> the first 200 characters of what a failed call said."""
    return (p.stdout or p.stderr).strip()[:200]


def call(root, system, message, timeout, failed):
    """-> {'text', 'cost', 'in', 'cache', 'out'} for one page (cost 0, a subscription; tokens not known here)."""
    with LOCK:
        if root not in SET:
            p = req(root, ['system', 'set'], system, 60, failed)
            if p.returncode:
                raise failed(f'agent system set exit {p.returncode}: {why(p)}')
            SET.add(root)
        p = req(root, ['history', 'rm', '1-'], '', 60, failed)
        if p.returncode and 'outside 1-0' not in p.stdout:      # 1-0: the history is empty already
            raise failed(f'agent history rm exit {p.returncode}: {why(p)}')
        p = req(root, ['ask', '--queue', '-t', str(timeout)], message, timeout + 30, failed)
        if p.returncode == 3:
            req(root, ['ctl', 'cancel'], '', 60, failed)
        if p.returncode:
            raise failed(f'agent ask exit {p.returncode}: {why(p)}')
        return {'text': p.stdout, 'cost': 0.0, 'in': 0, 'cache': 0, 'out': 0}
