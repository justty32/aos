"""aos_blueprint_destroy: takes the procs and source folders a blueprint lists away again, and only those, only when they are the blueprint's and hold nothing else.

Per proc (last listed first, a holder's children before it): the one that is not there is 'not there'; one that is not
the blueprint's (kernel add, other target, cwd, env names, a log or ns) or is held by something the blueprint does not
list is kept and reported ('differs'); the rest is removed with 'kernel rm --kill'. Source folders are removed only
when no proc was kept and they are what the blueprint writes. Never touches <root> itself, sends no goal or mail.
Failures: check_destroy() returns why; destroy() raises aos_blueprint_run.Stop when a request fails (what was done stays).
"""
import os
import shutil

import aos_blueprint_src as bsrc
from aos_blueprint import root_of
from aos_blueprint_run import Stop, _differs, aos, kernel_ls, line, srcs_of


def check_destroy(bp, root, home, src_dir):
    """-> list of why (English) destroy cannot start: no bin/aos, the root kernel is silent, or the blueprint has src() and
    --src is missing or inside AOS_HOME (the folder itself may be missing). Looks at nothing else."""
    if not os.path.isfile(os.path.join(home, 'bin', 'aos')):
        return [f'AOS_HOME ({home}) has no bin/aos: not an install']
    out = []
    _, why = kernel_ls(home, root)
    if why:
        out.append(f'the root kernel does not answer; start it with aos-boot {root} ({why})')
    if srcs_of(bp):
        if not src_dir:
            out.append('the blueprint makes source folders of its own (src()); give the folder for them: --src <folder>')
        elif not os.path.isabs(src_dir):
            out.append(f'--src {src_dir}: give an absolute path')
        else:
            real, real_home = os.path.realpath(src_dir), os.path.realpath(home)
            if real == real_home or real.startswith(real_home + os.sep):
                out.append(f'--src {src_dir} is inside AOS_HOME, which a new install replaces; give a folder outside it')
    return out


def destroy(bp, root, home, src_dir, say):
    """Remove what the blueprint lists, then its source folders. say(line) prints one line.
    -> the number of things kept (0: everything listed is gone). Raises Stop; OSError or SrcError from a source folder."""
    kept = _level(bp.procs, (), root, home, src_dir, say)
    srcs = srcs_of(bp)
    if kept and srcs:
        say(f'differs {src_dir}: not looked at, a proc was kept')
    if kept:
        return kept
    for s in srcs:
        dest = bsrc.dest_of(s, src_dir)
        status, diff = bsrc.compare(s, home, src_dir)
        if status == bsrc.MISSING:
            say(f'not there rm -r {dest}')
        elif status == bsrc.SAME:
            shutil.rmtree(dest)
            say(f'done rm -r {dest}')
        else:
            say(f'differs {dest}')
            for d in diff:
                say(f'  {d}')
            kept += 1
    return kept


def _level(procs, proc_ids, root, home, src_dir, say):
    """The procs of one kernel, last first. -> how many were kept."""
    k = root_of(root, proc_ids)
    listed, why = kernel_ls(home, k)
    if why:
        raise Stop(f'stopped at {k}: {why}')
    kept = 0
    for proc_id, p in reversed(list(procs.items())):
        x, entry = root_of(root, proc_ids + (proc_id,)), listed.get(proc_id)
        rm = ['req', k, 'kernel', 'rm', '--kill', proc_id]
        if entry is None:
            if os.path.lexists(x):
                say(f'differs {x}: a folder the kernel does not list')
                kept += 1
            else:
                say(f'not there {line(rm)}')
            continue
        diffs = _not_ours(entry, p, home, src_dir)
        if diffs:
            for d in diffs:
                say(f'differs {x}: {d}')
            kept += 1
            continue
        running = entry['status'] not in ('stopped', 'sleeping')
        if running and p.procs:
            kept += _level(p.procs, proc_ids + (proc_id,), root, home, src_dir, say)
        held = _holds(x)
        if _caller_under(x):
            say(f'differs {x}: the caller runs under it')
        elif held and running:
            say(f"differs {x}: holds {', '.join(held)}")
        elif held:
            say(f'differs {x}: stopped with procs under it')
        else:
            rc, out = aos(home, rm)
            if rc != 0:
                raise Stop(f'stopped at {x}: {line(rm)} failed (exit {rc}): {out}')
            say(f'done {line(rm)}')
            continue
        kept += 1
    return kept


def _not_ours(entry, p, home, src_dir):
    """-> what makes the listed proc not the one the blueprint starts (kernel add, target, cwd, env names, a log or ns); empty when it is."""
    diffs, _ = _differs(entry, p, home, src_dir)
    for key in ('log', 'ns'):
        if entry.get(key):
            diffs.append(f'it was started with --{key} {entry[key]}; the blueprint starts none')
    return diffs


def _holds(x):
    """-> sorted names in <x>/kernel/procs: what the proc's own kernel still holds; none when it has no kernel."""
    try:
        return sorted(os.listdir(os.path.join(x, 'kernel', 'procs')))
    except OSError:
        return []


def _caller_under(x):
    """True when the process running this tool is x or runs under it: AOS_PROC_SELF (set by the kernel) or AOS_AGENT_SELF
    (set by an agent for what it runs, e.g. an eca's CLI) is x or a root under it."""
    x = os.path.realpath(x)
    for me in (os.environ.get('AOS_PROC_SELF'), os.environ.get('AOS_AGENT_SELF')):
        if me and (os.path.realpath(me) == x or os.path.realpath(me).startswith(x + os.sep)):
            return True
    return False
