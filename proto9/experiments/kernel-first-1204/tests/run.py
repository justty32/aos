#!/usr/bin/env python3
# tests/run.py：把 kernel 第一版規格第 1、3、7 節的情況逐項跑一遍（call 的分派、exec、kill、add、疊兩層、kernel 被 kill -9），再量幾個數字。
import os, sys, time
sys.dont_write_bytecode = True           # 不在 repo 裡留 __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *                        # noqa: E402,F403


def t_call():
    section("call 的分派（aos-call）")
    r = run([CALL, f"{SAMPLES}/agent", "x", "y z"])
    check("資料夾：跑 .aos/.meta/call，參數原樣，入口從 argv[0] 知道自己的資料夾",
          r.returncode == 0 and f"我是 {SAMPLES}/agent 的，參數：x y z" in r.stdout, r.stdout.strip())
    os.makedirs(f"{T}/tree/.aos/.meta")
    with open(f"{T}/tree/.aos/.meta/call", "w") as f:
        f.write('#!/bin/sh\necho "argv0=$0"; cat; exit 7\n')
    os.chmod(f"{T}/tree/.aos/.meta/call", 0o755)
    r = run([CALL, f"{T}/tree"], input="吃進去的\n")
    check("資料夾的入口是腳本：stdin 進、stdout 出、退出碼 7 原樣回來",
          r.returncode == 7 and r.stdout == f"argv0={T}/tree/.aos/.meta/call\n吃進去的\n", repr(r.stdout))
    os.makedirs(f"{T}/plain")
    check("沒有 .aos/.meta/call 的資料夾＝126", run([CALL, f"{T}/plain"]).returncode == 126)
    with open(f"{T}/noexec", "w") as f:
        f.write("echo 不該跑\n")
    check("不可執行的檔＝126", run([CALL, f"{T}/noexec"]).returncode == 126)
    os.chmod(f"{T}/noexec", 0o755)
    r = run([CALL, f"{T}/noexec"])
    check("可執行但沒有 #! 的文字檔＝126（不猜格式）", r.returncode == 126 and "不該跑" not in r.stdout)
    os.mkfifo(f"{T}/fifo")
    check("具名管道＝126（第一版不能 call）", run([CALL, f"{T}/fifo"]).returncode == 126)
    check("不存在＝127", run([CALL, f"{T}/nothing"]).returncode == 127)
    check("PATH 裡沒有的名字＝127", run([CALL, "no-such-cmd-xyz"]).returncode == 127)
    r = run([CALL, "sh", "-c", "echo $0 $1", "a", "b"])
    check("沒有斜線的名字照 PATH 找", r.returncode == 0 and r.stdout == "a b\n", r.stdout.strip())


def t_exec(R):
    section("exec、kill、自己結束")
    check("root 自己擺 .aos/proc，指著 kernel 自己", pid_of(R) == kernels[-1].pid and alive(R))
    check("擺出 exec、procs/、procs_ctl", all(os.path.lexists(f"{R}/{n}") for n in ("exec", "procs", "procs_ctl")))
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    cell = f"{R}/procs/good-proc"
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))         # good-proc 先寫 state、再開 ctl
    st = open(f"{cell}/state").read()
    check("exec 起的那隻在名冊有一格（真夾），.aos/proc 指著它、它自己擺了 ctl 與 state",
          roster(R) == ["good-proc"] and not os.path.islink(cell) and alive(cell)
          and os.path.exists(f"{cell}/ctl") and f"pid: {pid_of(cell)}" in st and "name: good-proc" in st)
    ctl(R, "kill good-proc")
    ms = wait_until(gone(cell))
    code = g.wait(timeout=5)
    check("kill 之後那格整個不見", ms is not None and roster(R) == [], f"{ms:.1f} ms" if ms else "")
    check("背景那次 call 拿到 137", code == 137, code)
    r = run([f"{R}/exec", "sh", "-c", "exit 3"])
    check("自己結束（退 3）：呼叫者拿到 3，名冊空了", r.returncode == 3 and roster(R) == [])
    g = bg([f"{R}/exec", f"{SAMPLES}/good-proc"])
    wait_until(lambda: os.path.exists(f"{cell}/ctl"))
    with open(f"{cell}/ctl", "w") as f:
        f.write("exit 4\n")
    check("客氣地叫它走（寫它自己的 ctl：exit 4）：拿到 4、格不見", g.wait(timeout=5) == 4 and roster(R) == [])
    r = run([f"{R}/exec", "cat"], input="經過 kernel 的 stdin\n")
    check("exec 起的那隻用的是呼叫者的 stdin／stdout", r.returncode == 0 and r.stdout == "經過 kernel 的 stdin\n")
    r = run([f"{R}/exec", "sh", "-c", 'echo "$AOS_NAME $AOS_SELF $([ "$AOS_NAME_PID" = $$ ] && echo pid對)"'])
    check("設好 AOS_NAME、AOS_SELF、AOS_NAME_PID", r.stdout == f"sh {R}/procs/sh pid對\n", r.stdout.strip())
    r1, r2 = run([f"{R}/exec", f"{T}/nothing"]), run([f"{R}/exec", f"{T}/plain"])
    check("經 exec 起不來：127／126 原樣回來，名冊沒留格", r1.returncode == 127 and r2.returncode == 126 and roster(R) == [])
    r = run([f"{R}/exec", "sh", "-c", f'{CALL} sh -c "ls {R}/procs"'])
    check("被起的那隻直接 call 出來的算它的一部分，名冊不多一格", r.stdout == "sh\n", r.stdout.strip())
    a, b = bg([f"{R}/exec", f"{SAMPLES}/agent"]), bg([f"{R}/exec", f"{SAMPLES}/agent"])
    wait_until(lambda: len(roster(R)) == 2)
    check("同一個目標起兩隻：名字撞了加號碼", roster(R) == ["agent", "agent-2"], roster(R))
    ctl(R, "kill agent")
    ctl(R, "kill agent-2")
    check("兩隻都收掉", a.wait(timeout=5) == 137 and b.wait(timeout=5) == 137 and wait_until(lambda: roster(R) == []) is not None)


def t_add(R):
    section("add")
    bob = bg([f"{SAMPLES}/self-placed", f"{T}/bobP"])
    wait_until(lambda: os.path.exists(f"{T}/bobP/state"))   # self-placed 先擺 .aos/proc、再寫 state
    ctl(R, f"add bob {T}/bobP")
    wait_until(lambda: os.path.lexists(f"{R}/procs/bob"))
    check("add bob：名冊放一個連結，走得到它自己的 state",
          os.readlink(f"{R}/procs/bob") == f"{T}/bobP" and open(f"{R}/procs/bob/state").read() == "stage: idle\n")
    os.makedirs(f"{T}/deadP/.aos")
    os.symlink("/proc/4194999", f"{T}/deadP/.aos/proc")
    eve = bg([f"{SAMPLES}/self-placed", f"{T}/eveP"])
    wait_until(lambda: alive(f"{T}/eveP"))
    for line in (f"add x {T}/plain", f"add y {T}/deadP", f"add bob {T}/eveP", "kill nobody"):
        ctl(R, line)
    wait_until(lambda: klog(R).count("kill nobody") == 1)
    log = klog(R)
    check("沒有 .aos/proc 的夾：拒絕", "add x：拒絕" in log and not os.path.lexists(f"{R}/procs/x"))
    check(".aos/proc 斷掉的夾：拒絕", "add y：拒絕" in log and not os.path.lexists(f"{R}/procs/y"))
    check("名字被活著的佔著：拒絕，原來那格不動", "add bob：拒絕" in log and os.readlink(f"{R}/procs/bob") == f"{T}/bobP")
    check("kill 不在的名字：沒事，kernel 照樣做事", "kill nobody：名冊上沒有" in log
          and run([f"{R}/exec", "true"]).returncode == 0)
    ctl(R, "kill bob")
    ms = wait_until(gone(f"{R}/procs/bob"))
    code = bob.wait(timeout=5)
    check("kill bob：連結不見，起它的人看到它被 SIGKILL", ms is not None and code == -9, f"{ms:.1f} ms" if ms else "")
    check("bob 自己的夾還在，.aos/proc 斷了", os.path.exists(f"{T}/bobP/state") and not alive(f"{T}/bobP"))
    check("kernel 拿不到 add 進來的結束碼（只有真正的父親拿得到）", "bob（PID" in klog(R) and "拿不到退出碼" in klog(R))
    carol = bg([f"{SAMPLES}/self-placed", f"{T}/carolP", "5", "0.6"])
    wait_until(lambda: alive(f"{T}/carolP"))
    ctl(R, f"add carol {T}/carolP")
    wait_until(lambda: os.path.lexists(f"{R}/procs/carol"))
    check("carol 進了名冊", "carol" in roster(R))
    code = carol.wait(timeout=5)
    ms = wait_until(gone(f"{R}/procs/carol"))
    check("add 進來的自己結束（退 5）：起它的人拿到 5，kernel 當場拿掉連結（pidfd）", code == 5 and ms is not None,
          f"結束後 {ms:.1f} ms" if ms is not None else "")
    eve.kill()                           # eve 沒進名冊，自己收掉
    eve.wait()


def t_nested(R):
    section("疊兩層 kernel")
    k1 = bg([f"{R}/exec", f"{SAMPLES}/k1"])
    K1 = f"{R}/procs/k1"
    wait_until(lambda: os.path.exists(f"{K1}/.exec.sock"))
    check("root 的 exec 起 k1（資料夾形式，入口連到 aos-kernel）：k1 在名冊，自己擺了 exec、procs、procs_ctl",
          roster(R) == ["k1"] and all(os.path.lexists(f"{K1}/{n}") for n in ("exec", "procs", "procs_ctl")))
    started = int(klog(R).split("起了 k1（PID ")[1].split("）")[0])
    check("k1 的 .aos/proc 是 root 擺的，k1 起來後沒改（就是 root 起的那支）", pid_of(K1) == started and alive(K1))
    os.symlink(f"{SAMPLES}/agent", f"{T}/alice")
    al = bg([f"{K1}/exec", f"{T}/alice"])
    cell = f"{K1}/procs/alice"
    wait_until(lambda: os.path.exists(f"{cell}/state"))
    check("procs/k1/procs/alice 走得到，裡面是 alice 自己擺的 state",
          open(f"{R}/procs/k1/procs/alice/state").read() == "name: alice\nstage: idle\n" and roster(R) == ["k1"])
    ctl(K1, "kill alice")
    check("對 k1 的 procs_ctl kill alice：格不見、呼叫者拿到 137",
          wait_until(gone(cell)) is not None and al.wait(timeout=5) == 137)
    ctl(R, "kill k1")
    check("對 root kill k1：k1 那格不見、呼叫者拿到 137",
          wait_until(gone(K1)) is not None and k1.wait(timeout=5) == 137 and roster(R) == [])


def t_kernel_dies():
    section("kernel 自己被 kill -9")
    K = f"{T}/K2"
    kp = start_kernel(K)
    g = bg([f"{K}/exec", f"{SAMPLES}/good-proc"])
    dave = bg([f"{SAMPLES}/self-placed", f"{T}/daveP"])
    wait_until(lambda: os.path.exists(f"{K}/procs/good-proc/ctl") and alive(f"{T}/daveP"))
    ctl(K, f"add dave {T}/daveP")
    wait_until(lambda: os.path.lexists(f"{K}/procs/dave"))
    kp.kill()
    kp.wait()
    check("等著的那次 exec 拿到 125（kernel 沒回退出碼就斷了）", g.wait(timeout=5) == 125)
    dave.kill()
    dave.wait()
    time.sleep(0.1)
    check("沒人清：名冊還列著兩格", roster(K) == ["dave", "good-proc"], roster(K))
    check("讀的人照 .aos/proc 判：good-proc 活著、dave 死了",
          alive(f"{K}/procs/good-proc") and not alive(f"{K}/procs/dave"))


def measure(R):
    section("量（各跑 20 次取中位數）")

    def med(argv):
        ts = []
        for _ in range(20):
            t0 = time.monotonic()
            run(argv)
            ts.append((time.monotonic() - t0) * 1000)
        return sorted(ts)[10]
    print(f"  直接跑 true：{med(['/bin/true']):.1f} ms；aos-call true：{med([CALL, 'true']):.1f} ms；"
          f"K/exec true：{med([f'{R}/exec', 'true']):.1f} ms")
    ms = []
    for _ in range(10):
        p = bg([f"{R}/exec", "sleep", "60"])
        wait_until(lambda: os.path.lexists(f"{R}/procs/sleep/.aos/proc"))
        t0 = time.monotonic()
        ctl(R, "kill sleep")
        wait_until(gone(f"{R}/procs/sleep"))
        ms.append((time.monotonic() - t0) * 1000)
        p.wait()
    print(f"  寫 kill 到那格不見：中位數 {sorted(ms)[5]:.1f} ms（最小 {min(ms):.1f}、最大 {max(ms):.1f}）")


try:
    R = f"{T}/R"
    t_call()
    start_kernel(R)
    t_exec(R)
    t_add(R)
    t_nested(R)
    t_kernel_dies()
    measure(R)
    check("最後 root 名冊是空的", roster(R) == [], roster(R))
finally:
    cleanup()
finish()
