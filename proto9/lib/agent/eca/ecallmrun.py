# ecallmrun.py: where eca-llm starts a CLI process for a turn without the screen (spawn, the one place), a run to its end, and the tail of its output.
# agy is the exception: its ACP server is started by ecaagy.py. With an eca kernel in the llm line, behind aos-eca-run (ecallmslot).
import subprocess
import time

import aos_kill as K
import ecaclaudellm as CL
import ecainterject as I
import ecalib as E
import ecallmslot as SL

TAIL = 8               # lines of the CLI's own output kept in a failure
END_WAIT = 5.0         # seconds waited for what was ended to be gone (its eca kernel slot with it)


def end_staying(root, why):
    """"What cannot go in ends it" in aos-spec/agent/eca/background: the CLI on record and all below it are ended and waited
    for, one line in X/log says why and what ran. Nothing on record (or root ''): nothing done."""
    rec = I.record(root) if root else None
    if rec is None:
        return
    tops = [x for x in rec.values() if x and K.proc_alive(x)]
    if not tops:
        I.clear(root)
        return
    from agentkept import what_runs
    what = what_runs(I.background(root) or {'tasks': [], 'turn': False})
    procs = tops + K.procs_below(*[x[0] for x in tops])
    I.end(root)
    until = time.monotonic() + END_WAIT
    while any(K.proc_alive(x) for x in procs) and time.monotonic() < until:
        time.sleep(0.02)
    CL.log(root, f'a CLI that was still there was ended before this call: {why}; it ran: {what}')


def spawn(cmd, env, cli):
    """Start the CLI (cli: its kind) of a turn without the screen: cmd (its argv) with env, stdin, stdout and stderr piped
    to us; behind aos-eca-run when the llm line names an eca kernel (its refusal: ecallmslot.refused). A CLI still on record
    for this agent is ended first: never two on one conversation."""
    end_staying(env.get(E.SELF_ENV, ''), 'this call starts another CLI')
    return subprocess.Popen(SL.wrap(cli, cmd), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=env)


def run(cmd, data, env, cli):
    """One CLI run to its end, data (bytes) on its stdin -> (exit code, stdout, stderr) as text. OSError: not started."""
    with spawn(cmd, env, cli) as p:
        out, err = p.communicate(data)
    return p.returncode, out.decode('utf-8', 'replace'), err.decode('utf-8', 'replace')


def tail(text):
    """The last TAIL non-empty lines of a CLI's output, on one line (for a failure's reason)."""
    lines = [x for x in text.strip().splitlines() if x.strip()]
    return ' | '.join(lines[-TAIL:])[:1500]
