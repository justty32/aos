# cli_proc.py - 非互動那條路起 CLI 行程用的底：子程式跟著父死（PDEATHSIG）、收掉整群行程與子孫（12-04 從 cli_print 拆出來）
import os, signal, subprocess, sys

STOP_GRACE_S = 2            # 收的時候 SIGTERM 之後等多久才 SIGKILL


def parent_death_term():
    """給 Popen 的 preexec_fn：子程式那側設 PR_SET_PDEATHSIG＝SIGTERM（11-10 坑-52），起它的執行緒一結束（這支被 kill -9、OOM）CLI 就收 TERM。
    設完 getppid 跟 fork 前記的不同＝父在設之前就死了，直接退。非 Linux、載不到 libc＝回 None（不設、不報錯）。
    PDEATHSIG 看的是 fork 的那條執行緒：cli_print 的 Popen 都在呼叫者的主執行緒起（Timer 執行緒只負責 kill）。"""
    if not sys.platform.startswith("linux"):
        return None
    try:
        import ctypes
        prctl = ctypes.CDLL(None, use_errno=True).prctl          # fork 前先找好，子程式那側只呼叫
    except (ImportError, OSError, AttributeError):
        return None
    parent = os.getpid()
    args = (ctypes.c_int(1), ctypes.c_ulong(signal.SIGTERM),       # 1＝PR_SET_PDEATHSIG
            ctypes.c_ulong(0), ctypes.c_ulong(0), ctypes.c_ulong(0))

    def preexec():
        prctl(*args)
        if os.getppid() != parent:
            os._exit(128 + signal.SIGTERM)
    return preexec


def _descendants(pid):
    """pid 底下所有子孫（讀 /proc/*/stat 的 ppid）；背景任務可能自己開了新的行程群組，所以除了群組也逐支收。"""
    kids = {}
    for name in os.listdir("/proc") if os.path.isdir("/proc") else []:
        if not name.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % name, encoding="utf-8", errors="replace") as f:
                text = f.read()
            ppid = int(text[text.rindex(")") + 2:].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        kids.setdefault(ppid, []).append(int(name))
    out, todo = [], [pid]
    while todo:
        for c in kids.get(todo.pop(), []):
            if c not in out:
                out.append(c)
                todo.append(c)
    return out


def stop_group(p):
    """收掉 claude 與它開的一切（背景 Bash 等）：它的行程群組（start_new_session 開的）加上逐支的子孫，先 SIGTERM，
    STOP_GRACE_S 秒後還在的 SIGKILL，最後 wait 收屍（不留殭屍）。本來就退了＝只收屍。"""
    if p.poll() is not None:
        return
    targets = _descendants(p.pid)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(p.pid, sig)
        except OSError:
            pass
        for pid in targets:
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        try:
            p.wait(timeout=STOP_GRACE_S)
            if sig == signal.SIGTERM and not any(os.path.exists("/proc/%d" % t) for t in targets):
                return
        except subprocess.TimeoutExpired:
            pass
    p.wait()
