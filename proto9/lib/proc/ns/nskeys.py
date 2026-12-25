# nskeys.py: the Linux kernel keyrings and a proc shut in -- an empty session keyring of its own, and the seccomp filter that refuses the key calls.
# "ipc: shared memory outside files" in aos-spec/proc/ns (main-detail). A key is reached by its number, and the user's own keyrings are listed in
# /proc/keys and can be linked into any session keyring of the same account, so a session keyring of its own hides only that of what starts the
# proc; nothing but refusing the calls keeps the user's from it. ns-run joins, nsbwrap.py hands the filter to bwrap.
import ctypes, errno, os, platform, struct

JOIN_SESSION = 1      # KEYCTL_JOIN_SESSION_KEYRING; no name: a new one nobody else can join
NEW = (217, 218, 219)      # add_key, request_key, keyctl in the numbering newer machines share
# platform.machine() -> [(the AUDIT_ARCH a call comes from, its numbers of the three)], the machine's own first, then its 32-bit one
ARCHES = {
    'x86_64': [(0xC000003E, (248, 249, 250)), (0x40000003, (286, 287, 288))],
    'aarch64': [(0xC00000B7, NEW), (0x40000028, (309, 310, 311))],
    'riscv64': [(0xC00000F3, NEW)],
}
X32 = 0x40000000      # set in the number of an x32 call, which comes from the AUDIT_ARCH of x86_64
LD, AND, JEQ, RET = 0x20, 0x54, 0x15, 0x06      # BPF: load a word of seccomp_data, and, jump if equal, return
ALLOW, ERRNO = 0x7FFF0000, 0x00050000


def join_new():
    """Give this process, and so all it starts, a new empty session keyring. -> '' or why not (English). A system without keyrings, or a box
    whose filter refuses the calls, has nothing to reach: ''."""
    arch = ARCHES.get(platform.machine())
    if not arch:
        return f'the keyring calls of this machine ({platform.machine()}) are not known'
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.syscall(ctypes.c_long(arch[0][1][2]), ctypes.c_long(JOIN_SESSION), None) >= 0:
        return ''
    e = ctypes.get_errno()
    return '' if e in (errno.ENOSYS, errno.EPERM) else os.strerror(e)


def filter_why():
    """'' when refusing() can be made here, else why (English)."""
    return '' if platform.machine() in ARCHES else f'no filter for the keyring calls on this machine ({platform.machine()})'


def refusing():
    """The seccomp program (bwrap --seccomp) that answers add_key, request_key and keyctl with ENOSYS, as a system without them does, and lets all
    else through."""
    op = lambda code, k, jt=0, jf=0: struct.pack('=HBBI', code, jt, jf, k)
    out = [op(LD, 4)]      # seccomp_data.arch
    for arch, calls in ARCHES[platform.machine()]:
        body = [op(LD, 0), op(AND, 0xFFFFFFFF ^ X32)]      # seccomp_data.nr
        body += [op(JEQ, n, len(calls) - i) for i, n in enumerate(calls)]      # to the refusal, over the rest and the ALLOW
        body += [op(RET, ALLOW), op(RET, ERRNO | errno.ENOSYS)]
        out += [op(JEQ, arch, 0, len(body))] + body
    return b''.join(out + [op(RET, ALLOW)])
