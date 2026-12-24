# kernrename.py: `kernel rename <proc id> <new id>` (the branch rename of aos-spec/proc/kernel), all or nothing.
# An exec'd proc only when stopped or sleeping, nothing of it alive and no call on it in flight; an added one only has
# its link renamed. A journal (kernreg.py) lets a kernel cut off half-way finish or undo it when it starts again (with
# the registry off, no journal). Its --log is a name in its instance, so it moves along.
import json, os

import aos_lib as L
import kernexec
import kernold
import kernreg
import kernsrv

USAGE = 'usage: kernel rename <id> <new id>'


def rename(k, argv, out):
    """rename ("rename" in aos-spec/proc/kernel/rename) on kernel k. Success: exit 0, nothing printed. Any refusal: not 0, English, nothing changed."""
    if len(argv) != 2:
        raise L.UsageError(USAGE)
    i, new = argv
    with k.lock:      # one call at a time on the registry; exec, start, wake, kill and sleep mark what they work on
        e = k.procs.get(i)
        if not e:
            return k.fail(out, f'kernel rename: no proc "{i}"; nothing was changed')
        if kernexec.name_why(new):
            return k.fail(out, f'kernel rename: {json.dumps(new)} is not a name this kernel takes: {kernexec.name_why(new)}; '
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
        why = kernsrv.leave(k, e, old)
        if why:
            return k.fail(out, f'kernel rename: {why}; nothing was changed')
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
        staging = e.pop('staging', None)
        try:
            k.save()
        except OSError as x:      # the registry is not written: put the root back, so it is as before
            if staging is not None:
                e['staging'] = staging
            k.procs[i] = k.procs.pop(new)
            try:
                os.rename(to, old)
                kernreg.journal_done(k)
            except OSError:
                pass       # the journal stays: the next start finishes or undoes it from what is there
            if not os.path.lexists(old):      # it could not be put back: the marks follow the root
                kernsrv.moved(k, old, to)
            return k.fail(out, f'kernel rename: cannot write the registry ({x}); put back as it was')
        kernreg.journal_done(k)
        kernsrv.moved(k, old, to)
        if staging is not None and e.get('srv_local'):      # published now: its mark, if the old holder's went
            kernsrv.tell(k, e)
    k.log(f'{i} renamed {new}' + (' (an added one: its link only)' if e['kind'] == 'add' else ''))
    return 0
