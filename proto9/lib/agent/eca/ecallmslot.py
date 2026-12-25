# ecallmslot.py: eca-llm's side of the eca kernel -- aos-eca-run put in front of the CLI it starts, and that program's refusal told apart from the CLI's own exit.
# "eca-run" in aos-spec/agent/eca/kernel/impl/run: with
# an eca kernel in the llm line (eca-llm --eca-kernel K, put in `kernel` by eca-llm), a CLI of a turn without the screen starts as `aos-eca-run <cli> -- <argv>`, which holds
# a slot of that kernel while the CLI runs (waiting in its line first, inside the llm time limit as it is: a cancel
# or the limit ends the whole tree, and the slot comes back with eca-run's connection); without it eca-run
# takes no slot and only gives the CLI its memory limit. eca-run's own refusal before the CLI starts (75: the kernel said not now; 125:
# unreachable for 30 s, blocked, dropped) is its exit code with one stderr line "eca-run: ..." and nothing else: a
# CLI that ran and exited 75 or 125 by itself is never taken for it.
import shutil
import sys

import aos_path
from ecakbase import MEM_KILLED, RUN_FAILED, RUN_NOT_NOW

RUN = aos_path.prog('eca-run')      # lib/agent/eca/kernel/eca-run (bin/aos-eca-run)
MARK = 'eca-run: '                 # how each line eca-run says itself begins
MEM = MARK + MEM_KILLED            # the one it says last when the CLI was killed for memory
kernel = ''                        # K, the eca kernel's root from eca-llm's own --eca-kernel; set once by eca-llm (one process per call)


def wrap(cli, cmd):
    """cmd, the CLI's argv, as it is started: behind aos-eca-run, with --eca-kernel K when the llm line names an eca kernel;
    without one it asks nobody and only holds the CLI to its memory limit (a systemd scope, so on Linux only)."""
    return [RUN, '--eca-kernel', kernel, cli, '--'] + list(cmd) if kernel else limited(cli, cmd, 'turn')


def limited(cli, cmd, how):
    """cmd behind aos-eca-run without an eca kernel; as it is where there is no systemd to make a scope (not Linux), and
    when the CLI is not there (the caller says so itself)."""
    return [RUN, '--how', how, cli, '--'] + list(cmd) if sys.platform == 'linux' and shutil.which(cmd[0]) else list(cmd)


def refused(rc, err):
    """A run of wrap(..) that ended with rc and stderr err -> 'no eca slot: <eca-run's reason>' when eca-run itself
    refused (the CLI never started), else None."""
    lines = [x for x in (err or '').splitlines() if x.strip()]
    if kernel and rc in (RUN_NOT_NOW, RUN_FAILED) and len(lines) == 1 and lines[0].startswith(MARK):
        return 'no eca slot: ' + lines[0][len(MARK):].strip()
    return None
