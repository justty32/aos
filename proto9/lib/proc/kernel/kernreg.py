# kernreg.py: the kernel's registry K/kernel/registry.json ("Where the list and state are stored" in aos-spec/proc/kernel).
# Written owner-only (0600) from the moment the file is made, since it keeps the --env values; read back when the
# kernel starts; a kernel rename cut off half-way (K/kernel/rename.json) finished or undone then. Off when
# K/kernel/conf.json says {"registry": "off"} (the branch registry): nothing read or written. A registry this kernel
# cannot read stops the kernel before it starts: Unreadable, the file left as it is.
import json, os, threading
from datetime import datetime, timedelta, timezone

from aos_path import HomeUnset, home_fold, home_unfold      # kept paths are written $AOS_HOME/<rest> ("Kept paths" in aos-spec/proc/portable)
import kernold

# left: processes of the run that ended were still alive on its root (nothing is started beside them, also after another cut)
# log: the --log name as given ("exec --log" in aos-spec/proc/kernel/log), null when none
KEPT = ('kind', 'target', 'cwd', 'status', 'log', 'since', 'exit', 'ran', 'by', 'clean', 'left', 'staging')
PATHS = ('target', 'cwd')      # the kept keys that are paths: written $AOS_HOME/<rest> when they are under it, read back
SET_KEYS = ('args', 'boot_behavior', 'end_behavior', 'grace_wait', 'gave_up')      # written only when there: what its program gets, the settings; gave_up: kernend.py
BOOTS = ('wake', 'stay', 'always')      # --boot-behavior: what happens to it when this kernel starts again; the first is the default
ENDS = ('stay', 'on-failure', 'always')      # --end-behavior: whether it is started again when it ends by itself (kernend.py); the first is the default
NS_KEYS = ('nsopt', 'ns')      # exec --ns files (kept with the proc); the list files of its last start (ls -j "ns")
JOURNAL = 'rename.json'      # K/kernel/rename.json: {"from": old id, "to": new id} while a kernel rename is under way
CONF = 'conf.json'           # K/kernel/conf.json: {"registry": "off"} turns the registry off ("Switch for saving the registry list" in aos-spec/proc/kernel/registry)


def stamp(e):
    now = datetime.now(timezone.utc)
    now = now.replace(microsecond=now.microsecond // 1000 * 1000)
    last = e.get('since')
    if isinstance(last, str):
        try:
            last = datetime.strptime(last, '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc)
        except ValueError:
            last = None
        if last is not None and now <= last:
            now = last + timedelta(milliseconds=1)
    e['since'] = now.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def registry_on(kdir):
    """The registry is on ("Switch for saving the registry list" in aos-spec/proc/kernel/registry) unless K/kernel/conf.json is a JSON object whose "registry" is "off". No file,
    no key, a file that cannot be read, or any other value: on. -> (on, a note for the kernel's log or '')."""
    p = os.path.join(kdir, CONF)
    try:
        with open(p, encoding='utf-8') as fh:
            d = json.load(fh)
    except FileNotFoundError:
        return True, ''
    except (OSError, ValueError) as x:
        return True, f'{p} cannot be read ({x}): the registry stays on'
    if not isinstance(d, dict) or 'registry' not in d:
        return True, ''
    v = d['registry']
    if v == 'off':
        return False, ''
    if v == 'on':
        return True, ''
    return True, f'{p}: "registry" is {json.dumps(v)}, not "on" or "off": the registry stays on'


class Unreadable(Exception):
    """The registry is there but this kernel cannot read it (English, never a value of --env): the kernel does not start
    and leaves the file as it is (`kernel` prints it as one "error: " line before its output goes to its log or
    /dev/null; a kernel under another kernel, or an agent that is a kernel, the same on the stdout its kernel joined)."""


KINDS = ('exec', 'add')
STATUSES = ('running', 'stopped', 'sleeping')


def entry_why(i, e):
    """-> '' when the registry's entry e (proc id i) is one this kernel can use, else why not (English; values of env are
    never repeated)."""
    if not i or '/' in i or i in ('.', '..') or '\0' in i:
        return f'{json.dumps(i)} is not a proc id (it names its root under kernel/procs/)'
    if not isinstance(e, dict):
        return f'proc {json.dumps(i)} is not a JSON object'
    for key in ('kind', 'target', 'cwd', 'status'):
        if key not in e:
            return f'proc {json.dumps(i)} has no "{key}"'
    if e['kind'] not in KINDS:
        return f'proc {json.dumps(i)}: "kind" is not "exec" or "add"'
    if e['status'] not in STATUSES:
        return f'proc {json.dumps(i)}: "status" is not "running", "stopped" or "sleeping"'
    if not isinstance(e['target'], str) or not e['target']:
        return f'proc {json.dumps(i)}: "target" is not a path'
    for key in ('cwd', 'log'):
        if e.get(key) is not None and not isinstance(e[key], str):
            return f'proc {json.dumps(i)}: "{key}" is neither a string nor null'
    env = e.get('env')
    if env is not None and not (isinstance(env, dict) and all(isinstance(k, str) and isinstance(v, str)
                                                             for k, v in env.items())):
        return f'proc {json.dumps(i)}: "env" is not an object of names and string values'
    for key in NS_KEYS:
        v = e.get(key)
        if key == 'ns' and isinstance(v, str):      # an older kernel's record of the list it used: still "shut in"
            continue
        if v is not None and not (isinstance(v, list) and all(isinstance(x, str) and x.startswith('/') for x in v)):
            return f'proc {json.dumps(i)}: "{key}" is not an array of absolute paths'
    args, wait = e.get('args'), e.get('grace_wait')
    if args is not None and not (isinstance(args, list) and all(isinstance(x, str) for x in args)):
        return f'proc {json.dumps(i)}: "args" is not an array of strings'
    if e.get('boot_behavior') is not None and e['boot_behavior'] not in BOOTS:
        return f'proc {json.dumps(i)}: "boot_behavior" is not one of {", ".join(BOOTS)}'
    if e.get('end_behavior') is not None and e['end_behavior'] not in ENDS:
        return f'proc {json.dumps(i)}: "end_behavior" is not one of {", ".join(ENDS)}'
    if e.get('gave_up') is not None and type(e['gave_up']) is not int:
        return f'proc {json.dumps(i)}: "gave_up" is not a whole number'
    if wait is not None and (not isinstance(wait, int) or isinstance(wait, bool) or wait < 0):
        return f'proc {json.dumps(i)}: "grace_wait" is not a whole number of seconds'
    if e.get('pid') is not None and (not isinstance(e['pid'], int) or isinstance(e['pid'], bool)):
        return f'proc {json.dumps(i)}: "pid" is neither a number nor null'
    for key in ('pid_start', 'boot_id'):
        if e.get(key) is not None and not isinstance(e[key], str):
            return f'proc {json.dumps(i)}: "{key}" is neither a string nor null'
    return ''


def read(kdir):
    """K/kernel/registry.json as a dict ({} when there is no file: a first start). -> the dict; Unreadable when it is
    there but cannot be read or is not a registry this kernel can use (entry_why)."""
    p = os.path.join(kdir, 'registry.json')
    try:
        with open(p, 'rb') as fh:
            b = fh.read()
    except FileNotFoundError:
        return {}
    except OSError as x:
        raise Unreadable(f'its registry {p} cannot be read ({x.strerror or x})')
    try:
        d = json.loads(b.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as x:
        raise Unreadable(f'its registry {p} is not JSON ({x})')
    if not isinstance(d, dict):
        raise Unreadable(f'its registry {p} is not a JSON object of procs')
    for i, e in d.items():
        why = entry_why(i, e)
        if why:
            raise Unreadable(f'its registry {p}: {why}')
    for i, e in d.items():
        try:
            for x in (x for x in PATHS if x in e):
                e[x] = home_unfold(e.get(x))
            for x in (x for x in NS_KEYS if isinstance(e.get(x), list)):      # list files are kept paths too
                e[x] = [home_unfold(f) for f in e[x]]
        except HomeUnset as u:
            raise Unreadable(f'its registry {p}: proc {json.dumps(i)}: {u}')
    return d


def check(kdir):
    """What the kernel reads first (before its output goes to its log): Unreadable when the registry is on and cannot be
    used; off, nothing read."""
    if registry_on(kdir)[0]:
        read(kdir)


def write_private(path, text):
    """Write text to path whole: a temp file beside it made 0600 at its creation (never readable by others, not even for
    a moment), then moved over it. The temp file name is shared: call it under the kernel's lock."""
    tmp = path + '.tmp'
    try:
        os.unlink(tmp)       # one left behind (made by an older kernel with another mode): O_EXCL makes it anew
    except FileNotFoundError:
        pass
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'w') as fh:
        fh.write(text)
    os.replace(tmp, path)


def save(k):
    """The registry of kernel k (under k.lock). Retain the pid, start time and boot id across saves, even after a kernel restart.
    The retained old pid, start time and boot id are private to the registry and not printed by ls.
    nsopt: its exec --ns files; ns: the list files its last start used; env: its --env."""
    if not k.registry_on:      # the switch is off: nothing written
        return
    with k.lock:
        d = {i: dict({x: home_fold(e.get(x)) if x in PATHS else e.get(x) for x in KEPT},
                     pid=e.get('pid'), pid_start=e.get('pid_start'), boot_id=e.get('boot_id'),
                     **{x: e[x] for x in SET_KEYS if e.get(x) is not None},
                     **{x: [home_fold(f) for f in e[x]] if isinstance(e[x], list) else e[x] for x in NS_KEYS if e.get(x)}, **({'env': e['env']} if e.get('env') else {}))
             for i, e in k.procs.items()}
        write_private(k.reg, json.dumps(d, indent=1))


def save_or_say(k, what):
    """save() after a proc started or ended, which stands whether it is written down or not ("When the registry list cannot be
    written" in aos-spec/proc/kernel/impl): a failure is a line in the log, never an exception. -> why it could not be written, or ''."""
    try:
        k.save()
    except OSError as x:
        k.log(f'{what}, but the registry cannot be written ({x}): it is out of date until the next write')
        return str(x)
    return ''


def load(k):
    """Read the registry back into k.procs, taking back identifiable live procs. A rename cut off half-way is finished or
    undone first (finish_rename), and the registry written again if that, or a proc found cut off, changed it. One it cannot read: Unreadable. Off: nothing read,
    the registry and a journal left there are neither read nor deleted."""
    if not k.registry_on:
        k.log(f'the registry is off ({os.path.join(k.dir, CONF)}): nothing read or written; the procs of a run before '
              f'are not known (their roots in {k.pdir} are left as they are)')
        found = kernold.procs_under(k.pdir, (os.getpid(),))
        if found:
            k.log(f'the registry is off: processes of procs of an earlier run are still alive under {k.pdir}: '
                  f'{kernold.left_text(found)}; they are neither taken back nor killed (their roots are left as they are)')
        return
    d = read(k.dir)      # Unreadable: the kernel does not start, the file is left as it is
    boot, slept = kernold.boot_id(), False
    for i, e in d.items():
        e = dict(e, popen=None, done=None)
        if boot is not None and isinstance(e.get('boot_id'), str) and e['boot_id'] != boot:
            e['pid'] = e['pid_start'] = e['boot_id'] = None
        if e['kind'] == 'exec' and e['status'] == 'running':     # we ended without putting it to sleep (cut off)
            pid, start = e.get('pid'), e.get('pid_start')
            proc = os.path.join(k.pdir, i)
            adopted = None
            if pid and isinstance(start, str) and boot is not None and e.get('boot_id') == boot:
                adopted = kernold.Adopted.take(pid, start, proc, 'AOS_PROC_SELF')
            if adopted is not None:
                e.update(popen=adopted, done=threading.Event(), root=proc)
                k.log(f'{i} was running when this kernel was cut off and is still alive (pid {pid}): taken back as running')
            else:
                e['status'], slept = 'sleeping', True       # "When the kernel stops and starts again" in aos-spec/proc/kernel: it starts again, with the sleeping ones
                k.log(f'{i} was running when this kernel was cut off: ' + ('it stays sleeping (--boot-behavior stay)' if e.get('boot_behavior') == 'stay'
                                                                           else 'it starts again with the sleeping ones'))
        k.procs[i] = e
    if finish_rename(k):
        save(k)
    elif slept:      # aos-mv and others read the file: it must not go on saying running (--boot-behavior stay: no wake writes it)
        try:
            save(k)
        except OSError as x:
            k.log(f'the registry cannot be written ({x}): it still says running for those now sleeping')


def finish_rename(k):
    """A rename ("rename" in aos-spec/proc/kernel/rename) the kernel did not finish (it died between the steps: journal, rename the root, registry,
    journal gone). Never both names, never neither: the root moved -> the registry follows it (finished); the root did not
    move -> nothing changed (undone). -> True when k.procs changed."""
    j = os.path.join(k.dir, JOURNAL)
    try:
        with open(j) as fh:
            m = json.load(fh)
        a, b = m['from'], m['to']
    except FileNotFoundError:
        return False
    except (OSError, ValueError, KeyError, TypeError) as x:
        k.log(f'{j} is not a journal this kernel can read ({x}); left as it is')
        return False
    pa, pb = (os.path.lexists(os.path.join(k.pdir, n)) for n in (a, b))
    changed = False
    if a in k.procs and b not in k.procs:
        if pb and not pa:
            k.procs[b] = k.procs.pop(a)
            k.procs[b].pop('staging', None)      # a rename publishes it, finished here or not
            changed = True
            k.log(f'rename {a} {b} was cut off after its root was moved: finished (the registry now says {b})')
        elif pa and not pb:
            k.log(f'rename {a} {b} was cut off before its root was moved: undone (it is still {a})')
        else:
            k.log(f'rename {a} {b} was cut off and both or neither of {a}, {b} are in {k.pdir}: left as it is (still {a})')
    os.unlink(j)
    return changed


def journal(k, a, b):
    if not k.registry_on:      # the switch is off: the rename is done in memory and on disk, no journal
        return
    write_private(os.path.join(k.dir, JOURNAL), json.dumps({'from': a, 'to': b}))


def journal_done(k):
    if not k.registry_on:
        return
    os.unlink(os.path.join(k.dir, JOURNAL))
