# kernset.py: `kernel set <id> ...` (the branch set of aos-spec/proc/kernel): change what a stopped or sleeping proc keeps; same id, same instance.
# Only the kernel's record of the proc changes, all or nothing. What it says counts from the next start, which checks it as
# any start does (--end-behavior: from its next end, so it alone may be set on a running one too). The record P/ns/list.json of a
# proc shut in is not touched here: it says how the last run was, and goes
# only when a start without a box has succeeded (kernns.record_unboxed).
import os

import aos_box
import aos_lib as L
import kernend
import kernenv
import kernexec
import kernns
import kernreg

USAGE = ("usage: kernel set <id> [--env NAME=VALUE|'']... [--log <name>|''] [--ns <list file>|'']... [--cwd <abs>|''] "
         "[--boot-behavior wake|stay|always] [--end-behavior stay|on-failure|always] [--grace-wait <seconds>|''] [-- <target> [<argument>...]]")
WHAT, NONE = 'kernel set', 'nothing was changed'


def parse(rest):
    """set's words -> (the proc id, the dict of what is given, '') or (None, None, (exit code, why)). "" takes a --log, --cwd,
    --grace-wait away: None in the dict; among several --env or --ns it takes away all before it. "env": (whether what the proc
    has goes first, the names given); "nsopt": the whole new list."""
    p = L.AP(WHAT, usage=USAGE[len('usage: '):], allow_abbrev=False)
    kernexec.setting_flags(p)
    p.add_argument('id')
    head, words = kernexec.split(p, rest)
    a = p.parse_args(head)
    gone = {}
    for flag, key in (('log', 'log'), ('cwd', 'cwd'), ('grace_wait', 'grace_wait')):
        if getattr(a, flag) == '':
            gone[key] = None
            setattr(a, flag, None)
    afresh = '' in (a.env or ())
    for flag in ('env', 'ns'):
        v = getattr(a, flag)
        if v and '' in v:
            setattr(a, flag, v[len(v) - v[::-1].index(''):])
    d, bad = kernexec.settings(a, words, WHAT, NONE)
    if d is None:
        return None, None, bad
    d.update(gone)
    if 'env' in d:
        d['env'] = (afresh, d['env'])
    if not d:
        p.error(f'nothing to set ({NONE})')
    return a.id, d, ''


def shut_note(i, e, lists):
    """What to say when the lists or the cwd of a proc that ran shut in were changed. lists: the list files its next start will use."""
    return (f'note: {i} last ran shut in. ' + ('From its next start its lists and cwd as they are now decide what it reaches'
                                               if lists else 'Nothing shuts it in from its next start') +
            ': it then runs with all it wrote while shut in (programs, hooks, settings). Until that start succeeds, those '
            'outside still treat it as shut in.\n')


def c_set(k, rest, out):
    """`set` on kernel k: 0 and at most a warning or a note on stdout; any refusal: not 0, English, nothing changed."""
    i, d, bad = parse(rest)
    if d is None:
        return k.fail(out, bad[1], bad[0])
    if 'target' in d:
        m, why = kernexec.exec_of(d['target'])
        if not m:
            return k.fail(out, f'{WHAT}: ' + kernexec.NOT_RUN.format(t=kernexec.shown(d['target'])) + f'{why}; {NONE}')
    said = kernenv.tilde_warning(d['env'][1], WHAT) if 'env' in d else ''
    with k.lock:      # a start takes the same lock: it sees all of this or none
        e = k.procs.get(i)
        if not e:
            return k.fail(out, f'{WHAT}: no proc "{i}"; {NONE}')
        if e['kind'] != 'exec':
            return k.fail(out, f'{WHAT}: {i} was added, not started by this kernel: it keeps no settings here; {NONE}')
        if set(d) != {'end_behavior'} and (e['status'] == 'running' or e.get('busy')):
            why = (f'{i} is running: stop it first ("kernel kill {i}" or "kernel sleep {i}")' if e['status'] == 'running' else
                   f'a call on {i} has not answered yet (exec, start, wake, kill or sleep): try again when it has')
            return k.fail(out, f'{WHAT}: {why}; {NONE}')
        before = dict(e)
        if 'env' in d:
            afresh, env = d.pop('env')
            d['env'] = {**({} if afresh else e.get('env') or {}), **env}
        for key, v in d.items():
            if key == 'cwd':      # always there; None: its instance
                e[key] = v
            elif v is None or v in ({}, []) or (key, v) in (('boot_behavior', 'wake'), ('end_behavior', 'stay')):
                e.pop(key, None)
            else:
                e[key] = v
        if d.get('end_behavior') == 'stay':
            e.pop('gave_up', None)
            if kernend.pending(e):      # it waits for a start that is no longer wanted
                e['status'] = 'stopped'
                kernreg.stamp(e)
        try:
            k.save()
        except OSError as x:
            e.clear()
            e.update(before)
            return k.fail(out, f'{WHAT}: cannot write the registry ({x}); {NONE}')
        if any(before.get(key) != e.get(key) for key in ('nsopt', 'cwd')) and aos_box.record_shuts(os.path.join(k.pdir, i)):
            said += shut_note(i, e, kernns.lists_of(k.dir, e.get('nsopt')))
    k.log(f'{i} set: {", ".join(sorted(d))}')
    out.write(said)
    return 0
