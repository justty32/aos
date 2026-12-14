# kernrename.py: kernel rename <proc id> <new name> (kernel rule 37) -- the one way to rename a proc: an exec'd one only when stopped or sleeping, nothing of it alive and no call on it in flight; an added one only has its link renamed; all or nothing, a journal (kernreg.py) so a kernel cut off half-way finishes or undoes it when it starts again (with the registry off, kernel rule 39, no journal: a kernel started again knows neither name). Its --log is a name in its root, so it moves along (kernel rule 38).
import json, os

import aoslib as L
import kernold
import kernreg

USAGE = 'usage: kernel rename <id> <new id>'


def rename(k, argv, out):
    """kernel rule 37 on kernel k. Success: exit 0, nothing printed. Any refusal: not 0, English, nothing changed."""
    from kerncalls import NAME_OK      # here, not at the top: kerncalls imports this file
    if len(argv) != 2:
        raise L.UsageError(USAGE)
    i, new = argv
    with k.lock:      # one call at a time on the registry; exec, start, wake, kill and sleep mark what they work on
        e = k.procs.get(i)
        if not e:
            return k.fail(out, f'kernel rename: no proc "{i}"; nothing was changed')
        if not NAME_OK.fullmatch(new):
            return k.fail(out, f'kernel rename: {json.dumps(new)} is not a name this kernel takes (kernel rules 35, 37): ASCII '
                               'letters, digits, "_", "-" and "." only, not starting with "-" or ".", 1 to 64 of them; '
                               'nothing was changed')
        if new == i:
            return k.fail(out, f'kernel rename: "{i}" is its name already; nothing was changed')
        if new in k.procs:
            return k.fail(out, f'kernel rename: there is a proc "{new}" already; nothing was changed')
        old, to = os.path.join(k.pdir, i), os.path.join(k.pdir, new)
        if os.path.lexists(to):
            return k.fail(out, f'kernel rename: {to} is there already (not a proc of this kernel); nothing was changed')
        if e['kind'] == 'exec':
            if e.get('busy'):
                return k.fail(out, f'kernel rename: a call on {i} has not answered yet (exec, start, wake, kill or sleep): it '
                                   'counts as running; nothing was changed. Try again when it has answered')
            if e['status'] == 'running':
                return k.fail(out, f'kernel rename: {i} is running: stop it first ("kernel kill {i}" or "kernel sleep {i}"), '
                                   f'then rename, then "kernel start {new}" or "kernel wake {new}"; nothing was changed. (A '
                                   'running proc keeps its old root in AOS_PROC_SELF, its .sock and what it started: the '
                                   'kernel does not change those for it)')
            if os.path.islink(old) or not os.path.isdir(old):
                return k.fail(out, f'kernel rename: its root {old} is not a folder (a link, or missing); nothing was changed')
            alive = kernold.alive_under(old, e.get('pid'), 'AOS_PROC_SELF')
            if alive:
                return k.fail(out, f'kernel rename: something under {old} is still alive ({alive}): not renamed while it '
                                   'runs on the old root (it did not end cleanly, or a kernel there was cut off and what it '
                                   'started still runs); stop that first. Nothing was changed')
        try:
            kernreg.journal(k, i, new)
        except OSError as x:
            return k.fail(out, f'kernel rename: cannot write its journal ({x}); nothing was changed')
        try:
            os.rename(old, to)
        except OSError as x:
            kernreg.journal_done(k)
            return k.fail(out, f'kernel rename: cannot rename {old} to {to} ({x}); nothing was changed')
        k.procs[new] = k.procs.pop(i)
        try:
            k.save()
        except OSError as x:      # the registry is not written: put the root back, so it is as before
            k.procs[i] = k.procs.pop(new)
            try:
                os.rename(to, old)
                kernreg.journal_done(k)
            except OSError:
                pass       # the journal stays: the next start finishes or undoes it from what is there
            return k.fail(out, f'kernel rename: cannot write the registry ({x}); put back as it was')
        kernreg.journal_done(k)
    k.log(f'{i} renamed {new}' + (' (an added one: its link only)' if e['kind'] == 'add' else ''))
    return 0
