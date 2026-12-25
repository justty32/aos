# kernadd.py: `kernel add <target>` ("add and rm" in aos-spec/proc/kernel): an object that takes requests comes under this kernel, as a link in kernel/procs/.
# A target given through a stand-in folder (a p9ft mount, say) is added by its real path (aos_real): the mount may go, the object stays.
import os

import aos_lib as L
import aos_real
from aos_req import find
from kernexec import shown


def c_add(k, rest, out):
    if len(rest) != 1:
        raise L.UsageError('usage: kernel add <target>')
    bad = L.path_check('kernel add', shown(rest[0]), 'this kernel only takes (absolute) unix paths')
    if bad:
        return k.fail(out, bad[1], bad[0])
    try:
        target = aos_real.real_of(rest[0])
    except aos_real.NoReal as x:
        return k.fail(out, f'cannot add {shown(rest[0])}: {shown(str(x))}')
    if not find(target):
        return k.fail(out, f'cannot add {shown(target)}: it takes no requests (no .sock, no .in/.out)')
    with k.lock:
        pid_ = k.new_id(os.path.basename(target.rstrip('/')))
        try:      # the link first: a proc is never listed without one
            os.symlink(target, os.path.join(k.pdir, pid_))
        except OSError as x:
            return k.fail(out, f'cannot add {shown(target)}: its link could not be made ({x.strerror or x})')
        k.procs[pid_] = {'kind': 'add', 'target': target, 'cwd': None, 'status': 'running', 'popen': None, 'done': None}
        try:
            k.save()
        except OSError as x:      # kept only if it is written down: nothing of it stays
            k.procs.pop(pid_)
            os.unlink(os.path.join(k.pdir, pid_))
            return k.fail(out, f'cannot add {shown(target)}: cannot write the registry ({x}); nothing was added')
    out.write(pid_ + '\n')
    return 0
