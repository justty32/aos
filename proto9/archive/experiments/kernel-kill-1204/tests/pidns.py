# tests/pidns.py: side effects of the pidns path -- nesting depth, what pids look like inside, remounting /proc, add across namespaces.
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                                           # noqa: E402,F403

NEST = r'''
import os, sys
def go(depth):
    uid, gid = os.getuid(), os.getgid()
    try:
        os.unshare(0x10000000 | 0x20000000)
        for f, t in (("setgroups", "deny"), ("uid_map", f"{uid} {uid} 1"), ("gid_map", f"{gid} {gid} 1")):
            open(f"/proc/self/{f}", "w").write(t)
    except OSError as e:
        print(depth, e.strerror); sys.stdout.flush(); os._exit(0)
    pid = os.fork()
    if pid == 0:
        go(depth + 1)
    os.waitpid(pid, 0); os._exit(0)
go(0)
'''


def nest_depth():
    r = run([sys.executable, "-c", NEST], timeout=30)
    return r.stdout.strip()


def inside_view():
    """what a proc started by a pidns kernel sees, and whether its .aos/proc still points at itself."""
    K = f"{T}/ns-view"
    start_kernel(K, "pidns", ns_root=True)
    script = ('echo "\\$\\$=$$ AOS_NAME_PID=$AOS_NAME_PID; /proc/\\$\\$ is $(cat /proc/$$/comm); '
              '\\$AOS_SELF/.aos/proc ($(readlink $AOS_SELF/.aos/proc)) is $(cat $AOS_SELF/.aos/proc/comm)"')
    r = run([f"{K}/exec", "bash", "-c", script])
    return K, r.stdout.strip()


def remount_view():
    """a /proc/<pid> link written outside, read inside a pidns that remounted /proc."""
    me = os.getpid()
    cmd = f'echo "outside pid {me} -> $(cat /proc/{me}/comm 2>/dev/null || echo missing); /proc/1 is $(cat /proc/1/comm)"'
    plain = run(["unshare", "--map-current-user", "--pid", "--fork", "bash", "-c", cmd]).stdout.strip()
    remount = run(["unshare", "--map-current-user", "--pid", "--fork", "--mount-proc", "bash", "-c", cmd]).stdout.strip()
    return plain, remount


def add_across(Kns):
    """outside proc -> add into the namespaced kernel; namespaced proc -> add into an outside kernel."""
    Kout = f"{T}/ns-outer"
    start_kernel(Kout, "none")
    outside = f"{T}/ns-outsideP"
    p = bg(["bash", "-c", f'mkdir -p {outside}/.aos; ln -s /proc/$$ {outside}/.aos/proc; exec sleep 1000'])
    wait_until(lambda: link_pid(outside) and alive_pid(link_pid(outside)))
    ctl(Kns, f"add o {outside}")
    wait_until(lambda: "add o" in klog(Kns))
    a = os.path.lexists(f"{Kns}/procs/o")
    q = bg([f"{Kns}/exec", "sleep", "1000"])
    wait_until(lambda: link_pid(f"{Kns}/procs/sleep"))
    ctl(Kout, f"add n {Kns}/procs/sleep")
    wait_until(lambda: "add n" in klog(Kout))
    b = os.path.lexists(f"{Kout}/procs/n")
    p.kill()
    p.wait()
    ctl(Kns, "kill sleep")
    q.wait(timeout=5)
    return a, b


def main():
    out = {}
    out["depth"] = nest_depth()
    print(f"  nesting user+pid namespaces without root: stopped at depth {out['depth']}")
    K, out["inside"] = inside_view()
    print(f"  inside a pidns kernel's proc: {out['inside']}")
    out["plain"], out["remount"] = remount_view()
    print(f"  pidns, /proc not remounted: {out['plain']}")
    print(f"  pidns, --mount-proc:        {out['remount']}")
    a, b = add_across(K)
    out["add"] = (a, b)
    print(f"  add an outside proc into the pidns kernel: {'accepted' if a else 'refused'}; "
          f"add a pidns proc into an outside kernel: {'accepted' if b else 'refused'}")
    return out


if __name__ == "__main__":
    try:
        main()
    finally:
        print(f"cleanup: {cleanup()} marked process(es) left after cleanup")
