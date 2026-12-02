#!/usr/bin/env python3
"""test: end-to-end checks of the pack tool: four layer kinds run in a daemon-started proc, winners, .aos placement, read-only merge, --rw, cgroup limits, build-time --pack (one merge with the outer pack's layers, nested), a runtime nesting attempt, a child pack started inside a running pack proc (--inside, --in; its own /.aos/pack, the parent's at /.aos/parent), and a leftover check before and after."""

import errno
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import common as C  # noqa: E402

if os.environ.get("PK_TEST_PACK"):  # run these tests against another copy of the tool (e.g. the HEAD one, to see them fail)
    C.PACK = os.path.abspath(os.environ["PK_TEST_PACK"])
    C.pk = C.load_pack()
pk = C.pk
RESULTS = []
RECORD = {}


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, ("  -- " + str(detail)[:1500]) if detail and not ok else ""), flush=True)
    return ok


def build(out, *argv):
    r = C.sh([sys.executable, C.PACK, "build", "-o", out] + list(argv))
    if r.returncode:
        raise RuntimeError("build %s failed: %s %s" % (argv, r.stdout, r.stderr))
    return r.stdout


def load(out):
    return pk.load_pack(out)


class Ctx:
    n = 0

    def __init__(self, d, tmp):
        self.d, self.tmp = d, tmp

    def run(self, out, script, timeout=20, uid=None, on_alive=None, argv=None):
        Ctx.n += 1
        pj = load(out)
        if uid is not None:
            pj = dict(pj, uid=uid)
        argv = argv or ["/bin/sh", "-c", script]
        return pk.run_in(self.d, pj, argv, "t%d" % Ctx.n, tmp=self.tmp, timeout=timeout, on_alive=on_alive)


def tests(x, live, tmp):
    L = lambda n: os.path.join(C.LAYERS, n)  # noqa: E731
    P = lambda n: os.path.join(tmp, n)  # noqa: E731

    # --- interface check
    r = C.sh([C.PACK, "check", L("hello"), L("hider"), L("tools")])
    check("check: example layers pass", r.returncode == 0, r.stdout + r.stderr)
    r = C.sh([C.PACK, "check", L("bad")])
    check("check: layer without .aos/decl/aos/layer fails", r.returncode == 1 and "decl/aos/layer" in r.stdout,
          r.stdout)
    r = C.sh([C.PACK, "build", "-o", P("x"), L("hello"), live.mnt])
    check("build: live FUSE folder given positionally is refused with an --at hint",
          r.returncode == 2 and "--at" in r.stderr and "/live/fuse" in r.stderr, r.stderr)
    RECORD["positional_fuse_error"] = r.stderr.strip()

    # --- (1) plain folder
    build(P("plain"), "--base", "/", L("hello"))
    r = x.run(P("plain"), "hello; ls /usr/bin/python3")
    check("kind 1 plain folder: /usr/local/bin/hello runs and reads /etc/greeting",
          r["code"] == 0 and "greeting from hello" in r["out"] and "/usr/bin/python3" in r["out"], r)

    # --- conflict and winners
    out = build(P("conf"), "--base", "/", L("hello"), L("hello-alt"))
    check("winners: build prints who wins a deliberate conflict", "/etc/greeting: hello-alt wins over hello" in out, out)
    w = open(P("conf/.aos/pack/winners")).read()
    check("winners: written to the pack's aos/winners", "/etc/greeting hello-alt over hello" in w, w)
    r = x.run(P("conf"), "cat /etc/greeting; cat /.aos/pack/winners")
    check("winners: the later layer's file is the one seen", r["out"].startswith("greeting from hello-alt"), r)
    RECORD["winners_build_output"] = out.strip()

    # --- (2) folder with a hide list
    host_doc = len(os.listdir("/usr/share/doc")) if os.path.isdir("/usr/share/doc") else -1
    host_hn = open("/etc/hostname").read().strip() if os.path.exists("/etc/hostname") else ""
    build(P("hide"), "--base", "/", L("hello"), L("hider"))
    r = x.run(P("hide"), "printf 'hostname=[%s]\\n' \"$(cat /etc/hostname)\"; echo doc=$(ls -A /usr/share/doc | wc -l); "
              "cat /etc/hider-note; hello; touch /usr/share/doc/x 2>&1")
    check("kind 2 hide list: /etc/hostname empty, /usr/share/doc empty, rest of the merge there (host: %d doc entries, "
          "hostname %r)" % (host_doc, host_hn),
          "hostname=[]" in r["out"] and "doc=0" in r["out"] and "the hider layer was here" in r["out"]
          and "greeting from hello" in r["out"] and host_doc > 0, r)
    check("hide: the hidden folder is read-only too", "Read-only file system" in r["out"], r["out"])

    # --- .aos placement
    r = x.run(P("hide"), "ls -A /.aos; echo --; ls /.aos/layers; echo --; cat /.aos/layers/hider/hide; "
              "cat /.aos/layers/hello/decl/aos/description; ls /.aos/pack; ls -A /etc | grep -c '^.aos$'; ls -A / | grep -c '^.aos$'")
    parts = r["out"].split("--\n")
    check(".aos: / has only decl, layers and pack under /.aos (not mixed; T4: the declarations added 11-30, decl since 12-01)",
          parts[0].split() == ["decl", "layers", "pack"], r["out"])
    check(".aos: each layer's .aos at /.aos/layers/<name>",
          parts[1].split() == ["hello", "hider"] if len(parts) > 1 else False, r["out"])
    check(".aos: layer content readable there (hider/hide, hello/decl/aos/description)",
          "/usr/share/doc" in r["out"] and "hello layer: a hello command" in r["out"], r["out"])

    # --- read-only merge, --rw place
    work = P("work")
    os.mkdir(work)
    build(P("rw"), "--base", "/", L("hello"), "--rw", "/work=" + work)
    r = x.run(P("rw"), "touch /etc/x 2>&1; touch /usr/local/bin/x 2>&1; touch /newfile 2>&1; echo written > /work/f && "
              "echo rw-ok")
    check("read-only: writes into the merged view fail (EROFS)", r["out"].count("Read-only file system") == 3, r["out"])
    check("--rw: the writable place works and lands on the host folder",
          "rw-ok" in r["out"] and open(os.path.join(work, "f")).read() == "written\n", r["out"])

    # --- (3) FUSE folder via --at
    build(P("fuse"), "--base", "/", "--at", "/live/fuse=" + live.mnt)
    r = x.run(P("fuse"), "cat /live/fuse/counter; cat /live/fuse/counter; cat /live/fuse/hello; "
              "cat /.aos/layers/fusemnt/decl/aos/description")
    lines = r["out"].splitlines()
    check("kind 3 FUSE via --at (uid 0 proc): counter changes between two reads, .aos at /.aos/layers/fusemnt",
          len(lines) >= 4 and lines[0] != lines[1] and lines[0].startswith("count") and "fuse layer" in lines[3], r)
    r = x.run(P("fuse"), "id -u; cat /live/fuse/hello 2>&1", uid=1)
    RECORD["fuse_uid1"] = r["out"].strip()
    check("kind 3 FUSE via --at (uid 1 proc): Permission denied (no allow_other)", "Permission denied" in r["out"], r)

    # --- (4) live proc folder via --at
    build(P("live"), "--base", "/", "--at", "/live/proc=" + live.live)
    script = ("import socket,time\n"
              "a=open('/live/proc/status').read(); time.sleep(0.7); b=open('/live/proc/status').read()\n"
              "s=socket.socket(socket.AF_UNIX); s.connect('/live/proc/sock'); c=s.recv(200).decode()\n"
              "print(a.strip()); print(b.strip()); print(c.strip()); print(a!=b)\n")
    r = x.run(P("live"), None, argv=["/usr/bin/python3", "-c", script])
    check("kind 4 live proc via --at: status changes, the unix socket answers from inside",
          r["code"] == 0 and r["out"].strip().endswith("True") and "liveproc pid" in r["out"], r)
    r = x.run(P("live"), None, argv=["/usr/bin/python3", "-c", script], uid=1)
    RECORD["live_uid1"] = {"code": r["code"], "out": r["out"].strip(), "err": r["err"].strip()[-300:]}
    check("kind 4 live proc via --at (uid 1 proc) also works", r["code"] == 0 and "liveproc pid" in r["out"], r)

    # --- hide inside an --at place: keep the machine's /run, hide only /run/user/<uid> (what mini's mask covers)
    uid = os.getuid()
    rud = "/run/user/%d" % uid
    host_run = sorted(os.listdir("/run"))
    out = build(P("runhide"), "--base", "/", "--at", "/run=/run", "--hide", "/run/user/{uid}")
    script = ("echo run=$(ls -A /run | tr '\\n' ' '); echo user=$(ls -A %s | wc -l); touch %s/x 2>&1; "
              "test -e %s/bus && echo bus-there || echo bus-absent; "
              "python3 -c \"import socket; s=socket.socket(socket.AF_UNIX)\ntry:\n s.connect('%s/bus'); print('bus-connected')\n"
              "except OSError as e: print('bus-refused', e.strerror)\"; grep -c ' %s ' /proc/self/mountinfo"
              % (rud, rud, rud, rud, rud))
    r = x.run(P("runhide"), script)
    o = r["out"]
    inside_run = (re.search(r"^run=(.*)$", o, re.M) or [None, ""])[1].split()
    RECORD["run_hide"] = {"build": out.strip(), "out": o.strip(), "host_run": len(host_run), "inside_run": len(inside_run),
                          "hidden": open(P("runhide/.aos/pack/hidden")).read().strip()}
    check("--hide /run/user/{uid} with --at /run=/run: build looks it up in /run and hides it (empty-dir, after the bind)",
          "%s empty-dir --hide (--at /run)" % rud in out
          and [e["dst"] for e in load(P("runhide"))["ns"]].index(rud) >
          [e["dst"] for e in load(P("runhide"))["ns"]].index("/run"), out)
    check("--hide in /run: /run is there with the machine's entries (%d on the host)" % len(host_run),
          "user" in inside_run and len(set(inside_run) & set(host_run)) >= len(host_run) - 2, (host_run, inside_run))
    check("--hide in /run: %s is empty and read-only, the session bus socket %s/bus is not reachable" % (rud, rud),
          "user=0" in o and "Read-only file system" in o and "bus-absent" in o and "bus-refused" in o
          and "bus-connected" not in o and os.path.exists(rud + "/bus"), r)
    out = build(P("runhide2"), L("tools"), "--pack", P("runhide"))
    bj = json.load(open(P("runhide2/.aos/pack/build.json")))
    check("--hide carries over with --pack (recorded in build.json, hidden again in the inner pack)",
          "%s empty-dir --hide (--at /run)" % rud in out and bj.get("hide") == [{"path": "/run/user/{uid}",
                                                                                   "from": P("runhide")}], (out, bj))

    # --- cgroup limits
    build(P("cg"), "--base", "/", L("hello"), "--cpu", "20%", "--mem", "128M", "--pids", "16", "--cg", "memory.high=100M")
    seen = {}
    cgfiles = ("cpu.max", "memory.max", "memory.swap.max", "pids.max", "memory.high")

    def peek(d, name):
        cg = os.path.join(d.dir, "procs", name, "cgroup")
        for f in cgfiles:
            try:
                seen[f] = open(os.path.join(cg, f)).read().strip()
            except OSError as e:
                seen[f] = "error " + e.strerror
        seen["proc_self_cgroup"] = None
        return seen

    r = x.run(P("cg"), "cat /proc/self/cgroup; sleep 0.3; cd /.aos/pack/limits && for f in * cgroup/*; do "
              "[ -f $f ] && echo \"limit $f=$(cat $f)\"; done", on_alive=peek)
    RECORD["cgroup_files"] = dict(seen, inside=r["out"].strip())
    check("cgroup: limits in the proc's cgroup files (via procs/<name>/cgroup)",
          seen.get("cpu.max") == "20000 100000" and seen.get("memory.max") == str(128 << 20)
          and seen.get("pids.max") == "16" and seen.get("memory.swap.max") == "0"
          and seen.get("memory.high") == str(100 << 20), seen)
    lim = dict(re.findall(r"^limit (\S+?)=(.*)$", r["out"], re.M))
    RECORD["limits_inside"] = lim
    check("limits: /.aos/pack/limits/cgroup/<file> inside match the cgroup files the daemon applied "
          "(memory.high given as 100M, read back in bytes)",
          all(lim.get("cgroup/" + f) == seen.get(f) for f in cgfiles if f != "memory.high")
          and pk.parse_size(lim.get("cgroup/memory.high", "x0")) == int(seen.get("memory.high", "-1"))
          and sorted(k for k in lim if k.startswith("cgroup/")) == sorted("cgroup/" + f for f in cgfiles), (lim, seen))
    check("limits: human forms and the rest (cpu 20%, mem 128M, pids 16, net none, tmp 64m, no uid file)",
          lim.get("cpu") == "20%" and lim.get("mem") == "128M" and lim.get("pids") == "16" and lim.get("net") == "none"
          and lim.get("tmp") == "64m" and "uid" not in lim, lim)
    build(P("lim2"), L("hello"), "--uid", "1", "--net", "host", "--cg", "cpu.max=max 100000")
    ld = P("lim2/.aos/pack/limits")
    files = sorted(os.path.relpath(os.path.join(dp, f), ld) for dp, _, fs in os.walk(ld) for f in fs)
    vals = {f: open(os.path.join(ld, f)).read() for f in files}
    RECORD["limits_uid_net"] = vals
    check("limits: --uid 1 --net host --cg cpu.max=max -> uid 1, net host, cpu max; unset mem/pids absent",
          vals == {"cgroup/cpu.max": "max 100000\n", "cpu": "max\n", "net": "host\n", "tmp": "64m\n", "uid": "1\n"}, vals)
    # --net proc:NAME（11-29 第 4 題甲）：pack.json 寫 {"proc": NAME}；合併 none > proc:X > host；兩個不同的網路 proc 拒
    build(P("np1"), L("hello"), "--net", "proc:netk")
    npj = load(P("np1"))
    lnet = open(P("np1/.aos/pack/limits/net")).read()
    check("net proc: --net proc:netk -> pack.json net {\"proc\": \"netk\"}, limits/net proc:netk",
          npj.get("net") == {"proc": "netk"} and lnet == "proc:netk\n", (npj.get("net"), lnet))
    build(P("np2"), "--pack", P("np1"), "--net", "host")
    build(P("np3"), "--pack", P("np1"), "--net", "none")
    check("net proc: merge: outer proc:netk + --net host keeps proc:netk; + --net none gives none",
          load(P("np2")).get("net") == {"proc": "netk"} and load(P("np3")).get("net") == "none",
          (load(P("np2")).get("net"), load(P("np3")).get("net")))
    rr = C.sh([sys.executable, C.PACK, "build", "-o", P("np4"), "--pack", P("np1"), "--net", "proc:other"])
    rb = C.sh([sys.executable, C.PACK, "build", "-o", P("np5"), L("hello"), "--net", "proc:"])
    check("net proc: two different net procs refused; --net proc: (no name) refused",
          rr.returncode != 0 and "two different net procs" in rr.stderr and rb.returncode == 2, (rr.stderr[-300:], rb.stderr[-300:]))
    forker = ("import os,time\nkids=[]\nfail=None\nfor i in range(40):\n"
              "    try:\n        pid=os.fork()\n    except OSError as e:\n        fail=e.strerror; break\n"
              "    if pid==0:\n        time.sleep(1); os._exit(0)\n    kids.append(pid)\n"
              "print('forked', len(kids), 'then', fail)\nfor k in kids: os.waitpid(k,0)\n")
    r = x.run(P("cg"), None, argv=["/usr/bin/python3", "-c", forker])
    m = re.search(r"forked (\d+)", r["out"])
    RECORD["pids_effect"] = r["out"].strip()
    check("cgroup: pids.max 16 really stops forks (fewer than 40 children)",
          m is not None and int(m.group(1)) < 16, r)
    r = x.run(P("cg"), None, argv=["/usr/bin/python3", "-c", "b=bytearray(400<<20); print('allocated')"])
    RECORD["mem_effect"] = {"exit": r["exit"], "out": r["out"].strip()}
    check("cgroup: memory.max 128M stops a 400 MB allocation (killed or MemoryError)",
          "allocated" not in r["out"], r)

    # --- build-time pack-in-pack: the outer pack's recorded layers and ours go through one merge
    build(P("outer"), "--base", "/", L("hello"), L("hider"), "--mem", "512M", "--cpu", "50%", "--pids", "64",
          "--at", "/live/proc=" + live.live, "--env", "WHO=outer", "--env", "KEEP=outer")
    out = build(P("inner"), L("tools"), L("inner-etc"), "--pack", P("outer"), "--mem", "1G", "--cpu", "20%",
                "--cg", "memory.high=300M", "--env", "WHO=inner")
    pj = load(P("inner"))
    cg = pj.get("locks", {}).get("cgroup", {})
    RECORD["pack_in_pack_build"] = {"output": out.strip(), "cgroup": cg, "entries": len(pj["ns"]),
                                    "layers": open(P("inner/.aos/pack/layers")).read().splitlines()}
    check("--pack: cgroup takes the minimum (memory.max 512M from outer, cpu.max 20% from inner, pids 64)",
          cg.get("memory.max") == str(512 << 20) and cg.get("cpu.max") == "20000 100000" and cg.get("pids.max") == "64"
          and cg.get("memory.high") == "300M", cg)
    check("--pack: build prints the cross-pack winner (/etc/greeting: inner-etc wins over hello) and writes it",
          "/etc/greeting: inner-etc wins over hello" in out
          and "/etc/greeting inner-etc over hello" in open(P("inner/.aos/pack/winners")).read(), out)
    etc = [e for e in pj["ns"] if e["dst"] == "/etc"]
    check("--pack: one /etc overlay with outer and inner lowers (inner-etc, hider, hello, host)",
          len(etc) == 1 and etc[0]["type"] == "overlay"
          and [os.path.basename(os.path.dirname(p)) for p in etc[0]["lower"][:3]] == ["inner-etc", "hider", "hello"]
          and etc[0]["lower"][3] == "/etc", etc)
    r = x.run(P("inner"), "/aostools/bin/hi; hello; cat /etc/hider-note /etc/inner-note; "
              "printf 'hostname=[%s]\\n' \"$(cat /etc/hostname)\"; echo doc=$(ls -A /usr/share/doc | wc -l); "
              "echo env=$WHO,$KEEP; ls /.aos; echo --; ls /.aos/layers; echo --; echo live=$(head -c 5 /live/proc/status); "
              "cd /.aos/pack/limits; echo lim=$(cat mem cpu pids cgroup/memory.max cgroup/memory.high | tr '\\n' ,)")
    RECORD["pack_in_pack_run"] = r["out"].strip()
    o = r["out"]
    check("--pack: /.aos/pack/limits has the merged values (mem 512M, cpu 20%, pids 64, memory.high 300M)",
          "lim=512M,20%%,64,%d,300M," % (512 << 20) in o, o)
    check("--pack: outer /etc files and inner /etc file both seen (hider-note, inner-note)",
          "the hider layer was here" in o and "the inner-etc layer was here" in o, r)
    check("--pack: /etc/greeting comes from the inner layer (hello prints inner-etc's greeting)",
          "hello from the hello layer: greeting from inner-etc" in o, r)
    check("--pack: the outer pack's hides stay (/etc/hostname empty, /usr/share/doc empty)",
          "hostname=[]" in o and "doc=0" in o, r)
    check("--pack: inner layer with a new top folder works too (/aostools/bin/hi)", "hi from the tools layer" in o, r)
    check("--pack: the outer pack's --at live folder carries over (/live/proc/status)", "live=tick" in o, r)
    check("--pack: env per key, inner over outer (WHO=inner, KEEP=outer)", "env=inner,outer" in o, r)
    parts = o.split("--\n")
    check("--pack: /.aos has only decl, layers and pack; /.aos/layers lists outer and inner layers (no /.aos/outer)",
          len(parts) >= 3 and parts[0].split()[-3:] == ["decl", "layers", "pack"]
          and parts[1].split() == ["hello", "hider", "inner-etc", "liveproc", "tools"], o)
    # nested: C (base + hello) <- B (hider) <- A (inner-etc): A flattens all of them
    build(P("nc"), "--base", "/", L("hello"), "--pids", "32")
    build(P("nb"), L("hider"), "--pack", P("nc"))
    out = build(P("na"), L("inner-etc"), "--pack", P("nb"))
    lay = [l.split()[:2] for l in open(P("na/.aos/pack/layers")).read().splitlines()]
    RECORD["pack_nested"] = {"output": out.strip(), "layers": lay}
    r = x.run(P("na"), "hello; cat /etc/hider-note; printf 'hostname=[%s]\\n' \"$(cat /etc/hostname)\"")
    check("--pack nested (A <- B <- C): flattened to host, hello, hider, inner-etc; merge, hide and pids.max 32 kept",
          [l for l in lay if l[1] in ("base", "static")] ==
          [["host", "base"], ["hello", "static"], ["hider", "static"], ["inner-etc", "static"]]
          and "greeting from inner-etc" in r["out"] and "the hider layer was here" in r["out"]
          and "hostname=[]" in r["out"] and load(P("na"))["locks"]["cgroup"].get("pids.max") == "32", (lay, r))
    # hides apply after the whole merge: an inner layer that brings a path the outer pack hid is hidden too
    shadow = P("shadow")
    os.makedirs(os.path.join(shadow, ".aos", "decl", "aos"))
    open(os.path.join(shadow, ".aos", "decl", "aos", "layer"), "w").close()
    open(os.path.join(shadow, ".aos", "description"), "w").write("brings its own /etc/hostname\n")
    os.mkdir(os.path.join(shadow, "etc"))
    open(os.path.join(shadow, "etc", "hostname"), "w").write("from-shadow\n")
    out = build(P("nshadow"), shadow, "--pack", P("outer"))
    r = x.run(P("nshadow"), "printf 'hostname=[%s]\\n' \"$(cat /etc/hostname)\"")
    RECORD["pack_hide_over_inner"] = {"output": out.strip(), "run": r["out"].strip()}
    check("--pack: an outer hide also hides an inner layer's file at that path (hides after the whole merge; noted)",
          "hostname=[]" in r["out"] and "hide /etc/hostname (from hider) also hides what shadow" in out, (out, r))
    # the same layer in the outer pack and in this build: counted once (overlayfs refuses a lower given twice)
    out = build(P("ndup"), L("hider"), "--pack", P("outer"))
    r = x.run(P("ndup"), "cat /etc/hider-note; hello; ls /.aos/layers | tr '\\n' ' '")
    RECORD["pack_same_layer_twice"] = {"output": out.strip(), "run": r["out"].strip(), "exit": r["exit"]}
    check("--pack: a layer in both outer and inner is counted once (starts, noted, one /.aos/layers/hider)",
          r["code"] == 0 and "the hider layer was here" in r["out"] and "given again" in out
          and "hider-2" not in r["out"], (out, r))
    # an outer pack without aos/build.json (older tool) is refused with a clear message
    os.makedirs(P("oldpack/aos"))
    with open(P("oldpack/pack.json"), "w") as f:
        json.dump({"description": "old", "ns": []}, f)
    rr = C.sh([C.PACK, "build", "-o", P("x2"), L("tools"), "--pack", P("oldpack")])
    # T4 (11-30): a pack made before 11-30 has its info in aos/ (aos/build.json there): refused the same way
    with open(P("oldpack/aos/build.json"), "w") as f:
        json.dump({"version": 1, "static": []}, f)
    rr2 = C.sh([C.PACK, "build", "-o", P("x3"), L("tools"), "--pack", P("oldpack")])
    check("--pack: an old pack without .aos/pack/build.json (none, or the 11-29 aos/build.json) is refused with a clear "
          "message", rr.returncode == 2 and ".aos/pack/build.json" in rr.stderr and rr2.returncode == 2
          and "rebuild" in rr2.stderr, (rr.stderr, rr2.stderr))

    # --- runtime nesting attempt: a proc started from a pack runs `pack run` itself
    repo9 = os.path.dirname(os.path.dirname(C.HERE))
    build(P("nest"), "--base", "/", "--at", "%s=%s" % (repo9, repo9), "--at", "%s=%s" % (tmp, tmp))
    for uid in (0, 1):
        r = x.run(P("nest"), None, uid=uid, timeout=30,
                  argv=["/usr/bin/python3", C.PACK, "run", "-v", P("plain"), "--", "/bin/true"])
        RECORD["nest_uid%d" % uid] = {"exit": r["exit"], "out": r["out"].strip()[-400:], "err": r["err"].strip()[-1200:]}
        check("runtime nesting (uid %d): pack run inside a pack proc -- recorded (expected to fail)" % uid, True)
        print("    uid %d: exit %s; %s" % (uid, r["exit"], r["err"].strip().splitlines()[-1] if r["err"].strip() else ""))

    # --- start inside a running pack proc (aos-daemon start -in): pack build --inside, pack run --reuse --in
    os.makedirs(P("work/sub"))
    with open(P("work/secret"), "w") as f:
        f.write("secret\n")
    with open(P("work/sub/f"), "w") as f:
        f.write("f\n")
    build(P("par"), "--base", "/", L("hello"), L("hider"), "--pids", "40", "--rw", "/work=" + P("work"))
    # aos-daemon's nesting rule (main's 【擬】, commit 11e3f452f): a child's writable source inside the parent's
    # writable folder only where it already shows (pinned in place); --rw /out=/work/sub is refused, at build already
    ro = C.sh([sys.executable, C.PACK, "build", "-o", P("kidold"), "--inside", P("par"), "--rw", "/out=/work/sub"])
    check("--inside: --rw /out=/work/sub (a folder inside the parent's writable /work, placed elsewhere) refused at "
          "build with the daemon's rule and the pinned form as advice; no pack.json",
          ro.returncode == 2 and "Traceback" not in ro.stderr and "may not be nested" in ro.stderr
          and "--rw /work/sub=/work/sub" in ro.stderr and not os.path.lexists(P("kidold/pack.json")),
          (ro.returncode, ro.stderr[-500:]))
    out = build(P("kid"), "--inside", P("par"), "--pids", "8", "--hide", "/etc/greeting", "--hide", "/work/secret",
                "--rw", "/work/sub=/work/sub")
    build(P("kid2"), "--inside", P("par"))
    # an older child pack.json with the refused form (made by hand or by an older tool): run --in refuses it below
    shutil.copytree(P("kid"), P("kidold2"))
    kjo = load(P("kidold2"))
    for e in kjo["ns"]:
        if e.get("rw"):
            e["dst"] = "/out"
    with open(os.path.join(P("kidold2"), "pack.json"), "w") as f:
        json.dump(kjo, f)
    kj = load(P("kid"))
    RECORD["inside_build"] = {"output": out.strip(), "pack": kj}
    check("--inside: the child pack has only its own narrowing entries (rw place, two hides with the parent's hide-file)",
          kj["ns"] == [{"type": "bind", "src": "/work/sub", "dst": "/work/sub", "rw": True},
                       {"type": "bind", "src": "/.aos/pack/hide-file", "dst": "/etc/greeting"},
                       {"type": "bind", "src": "/.aos/pack/hide-file", "dst": "/work/secret"}]
          and kj.get("inside") == P("par") and kj["locks"]["cgroup"] == {"pids.max": "8"}, kj)
    env = dict(os.environ, AOS_ROOT=x.d.dir)
    par = subprocess.Popen([sys.executable, C.PACK, "run", P("par"), "--reuse", "--name", "par", "--", "/usr/bin/sleep", "600"],
                           env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        t_end = time.monotonic() + 10
        while (x.d.read("par", "state") or "").strip() != "alive" and time.monotonic() < t_end:
            time.sleep(0.01)
        forker = ("import os,time\nk=0\nfor i in range(60):\n    try:\n        p=os.fork()\n    except OSError:\n        break\n"
                  "    if p==0:\n        time.sleep(2); os._exit(0)\n    k+=1\nprint('forked', k)\n")
        script = ("cat /proc/self/cgroup; echo \"greeting=[$(cat /etc/greeting)] secret=[$(cat /work/secret)] f=$(cat /work/sub/f)\"; "
                  "hello; echo w > /work/sub/w && echo wrote; "
                  "echo \"own=$(cat /.aos/pack/limits/pids) parent=$(cat /.aos/parent/limits/pids) env=$AOS_PACK_PARENT\"; "
                  "echo \"desc=[$(cat /.aos/pack/description)] pdesc=[$(cat /.aos/parent/description)]\"; "
                  "echo \"siblings=$(ls -A /.aos/parent/.children | wc -l) top=$(ls -A /.aos | tr '\\n' ,)\"; "
                  "touch /.aos/pack/x; echo 1 > /.aos/pack/limits/pids; touch /.aos/parent/x; "
                  "echo 1 > /.aos/parent/limits/pids; mkdir /.aos/parent/.children/y; "
                  "grep -E ' /\\.aos/(pack|parent)(/\\.children)? ' /proc/self/mountinfo | cut -d' ' -f5,6 | sed 's/^/mnt /'; "
                  "python3 -c \"$1\"")
        r = C.sh([sys.executable, C.PACK, "run", P("kid"), "--reuse", "--in", "par", "--name", "kid", "--",
                  "/bin/sh", "-c", script, "sh", forker], env=env)
        o = r.stdout
        RECORD["inside_run"] = {"rc": r.returncode, "out": o, "err": r.stderr[-800:]}
        RECORD["inside_pack_info"] = {"out": [l for l in o.splitlines() if l.startswith(("own=", "desc=", "siblings=", "mnt "))],
                                      "err": [l for l in r.stderr.splitlines() if "Read-only" in l]}
        check("--in: pack run --reuse --in par runs the child (exit 0)", r.returncode == 0, r)
        check("--in: its cgroup is under the parent's (p-par-N/p-kid-M/self)", re.search(r"^0::.*/p-par-\d+/p-kid-\d+/self$", o, re.M), o)
        check("--in: the child's hides apply in the parent's sky (/etc/greeting, /work/secret empty); the parent's rw /work is there",
              "greeting=[] secret=[] f=f" in o and "hello from the hello layer: \n" in o, o)
        check("--in: --rw /work/sub=/work/sub (a place under the parent's writable bind, pinned where it shows) lands "
              "on the host folder", "wrote" in o and open(P("work/sub/w")).read() == "w\n", o)
        m = re.search(r"forked (\d+)", o)
        check("--in: the child's tighter pids.max 8 applies (forked fewer than 8)", m and int(m.group(1)) < 8, o)
        check("--in: the child reads its own /.aos/pack/limits/pids (8) and the parent's at /.aos/parent (40); "
              "AOS_PACK_PARENT=/.aos/parent", "own=8 parent=40 env=/.aos/parent" in o, o)
        check("--in: /.aos/pack is the child's own copy (its description), /.aos/parent the parent's; /.aos holds layers, pack, parent",
              "desc=[pack inside par] pdesc=[pack of host, hello, hider]" in o and "top=decl,layers,pack,parent," in o, o)
        mnts = re.findall(r"^mnt (\S+) (\S+)$", o, re.M)
        check("--in: both read-only: 5 writes into /.aos/pack, /.aos/parent fail with Read-only file system; every mount there ro",
              r.stderr.count("Read-only file system") == 5 and {m[0] for m in mnts} >= {"/.aos/pack", "/.aos/parent"}
              and all(m[1].split(",")[0] == "ro" for m in mnts), (mnts, r.stderr[-600:]))
        check("--in: other children's copies are hidden (/.aos/parent/.children is empty; the child's own copy is in there)",
              "siblings=0 " in o, o)
        check("--in: after the run the copy is gone (no %s/aos/.children left)" % os.path.basename(P("par")),
              not os.path.lexists(os.path.join(P("par"), ".aos", "pack", ".children")), os.listdir(os.path.join(P("par"), ".aos", "pack")))
        r = C.sh([sys.executable, C.PACK, "run", P("kid2"), "--reuse", "--in", "par", "--name", "kid2", "--",
                  "/usr/bin/python3", "-c", forker], env=env)
        m = re.search(r"forked (\d+)", r.stdout)
        RECORD["inside_parent_cap"] = r.stdout.strip()
        check("--in: the parent's pids.max 40 still caps a child with no limit of its own (forked %s of 60)" % (m and m.group(1)),
              r.returncode == 0 and m and int(m.group(1)) < 40, r)
        # a uid 1 parent: aos-daemon opens the child's stdout/stderr and pack info copy as uid 1
        build(P("par1"), "--base", "/", L("hello"), "--uid", "1", "--pids", "30")
        build(P("kid6"), "--inside", P("par1"), "--pids", "5")
        par1 = subprocess.Popen([sys.executable, C.PACK, "run", P("par1"), "--reuse", "--name", "par1", "--", "/usr/bin/sleep", "600"],
                                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            t_end = time.monotonic() + 10
            while (x.d.read("par1", "state") or "").strip() != "alive" and time.monotonic() < t_end:
                time.sleep(0.01)
            r = C.sh([sys.executable, C.PACK, "run", P("kid6"), "--reuse", "--in", "par1", "--name", "kid6", "--", "/bin/sh", "-c",
                      "echo \"uid=$(id -u) own=$(cat /.aos/pack/limits/pids) parent=$(cat /.aos/parent/limits/pids)\""], env=env)
        finally:
            x.d.ctl("kill par1 KILL")
            par1.wait(10)
        RECORD["inside_uid1"] = {"rc": r.returncode, "out": r.stdout.strip(), "err": r.stderr.strip()[-400:]}
        check("--in, uid 1 parent: the child (uid 1) reads its own pids 5 and the parent's 30; no .children left",
              r.returncode == 0 and "uid=1 own=5 parent=30" in r.stdout
              and not os.path.lexists(os.path.join(P("par1"), ".aos", "pack", ".children")), r)
        rk = C.sh([sys.executable, C.PACK, "run", P("kidold2"), "--reuse", "--in", "par", "--name", "kidold2", "--",
                   "/bin/echo", "RAN"], env=env)
        check("--in: an older child pack.json with --rw /out=/work/sub: run --in refused by the tool before start -in "
              "(the daemon's rule, said by the tool), nothing ran",
              rk.returncode == 2 and "Traceback" not in rk.stderr and "may not be nested" in rk.stderr
              and "ConfigBad" not in rk.stderr and "RAN" not in rk.stdout
              and not os.path.lexists(os.path.join(P("par"), ".aos", "pack", ".children")), (rk.returncode, rk.stderr[-500:]))
        rr = C.sh([sys.executable, C.PACK, "run", P("kid"), "--", "/bin/true"])
        rr2 = C.sh([sys.executable, C.PACK, "run", P("par"), "--reuse", "--in", "par", "--", "/bin/true"], env=env)
        rr3 = C.sh([sys.executable, C.PACK, "build", "-o", P("kid3"), "--inside", P("par"), L("tools")])
        rr4 = C.sh([sys.executable, C.PACK, "build", "-o", P("kid4"), "--inside", P("par"), "--rw", "/o=/etc"])
        check("--in/--inside refusals: inside pack without --in, --in with a host pack, layers with --inside, --rw over a read-only place",
              all(z.returncode == 2 for z in (rr, rr2, rr3, rr4)) and "--in NAME" in rr.stderr and "not built --inside" in rr2.stderr
              and "only narrows" in rr3.stderr and "not under a writable bind" in rr4.stderr,
              [z.stderr.strip()[-200:] for z in (rr, rr2, rr3, rr4)])
        build(P("kid5"), "--inside", P("plain"))  # but run in par, which was not started from plain
        rr5 = C.sh([sys.executable, C.PACK, "run", P("kid5"), "--reuse", "--in", "par", "--", "/bin/true"], env=env)
        check("--in: a child pack built --inside another pack than the running parent's is refused (exit 2), its copy removed",
              rr5.returncode == 2 and "was it started from pack" in rr5.stderr
              and not os.path.lexists(os.path.join(P("plain"), ".aos", "pack", ".children")), rr5.stderr.strip()[-300:])
        # extra cost of starting inside: same sky (the parent's), /bin/true, start -> dead, N=20
        ppj, kpj = load(P("par")), load(P("kid2"))
        top, ins, walls = [], [], {"top": [], "inside": []}
        for i in range(20):
            t1 = time.monotonic()
            top.append(pk.run_in(x.d, ppj, ["/bin/true"], "ct%d" % i, tmp=tmp)["seconds"])
            t2 = time.monotonic()
            ins.append(pk.run_in(x.d, kpj, ["/bin/true"], "ci%d" % i, tmp=tmp, inside="par", pack_dir=P("kid2"))["seconds"])
            walls["top"].append(t2 - t1)
            walls["inside"].append(time.monotonic() - t2)
        med = lambda v: sorted(v)[len(v) // 2]  # noqa: E731
        # wall = the whole run_in (with --in: copying the child's aos/ into the parent's .children/ and removing it)
        RECORD["inside_cost_ms"] = {"top_median": round(med(top) * 1000, 2), "inside_median": round(med(ins) * 1000, 2),
                                    "top_wall_median": round(med(walls["top"]) * 1000, 2),
                                    "inside_wall_median": round(med(walls["inside"]) * 1000, 2),
                                    "top": [round(t * 1000, 2) for t in top], "inside": [round(t * 1000, 2) for t in ins]}
        print("    whole run_in median: top-level %.2f ms, inside par %.2f ms (copy and remove of the child's pack info included)"
              % (med(walls["top"]) * 1000, med(walls["inside"]) * 1000))
        print("    /bin/true start->dead median: top-level %.2f ms, inside par %.2f ms" % (med(top) * 1000, med(ins) * 1000))
        check("--in: cost measured (N=20, /bin/true): top-level %.1f ms, inside %.1f ms" % (med(top) * 1000, med(ins) * 1000), True)
        # parent killed -> the child goes too
        path, cfg = pk.proc_config(kpj, "kslp", ["/usr/bin/sleep", "600"], "/", tmp)
        for k in ("stdout", "stderr"):  # start -in: these are paths in the parent's sky; this one needs none
            cfg.pop(k)
        with open(path, "w") as f:
            json.dump(cfg, f)
        x.d.ctl("start -in par " + path)
        hp = int(re.search(r"host: (\d+)", x.d.read("kslp", "pid")).group(1))
        x.d.ctl("kill par KILL")
        t_end = time.monotonic() + 5
        while os.path.exists("/proc/%d" % hp) and time.monotonic() < t_end:
            time.sleep(0.01)
        # par's own pack run then does forget -k par, which takes kslp off the table too
        check("--in: kill the parent -> the child inside dies too (and pack run of the parent returns)",
              not os.path.exists("/proc/%d" % hp) and par.wait(10) is not None, hp)
        try:
            x.d.ctl("forget kslp")  # par's own pack run may have forgotten it already (forget -k par takes its children)
        except pk.PackError:
            pass
    finally:
        if par.poll() is None:
            try:
                x.d.ctl("kill par KILL")
            except pk.PackError:
                pass
            par.wait(10)

    sec_tests(x, tmp)
    t4_tests(x, tmp)

    # --- the CLI end to end (own private daemon, exit code passes through)
    r = C.sh([C.PACK, "run", P("plain"), "--", "/bin/sh", "-c", "echo via-cli; exit 7"])
    check("pack run CLI: output and exit code 7 pass through, private daemon stopped",
          r.returncode == 7 and r.stdout == "via-cli\n", r)


def sec_tests(x, tmp):
    """Security review fixes (11-29 review of the pack tool): H1, H2, M1-M3, L2-L5. Each check fails on 606bae2df."""
    L = lambda n: os.path.join(C.LAYERS, n)  # noqa: E731
    P = lambda n: os.path.join(tmp, "sec", n)  # noqa: E731
    os.makedirs(P(""), exist_ok=True)
    only4 = os.environ.get("PK_TEST_ROUND4_ONLY")  # only the round 4 checks (to see them fail on an older tool quickly)

    def pack_cmd(*argv, env=None):
        try:
            return subprocess.run([sys.executable, C.PACK] + list(argv), capture_output=True, text=True, timeout=20, env=env)
        except subprocess.TimeoutExpired as e:
            return subprocess.CompletedProcess(e.cmd, 124, "", "TIMEOUT (hung)")

    def edit_json(path, fn):
        with open(path) as f:
            j = json.load(f)
        fn(j)
        with open(path, "w") as f:
            json.dump(j, f)

    def no_tb(r):
        return "Traceback" not in r.stderr

    if only4:
        round4_tests(x, P, L, pack_cmd, edit_json, no_tb)
        round5_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    if os.environ.get("PK_TEST_ROUND5_ONLY"):  # only the round 5 checks
        round5_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    if os.environ.get("PK_TEST_N1_ONLY"):  # only the N-1 checks (covers deep in a writable place)
        n1_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    if os.environ.get("PK_TEST_ROUND6_ONLY"):  # only the round 6 checks
        round6_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    if os.environ.get("PK_TEST_N1R2_ONLY"):  # only the checks from the first review of rule 10
        n1r2_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    if os.environ.get("PK_TEST_N1R3_ONLY"):  # only the checks from the second review of rule 10
        n1r3_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    if os.environ.get("PK_TEST_N1R4_ONLY"):  # only the checks from the third review of rule 10
        n1r4_tests(x, P, L, pack_cmd, edit_json, no_tb)
        return
    # H1: an outer/parent pack's locks.cgroup key is a file name under limits/cgroup/, never a path
    build(P("h1o"), L("hello"))
    edit_json(P("h1o/pack.json"), lambda j: j.update(locks={"cgroup": {"../../../../pwned-h1": "x"}}))
    r1 = pack_cmd("build", "-o", P("h1a"), L("tools"), "--pack", P("h1o"))
    r2 = pack_cmd("build", "-o", P("h1b"), "--inside", P("h1o"))  # no /.aos/pack check comes after load_pack
    build(P("h1p"), L("hello"))
    edit_json(P("h1p/pack.json"), lambda j: j.update(locks={"cgroup": {"../../../../pwned-h1c": "x"}}))
    r3 = pack_cmd("build", "-o", P("h1c"), "--inside", P("h1p"))
    check("sec H1: a pack.json cgroup key with ../ is refused (--pack, --inside), no file written outside OUT",
          r1.returncode == 2 and r3.returncode == 2 and r2.returncode == 2 and "not a cgroup file name" in r1.stderr
          and "not a cgroup file name" in r3.stderr and not os.path.lexists(P("pwned-h1"))
          and not os.path.lexists(P("pwned-h1c")) and not os.path.lexists(os.path.join(tmp, "pwned-h1")),
          (r1.stderr[-300:], r3.stderr[-300:], os.listdir(P(""))))
    r = pack_cmd("build", "-o", P("h1d"), L("hello"), "--cg", "../x=1")
    check("sec H1: --cg ../x=1 refused", r.returncode == 2 and no_tb(r), r.stderr[-300:])

    # M1: an outer pack's build.json is checked like the command line, and what it grants is printed
    work = P("m1work")
    os.mkdir(work)
    build(P("m1o"), L("hello"), "--rw", "/work=" + work, "--env", "LD_PRELOAD=/x.so", "--net", "host")
    r = pack_cmd("build", "-o", P("m1a"), L("tools"), "--pack", P("m1o"))
    check("sec M1: a build with --pack prints what the outer pack grants (rw, net host, env keys) on stderr",
          r.returncode == 0 and "outer pack" in r.stderr and "rw /work=" + work in r.stderr and "net host" in r.stderr
          and "LD_PRELOAD" in r.stderr, r.stderr[-500:])
    bad = []
    for what, fn in (("rw dst /", lambda j: j["rw"][0].update(dst="/")),
                     ("rw dst /proc/x", lambda j: j["rw"][0].update(dst="/proc/x")),
                     ("rw dst relative", lambda j: j["rw"][0].update(dst="work")),
                     ("rw src missing", lambda j: j["rw"][0].update(src=P("nothing-here"))),
                     ("at dst /.aos/pack", lambda j: j.update(at=[{"name": "a", "src": work, "dst": "/.aos/pack"}])),
                     ("static not a list", lambda j: j.update(static={"a": 1})),
                     ("tmp_size bad", lambda j: j.update(tmp_size="1x; rm"))):
        shutil.rmtree(P("m1x"), ignore_errors=True)
        shutil.copytree(P("m1o"), P("m1x"))
        edit_json(P("m1x/.aos/pack/build.json"), fn)
        rr = pack_cmd("build", "-o", P("m1y"), L("tools"), "--pack", P("m1x"))
        if rr.returncode != 2 or not no_tb(rr):
            bad.append((what, rr.returncode, rr.stderr[-200:]))
    check("sec M1: bad outer build.json entries refused with exit 2 (rw dst /, /proc/x, relative, missing src, "
          "at dst /.aos/pack, static not a list, bad tmp_size)", not bad, bad)
    r = pack_cmd("build", "-o", P("m1z"), L("hello"), "--at", "/dev/x=" + work)
    check("sec M1: --at DST under /dev refused", r.returncode == 2 and no_tb(r), r.stderr[-300:])

    # M2: files in a layer's .aos/ are read without following symlinks, no FIFO hang, size cap, strict UTF-8
    def mk_layer(n, desc=None):
        d = P(n)
        os.makedirs(os.path.join(d, ".aos", "decl", "aos"))
        open(os.path.join(d, ".aos", "decl", "aos", "layer"), "w").close()
        if desc is not None:
            with open(os.path.join(d, ".aos", "description"), "wb") as f:
                f.write(desc)
        return d
    secret = P("host-secret")
    with open(secret, "w") as f:
        f.write("HOST-SECRET-LINE\n")
    d1 = mk_layer("m2link")
    os.symlink(secret, os.path.join(d1, ".aos", "description"))
    r = pack_cmd("build", "-o", P("m2a"), d1)
    leaked = os.path.exists(P("m2a/.aos/pack/layer-descriptions")) and "HOST-SECRET" in open(P("m2a/.aos/pack/layer-descriptions")).read()
    check("sec M2: .aos/description as a symlink to a host file is refused (not copied into /.aos/pack)",
          r.returncode == 2 and not leaked and no_tb(r), (r.returncode, r.stderr[-300:], leaked))
    d2 = mk_layer("m2fifo")
    os.mkfifo(os.path.join(d2, ".aos", "description"))
    r = pack_cmd("check", d2)
    check("sec M2: .aos/description as a FIFO: no hang, refused", r.returncode == 1 and no_tb(r), (r.returncode, r.stderr[-300:]))
    d3 = mk_layer("m2utf", b"\xff\xfe bad\n")
    d4 = mk_layer("m2big", b"x" * (70 << 10) + b"\n")
    r = pack_cmd("check", d3, d4)
    check("sec M2: invalid UTF-8 and a 70 KiB description are refused without a traceback",
          r.returncode == 1 and no_tb(r) and r.stdout.count("FAIL") == 2, (r.stdout[-400:], r.stderr[-300:]))
    d5 = P("m2aoslink")
    os.makedirs(d5)
    os.symlink(os.path.join(L("hello"), ".aos"), os.path.join(d5, ".aos"))
    r = pack_cmd("check", d5)
    check("sec M2: a layer whose .aos is a symlink is refused", r.returncode == 1 and ".aos is a symlink" in r.stdout,
          r.stdout[-300:])

    # M3: a layer another user could change is refused
    d6 = mk_layer("m3gw", b"group-writable layer\n")
    os.chmod(d6, 0o775)
    d7 = mk_layer("m3aos", b"world-writable .aos\n")
    os.chmod(os.path.join(d7, ".aos"), 0o777)
    r = pack_cmd("check", d6, d7)
    check("sec M3: a layer root writable by group, a .aos writable by others: both refused and why is printed",
          r.returncode == 1 and r.stdout.count("writable by group or others") == 2, r.stdout[-400:])
    os.chmod(d6, 0o755)
    os.chmod(os.path.join(d7, ".aos"), 0o755)
    os.symlink(L("hello"), P("m3sym"))
    build(P("m3a"), P("m3sym"))
    roots = [s["root"] for s in json.load(open(P("m3a/.aos/pack/build.json")))["static"]]
    check("sec M3: a layer given through a symlink is recorded by its real path (resolved once)",
          roots == [os.path.realpath(L("hello"))], roots)

    # L2, L3, L4, L5
    out = build(P("l2"), "--base", "/", "--hide", "//etc/hostname", "--at", "//live/x=" + work)
    pj = load(P("l2"))
    check("sec L2: a leading // is collapsed in --hide and --at DST",
          any(e["dst"] == "/etc/hostname" for e in pj["ns"]) and any(e["dst"] == "/live/x" for e in pj["ns"])
          and not any(e["dst"].startswith("//") for e in pj["ns"]), out)
    build(P("l3o"), L("hello"))
    edit_json(P("l3o/.aos/pack/build.json"), lambda j: j["static"][0].update(name=".."))
    r = pack_cmd("build", "-o", P("l3a"), L("tools"), "--pack", P("l3o"))
    dsts = [e["dst"] for e in load(P("l3a"))["ns"]] if r.returncode == 0 else []
    check("sec L3: an outer static name '..' does not become /.aos/layers/..",
          r.returncode == 0 and "/.aos/layers/.." not in dsts and "/.aos/layers/layer" in dsts, (r.stderr[-300:], dsts))
    env = dict(os.environ, AOS_ROOT=P("no-daemon"))
    ra = pack_cmd("run", P("l2"), "--name", "x\n", "--", "/bin/true")
    rb = pack_cmd("run", P("l2"), "--reuse", "--in", "../../etc", "--", "/bin/true", env=env)
    rc = pack_cmd("run", P("l2"), "--reuse", "--in", "par\nkill par KILL", "--", "/bin/true", env=env)
    check("sec L4: --name with a newline, --in with ../ or a newline refused before anything runs",
          ra.returncode == 2 and "--name" in ra.stderr and rb.returncode == 2 and "--in" in rb.stderr
          and "not a proc name" in rb.stderr and rc.returncode == 2 and "not a proc name" in rc.stderr,
          (ra.stderr[-200:], rb.stderr[-200:], rc.stderr[-200:]))
    os.makedirs(P("l5/.aos/pack"))
    bad = []
    for txt in ("[]", '{"ns": 5}', '{"ns": [], "env": {"A": 1}}', '{"ns": [{"type": "bind", "dst": "/x"}]}'):
        with open(P("l5/pack.json"), "w") as f:
            f.write(txt)
        with open(P("l5/.aos/pack/build.json"), "w") as f:
            f.write('{"version": 1, "static": 3}')
        for argv in (("show", P("l5")), ("build", "-o", P("l5b"), L("tools"), "--pack", P("l5")),
                     ("build", "-o", P("l5c"), "--inside", P("l5"))):
            rr = pack_cmd(*argv)
            if rr.returncode != 2 or not no_tb(rr):
                bad.append((txt, argv[0], rr.returncode, rr.stderr[-200:]))
    check("sec L5: a malformed pack.json / build.json gives exit 2 and a message, never a traceback", not bad, bad)

    # H2: pack run --in never opens a file of this machine through the parent's planted symlinks
    build(P("h2par"), "--base", "/", L("hello"))
    build(P("h2kid"), "--inside", P("h2par"))
    victim_out, victim_err = P("victim-out"), P("victim-err")
    for v in (victim_out, victim_err):
        with open(v, "w") as f:
            f.write("PRECIOUS\n")
    os.chmod(P(""), 0o755)
    envd = dict(os.environ, AOS_ROOT=x.d.dir)
    plant = ("ln -s %s /tmp/.pack-h2kid.out; ln -s %s /tmp/.pack-h2kid.err; mkfifo /tmp/.pack-h2kid2.out; "
             "echo planted; exec sleep 600" % (victim_out, victim_err))
    par = subprocess.Popen([sys.executable, C.PACK, "run", P("h2par"), "--reuse", "--name", "h2par", "--", "/bin/sh", "-c", plant],
                           env=envd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t_end = time.monotonic() + 10
        while (x.d.read("h2par", "state") or "").strip() != "alive" and time.monotonic() < t_end:
            time.sleep(0.01)
        time.sleep(0.3)  # the plant
        r = pack_cmd("run", P("h2kid"), "--reuse", "--in", "h2par", "--name", "h2kid", "--", "/bin/echo", "child-ok", env=envd)
        r2 = pack_cmd("run", P("h2kid"), "--reuse", "--in", "h2par", "--name", "h2kid2", "--", "/bin/echo", "child2-ok", env=envd)
    finally:
        try:
            x.d.ctl("kill h2par KILL")
        except pk.PackError:
            pass
        par.wait(10)
    RECORD["sec_h2"] = {"rc": r.returncode, "out": r.stdout, "err": r.stderr[-300:], "rc2": r2.returncode}
    check("sec H2: the parent's /tmp/.pack-<name>.out|err symlinks to host files are not followed (host files intact)",
          open(victim_out).read() == "PRECIOUS\n" and open(victim_err).read() == "PRECIOUS\n",
          (open(victim_out).read(), open(victim_err).read(), r.stderr[-300:]))
    check("sec H2: the child still runs and its output comes back (random names in the parent's /tmp); a planted FIFO "
          "does not hang it", r.returncode == 0 and r.stdout == "child-ok\n" and r2.returncode == 0
          and r2.stdout == "child2-ok\n", (r.returncode, r.stdout, r.stderr[-300:], r2.returncode, r2.stderr[-300:]))

    # M-a (re-review of 7f3b6f4ac): the child's copy in PARENTOUT/aos/.children/ is made only through dir fds, and a
    # parent that can write its own OUT (OUT under one of its --rw sources) is refused; L-b: an error after the
    # stdout/stderr files were made in the parent's /tmp still removes them
    def start_parent(out, name):
        p = subprocess.Popen([sys.executable, C.PACK, "run", out, "--reuse", "--name", name, "--", "/usr/bin/sleep", "600"],
                             env=envd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t_end = time.monotonic() + 10
        while (x.d.read(name, "state") or "").strip() != "alive" and time.monotonic() < t_end:
            time.sleep(0.01)
        return p

    def stop_parent(p, name):
        try:
            x.d.ctl("kill %s KILL" % name)
        except pk.PackError:
            pass
        p.wait(10)

    def parent_tmp(name):
        m = re.search(r"host: (\d+)", x.d.read(name, "pid") or "")
        try:
            return sorted(os.listdir("/proc/%s/root/tmp" % m.group(1))) if m else ["?no pid"]
        except OSError as e:
            return ["?" + e.strerror]

    def start_raw(out, name):
        """Start a proc from pack OUT straight through the daemon (not pack run): for packs pack run now refuses
        (made by an older tool, or edited by hand), to check what --in does with such a parent."""
        path, _ = pk.proc_config(load(out), name, ["/usr/bin/sleep", "600"], "/", tmp)
        x.d.ctl("start " + path)
        t_end = time.monotonic() + 10
        while (x.d.read(name, "state") or "").strip() != "alive" and time.monotonic() < t_end:
            time.sleep(0.01)

    def stop_raw(name):
        try:
            x.d.ctl("kill %s KILL" % name)
            x.d.wait_dead(name, 5)
            x.d.ctl("forget -k " + name)
        except pk.PackError:
            pass

    def rw_to(out, src):
        """Point pack OUT's (only) --rw bind at src: a pack whose OUT is writable from inside, as an older tool built it."""
        def fn(j):
            for e in j["ns"]:
                if e.get("rw") and e["type"] == "bind" and not e["src"].startswith("/dev/"):
                    e["src"] = src
        edit_json(os.path.join(out, "pack.json"), fn)

    # the parent whose OUT is under its own --rw source: pack build refuses that now (H-1), so it is made the way an
    # older tool made it (built with --rw elsewhere, then pack.json pointed at the folder holding OUT) and started raw
    rwdir = P("marw")
    os.mkdir(rwdir)
    os.mkdir(P("marw-x"))
    build(os.path.join(rwdir, "par"), "--base", "/", L("hello"), "--rw", "/w=" + P("marw-x"))
    # the child is built before that (build --inside refuses a parent whose folder is under its --rw source: rule 9)
    build(P("marwkid"), "--inside", os.path.join(rwdir, "par"))
    rw_to(os.path.join(rwdir, "par"), rwdir)
    build(P("maok"), "--base", "/", L("hello"))
    build(P("makid"), "--inside", P("maok"))
    victim = P("ma-victim")
    os.mkdir(victim, 0o700)
    os.chmod(victim, 0o700)
    tmp_left = {}
    start_raw(os.path.join(rwdir, "par"), "marw")
    try:
        r = pack_cmd("run", P("marwkid"), "--reuse", "--in", "marw", "--name", "marwkid", "--", "/bin/echo", "x", env=envd)
        tmp_left["rw"] = [n for n in parent_tmp("marw") if n.startswith(".pack-")]
    finally:
        stop_raw("marw")
    check("sec M-a: run --in refused when the parent's OUT is under one of its own --rw sources (it could swap "
          ".children/); no .children/ made", r.returncode == 2 and "OUT must not be under" in r.stderr and no_tb(r)
          and not os.path.lexists(os.path.join(rwdir, "par", ".aos", "pack", ".children")), (r.returncode, r.stderr[-300:]))

    # the swap, simulated at the worst moment: right before the per-child folder is made in .children/, the real
    # .children/ is moved away and a symlink to a 0700 folder of the user is put there
    children = os.path.join(P("maok"), ".aos", "pack", ".children")
    real_mkdir, swapped, err = os.mkdir, [], None

    def mkdir_swap(path, *a, **kw):
        if not swapped and os.path.basename(os.fsdecode(path)).startswith("maswap-"):
            swapped.append(1)
            os.rename(children, children + ".real")
            os.symlink(victim, children)
        return real_mkdir(path, *a, **kw)
    p2 = start_parent(P("maok"), "maok")
    try:
        os.mkdir = mkdir_swap
        try:
            pk.run_in(x.d, load(P("makid")), ["/bin/true"], "maswap", tmp=tmp, inside="maok", pack_dir=P("makid"))
        except pk.PackError as e:
            err = str(e)
        finally:
            os.mkdir = real_mkdir
        tmp_left["swap"] = [n for n in parent_tmp("maok") if n.startswith(".pack-")]
    finally:
        stop_parent(p2, "maok")
    vmode = oct(os.stat(victim).st_mode & 0o7777)
    vlist = os.listdir(victim)
    RECORD["sec_ma"] = {"rw_err": r.stderr[-300:], "swap_err": err, "victim_mode": vmode, "victim_list": vlist,
                        "tmp_left": tmp_left}
    check("sec M-a: .children/ swapped for a symlink to a 0700 folder after it was opened: refused, the folder keeps "
          "mode 0700 and gets nothing", swapped and err is not None and vmode == "0o700" and vlist == [],
          (swapped, err, vmode, vlist))
    for n in (children, children + ".real"):
        if os.path.islink(n):
            os.unlink(n)
        elif os.path.isdir(n):
            shutil.rmtree(n)
    check("sec L-b: an error after the stdout/stderr files were made (both refusals above) leaves no .pack-* in the "
          "parent's /tmp", tmp_left.get("rw") == [] and tmp_left.get("swap") == [], tmp_left)

    # H-1 (re-review of 6222fafab): a pack whose OUT is under (or holds) one of its own --rw sources lets the proc
    # inside rewrite OUT/pack.json (add a bind of any host folder, net host, ...) for the user's next pack run
    hw = P("h1w")
    os.makedirs(os.path.join(hw, "sub"))
    os.symlink(hw, P("h1w-link"))
    ra = pack_cmd("build", "-o", os.path.join(hw, "par"), "--base", "/", L("hello"), "--rw", "/w=" + hw)
    rb = pack_cmd("build", "-o", os.path.join(P("h1w-link"), "par2"), L("hello"), "--rw", "/w=" + P("h1w-link"))
    os.makedirs(P("h1hold/data"))
    rc = pack_cmd("build", "-o", P("h1hold"), L("hello"), "--rw", "/d=" + P("h1hold/data"))
    os.mkdir(P("h1ow"))
    build(P("h1outer"), L("hello"), "--rw", "/w=" + P("h1ow"))
    rd = pack_cmd("build", "-o", os.path.join(P("h1ow"), "inner"), L("tools"), "--pack", P("h1outer"))
    made = [p for p in (os.path.join(hw, "par", "pack.json"), os.path.join(hw, "par2", "pack.json"),
                        P("h1hold/pack.json"), os.path.join(P("h1ow"), "inner", "pack.json")) if os.path.lexists(p)]
    RECORD["sec_h1x_build"] = [r.stderr[-200:] for r in (ra, rb, rc, rd)]
    check("sec H-1: pack build refuses OUT under its own --rw source (also through a symlink), OUT holding a --rw "
          "source, and OUT under a --rw source from a --pack outer; no pack.json written",
          all(r.returncode == 2 and no_tb(r) and "--rw" in r.stderr for r in (ra, rb, rc, rd)) and not made,
          ([(r.returncode, r.stderr[-200:]) for r in (ra, rb, rc, rd)], made))
    os.mkdir(P("h1runw"))
    build(P("h1run"), "--base", "/", L("hello"), "--rw", "/w=" + P("h1runw"))
    rw_to(P("h1run"), P("h1run"))  # made by an older tool (or edited): the rw source is OUT itself
    r1 = pack_cmd("run", P("h1run"), "--", "/bin/sh", "-c", "echo planted > /w/planted; echo ran")
    rw_to(P("h1run"), P(""))  # the folder holding OUT
    r2 = pack_cmd("run", P("h1run"), "--", "/bin/sh", "-c", "echo planted > /w/h1run/planted; echo ran")
    check("sec H-1: pack run refuses a pack (built earlier or elsewhere) whose OUT is or is under its --rw source; "
          "nothing runs", r1.returncode == 2 and r2.returncode == 2 and "ran" not in r1.stdout + r2.stdout
          and not os.path.lexists(P("h1run/planted")) and no_tb(r1) and no_tb(r2),
          (r1.returncode, r1.stderr[-200:], r2.returncode, r2.stderr[-200:]))

    # M-1: the --in refusal must not trust PARENTOUT/pack.json (the parent can edit it): drop "rw" there, still refused
    os.mkdir(P("m1w"))
    build(P("m1par"), "--base", "/", L("hello"), "--rw", "/w=" + P("m1w"))
    build(P("m1kid"), "--inside", P("m1par"))
    # the parent can write its own OUT (an older pack), but not the child's OUT: the refusal must come from the
    # PARENTOUT check (L-e of round 2), not from the child-OUT one
    rw_to(P("m1par"), P("m1par"))
    start_raw(P("m1par"), "m1par")
    try:
        edit_json(P("m1par/pack.json"), lambda j: [e.pop("rw") for e in j["ns"] if e.get("rw")])  # what the parent does
        r = pack_cmd("run", P("m1kid"), "--reuse", "--in", "m1par", "--name", "m1kid", "--", "/bin/echo", "child-ran",
                     env=envd)
    finally:
        stop_raw("m1par")
    check("sec M-1: the parent edits its pack.json to drop \"rw\": run --in still refused (the daemon's ns.json of the "
          "running parent is used; the message is the PARENTOUT one)", r.returncode == 2 and "child-ran" not in r.stdout
          and no_tb(r) and "its own pack folder" in r.stderr
          and not os.path.lexists(P("m1par/.aos/pack/.children")), (r.returncode, r.stdout, r.stderr[-300:]))

    # L-2: the child's own OUT under a writable bind of the parent; a child aos/ with an oversized file or too many
    os.mkdir(P("l2w"))
    build(P("l2par"), "--base", "/", L("hello"), "--rw", "/w=" + P("l2w"))
    rb = pack_cmd("build", "-o", os.path.join(P("l2w"), "kidb"), "--inside", P("l2par"))
    build(P("l2kid0"), "--inside", P("l2par"))
    shutil.copytree(P("l2kid0"), os.path.join(P("l2w"), "kid"), symlinks=True)  # child OUT moved there (not rebuilt)
    build(P("l2big"), "--inside", P("l2par"))
    with open(P("l2big/.aos/pack/big"), "w") as f:
        f.write("x" * (70 << 10))
    build(P("l2many"), "--inside", P("l2par"))
    os.mkdir(P("l2many/.aos/pack/many"))
    for i in range(600):
        open(os.path.join(P("l2many/.aos/pack/many"), "f%d" % i), "w").close()
    p = start_parent(P("l2par"), "l2par")
    try:
        rr = pack_cmd("run", os.path.join(P("l2w"), "kid"), "--reuse", "--in", "l2par", "--name", "l2kid", "--",
                      "/bin/echo", "child-ran", env=envd)
        rg = pack_cmd("run", P("l2big"), "--reuse", "--in", "l2par", "--name", "l2big", "--", "/bin/echo", "child-ran",
                      env=envd)
        rm = pack_cmd("run", P("l2many"), "--reuse", "--in", "l2par", "--name", "l2many", "--", "/bin/echo",
                      "child-ran", env=envd)
        rok = pack_cmd("run", P("l2kid0"), "--reuse", "--in", "l2par", "--name", "l2ok", "--", "/bin/echo", "child-ok",
                       env=envd)
    finally:
        stop_parent(p, "l2par")
    RECORD["sec_l2"] = {"build": rb.stderr[-200:], "run": rr.stderr[-200:], "big": rg.stderr[-200:],
                        "many": rm.stderr[-200:]}
    check("sec L-2: a child pack whose OUT is under a writable bind of the parent: build --inside refused, run --in "
          "refused", rb.returncode == 2 and not os.path.lexists(os.path.join(P("l2w"), "kidb", "pack.json"))
          and rr.returncode == 2 and "child-ran" not in rr.stdout and no_tb(rb) and no_tb(rr),
          (rb.returncode, rb.stderr[-200:], rr.returncode, rr.stdout, rr.stderr[-200:]))
    check("sec L-2: a child aos/ with a 70 KiB file, or with 600 files, is refused (no copy into .children/); a normal "
          "child still runs", rg.returncode == 2 and "child-ran" not in rg.stdout and rm.returncode == 2
          and "child-ran" not in rm.stdout and no_tb(rg) and no_tb(rm) and rok.returncode == 0
          and rok.stdout == "child-ok\n" and not os.path.lexists(P("l2par/.aos/pack/.children")),
          (rg.returncode, rg.stderr[-200:], rm.returncode, rm.stderr[-200:], rok.returncode, rok.stderr[-200:]))

    # F-1 (round 2 re-review of 6a16440d6): a bind source inside one of the pack's own --rw sources can be swapped by
    # the proc for a symlink to any host folder (the daemon follows it on the next run): --rw /c=proj/cache, --at
    # /ro=proj/ro next to --rw /w=proj, a layer kept inside an --rw folder; all refused at build and at run
    f1 = P("f1proj")
    for n in ("cache", "ro"):
        os.makedirs(os.path.join(f1, n))
    shutil.copytree(L("hello"), os.path.join(f1, "tools"), symlinks=True)
    f1r = [pack_cmd("build", "-o", P("f1a"), "--base", "/", L("hello"), "--rw", "/w=" + f1, "--rw",
                    "/c=" + os.path.join(f1, "cache")),
           pack_cmd("build", "-o", P("f1b"), "--base", "/", L("hello"), "--rw", "/w=" + f1, "--at",
                    "/ro=" + os.path.join(f1, "ro")),
           pack_cmd("build", "-o", P("f1c"), "--base", "/", os.path.join(f1, "tools"), "--rw", "/w=" + f1)]
    made = [n for n in ("f1a", "f1b", "f1c") if os.path.lexists(P(n + "/pack.json"))]
    RECORD["sec_f1_build"] = [r.stderr[-200:] for r in f1r]
    check("sec F-1: pack build refuses an --rw source under another --rw source, an --at source under an --rw source, "
          "a layer kept inside an --rw folder; no pack.json written",
          all(r.returncode == 2 and no_tb(r) for r in f1r) and not made,
          ([(r.returncode, r.stderr[-200:]) for r in f1r], made))
    # the same packs made by an older tool (or edited): pack run refuses them, nothing runs
    os.mkdir(P("f1rw"))
    os.mkdir(P("f1ro"))
    build(P("f1run"), "--base", "/", L("hello"), "--rw", "/w=" + P("f1rw"), "--at", "/ro=" + P("f1ro"))
    os.mkdir(os.path.join(P("f1rw"), "ro"))
    os.mkdir(os.path.join(P("f1rw"), "c"))
    edit_json(P("f1run/pack.json"), lambda j: [e.update(src=os.path.join(P("f1rw"), "ro")) for e in j["ns"]
                                               if e["type"] == "bind" and e["dst"] == "/ro"])
    r1 = pack_cmd("run", P("f1run"), "--", "/bin/echo", "ran")
    edit_json(P("f1run/pack.json"), lambda j: [e.update(src=P("f1ro")) for e in j["ns"]
                                               if e["type"] == "bind" and e["dst"] == "/ro"])
    edit_json(P("f1run/pack.json"), lambda j: j["ns"].append({"type": "bind", "src": os.path.join(P("f1rw"), "c"),
                                                              "dst": "/c", "rw": True}))
    r2 = pack_cmd("run", P("f1run"), "--", "/bin/echo", "ran")
    check("sec F-1: pack run refuses a pack (made earlier or edited) with a bind source, or a second --rw source, "
          "under its --rw source; nothing runs",
          r1.returncode == 2 and r2.returncode == 2 and "ran" not in r1.stdout + r2.stdout and no_tb(r1) and no_tb(r2),
          (r1.returncode, r1.stderr[-200:], r2.returncode, r2.stderr[-200:]))
    # a recorded source that no longer resolves to itself (a symlink got in on the way): refused
    os.mkdir(P("f1s-ro"))
    os.mkdir(P("f1s-secret"))
    build(P("f1s"), "--base", "/", L("hello"), "--at", "/ro=" + P("f1s-ro"))
    os.rmdir(P("f1s-ro"))
    os.symlink(P("f1s-secret"), P("f1s-ro"))
    r3 = pack_cmd("run", P("f1s"), "--", "/bin/echo", "ran")
    check("sec F-1: pack run refuses a pack whose recorded bind source now goes through a symlink",
          r3.returncode == 2 and "ran" not in r3.stdout and no_tb(r3), (r3.returncode, r3.stderr[-200:]))

    # F-2: OUT named through a symlink that lives in an --rw source (proj/packs -> store, --rw /w=proj): the proc could
    # repoint /w/packs at a folder of its own with a forged pack.json; refused at build and at run
    os.mkdir(P("f2proj"))
    os.mkdir(P("f2store"))
    os.symlink(P("f2store"), P("f2proj/packs"))
    rb = pack_cmd("build", "-o", P("f2proj/packs/A"), "--base", "/", L("hello"), "--rw", "/w=" + P("f2proj"))
    build(P("f2store/B"), "--base", "/", L("hello"), "--rw", "/w=" + P("f2proj"))
    rr = pack_cmd("run", P("f2proj/packs/B"), "--", "/bin/echo", "ran")
    rok = pack_cmd("run", P("f2store/B"), "--", "/bin/echo", "ran-ok")
    check("sec F-2: OUT given through a symlink inside its own --rw source: pack build refuses (no pack.json), pack run "
          "refuses (nothing runs); the same pack by its real path runs",
          rb.returncode == 2 and not os.path.lexists(P("f2store/A/pack.json")) and no_tb(rb)
          and rr.returncode == 2 and "ran" not in rr.stdout and no_tb(rr) and rok.returncode == 0
          and rok.stdout == "ran-ok\n",
          (rb.returncode, rb.stderr[-200:], rr.returncode, rr.stderr[-200:], rok.returncode, rok.stderr[-200:]))

    # L-b: a missing path has no id of its own (not its folder's); a missing --rw source is said so, not a false overlap
    own, _ = pk.path_ids(P("nope/x"))
    try:
        pk.rw_overlap(P("lbout"), [P("nope")])
        lb_err = None
    except pk.PackError as e:
        lb_err = str(e)
    build(P("lbrun"), "--base", "/", L("hello"), "--rw", "/w=" + P("f1ro"))
    edit_json(P("lbrun/pack.json"), lambda j: [e.update(src=P("nope")) for e in j["ns"] if e.get("rw")])
    rl = pack_cmd("run", P("lbrun"), "--", "/bin/echo", "ran")
    check("sec L-b: path_ids of a missing path gives no id of its own; a missing --rw source is refused as missing",
          own is None and lb_err is not None and "missing" in lb_err and rl.returncode == 2 and "missing" in rl.stderr
          and no_tb(rl), (own, lb_err, rl.returncode, rl.stderr[-200:]))

    # L-c: a writable row in the daemon's ns.json without "real" is refused, not skipped
    class FakeD:
        def read(self, name, f):
            return {"ns.json": json.dumps([{"type": "tmpfs", "dst": "/tmp", "rw": True}, {"type": "bind", "src": "/x", "dst": "/w", "rw": True}]), "pid": "host: 42\n"}[f]
    try:
        pk.live_rw_sources(FakeD(), "x", "42")
        lc_err = None
    except pk.PackError as e:
        lc_err = str(e)
    check("sec L-c: a writable bind without its real host path in the daemon's ns.json is refused", lc_err is not None,
          lc_err)

    # L-e: open_in_root (behind open_host_dir) does not follow a symlink on the way
    os.symlink(P(""), P("ohd-link"))
    rfd = os.open("/", os.O_PATH | os.O_DIRECTORY)
    try:
        fd = pk.open_in_root(rfd, os.path.join(P("ohd-link"), "f1ro"), os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        os.close(fd)
        ohd = None
    except OSError as e:
        ohd = e.errno
    finally:
        os.close(rfd)
    check("sec L-e: open_in_root refuses a path with a symlink on the way (ELOOP)", ohd == errno.ELOOP, ohd)

    # L-e / L-1: a second name of the same folder (bind mount, made in a user+mount namespace: no sudo) is caught by
    # (st_dev, st_ino), both ways, for H-1 (rw_overlap) and F-1 (under_rw)
    os.makedirs(P("l1/data/packs/A"))
    os.mkdir(P("l1/mnt"))
    code = ("import importlib.machinery, importlib.util, json, sys\n"
            "sys.dont_write_bytecode = True\n"
            "l = importlib.machinery.SourceFileLoader('pk', sys.argv[1])\n"
            "s = importlib.util.spec_from_loader('pk', l); pk = importlib.util.module_from_spec(s); l.exec_module(pk)\n"
            "W = sys.argv[2]\n"
            "u = pk.under_rw(W + '/mnt/A', [W + '/data/packs']) if hasattr(pk, 'under_rw') else "
            "pk.rw_overlap(W + '/mnt/A', [W + '/data/packs'], holds=False)\n"
            "print(json.dumps([pk.rw_overlap(W + '/mnt/A', [W + '/data/packs']),"
            " pk.rw_overlap(W + '/data/packs/A', [W + '/mnt']), u]))\n")
    try:
        r = subprocess.run(["unshare", "-Urm", "sh", "-c", 'mount --bind "$1/data/packs" "$1/mnt" && exec python3 -c "$2" '
                            '"$3" "$1"', "sh", P("l1"), code, C.PACK], capture_output=True, text=True, timeout=20)
        got = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        r, got = None, None
        RECORD["sec_l1_err"] = repr(e)
    check("sec L-1: an OUT reached through a bind-mount alias of its --rw source (and the other way) is caught by "
          "device and inode; the under-only form (F-1's under_rw, now rw_overlap holds=False) too", got is not None and all(len(g) == 1 for g in got),
          (got, r and r.stderr[-300:]))
    round3_tests(x, P, L, pack_cmd, edit_json, no_tb)
    round4_tests(x, P, L, pack_cmd, edit_json, no_tb)
    round5_tests(x, P, L, pack_cmd, edit_json, no_tb)
    n1_tests(x, P, L, pack_cmd, edit_json, no_tb)
    round6_tests(x, P, L, pack_cmd, edit_json, no_tb)
    n1r2_tests(x, P, L, pack_cmd, edit_json, no_tb)
    n1r3_tests(x, P, L, pack_cmd, edit_json, no_tb)
    n1r4_tests(x, P, L, pack_cmd, edit_json, no_tb)
    t4_sec_tests(x, tmp)
    t4fix_tests(x, tmp)


def n1r2_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """The first review of rule 10 (N-1): H-1 (the place that holds a cover is the one on top in mount order, not the
    deepest: a shallower --rw mounted later hides a deeper entry), M-1 (a DST or a hide through a symlink entry of the
    sky), L-1 (--inside advice when the place is the parent's), L-2 (--inside hide lookup in the --rw on top), L-3 (a
    note when a child's hide is still reachable at the parent's path), L-4 (a DST in pack.json that is not normal)."""
    def refused(r, made=None, word="first level"):
        return r.returncode == 2 and no_tb(r) and word in r.stderr and not (made and os.path.lexists(made))

    def order(pdir, *dsts):
        ns = [e["dst"] for e in load(pdir)["ns"]]
        try:
            return all(ns.index(a) < ns.index(b) for a, b in zip(dsts, dsts[1:]))
        except ValueError:
            return False

    W, A, B = P("r2w"), P("r2a"), P("r2b")
    for d in (W + "/a", W + "/x", A, B):
        os.makedirs(d)
    for f, text in ((W + "/a/secret", "SECRET-W-A"), (W + "/x/secret", "SECRET-W-X"), (A + "/secret", "SECRET-A"),
                    (B + "/secret", "SECRET-B")):
        with open(f, "w") as fh:
            fh.write(text + "\n")

    # H-1 (1): --rw /w/a=B --rw /w=W --hide /w/a/secret: the binds go shallow first (/w, then /w/a on it), so the hide is
    # at the first level of /w/a and /w/a is a mount point the proc cannot rename (on HEAD /w came last and hid /w/a)
    r = pack_cmd("build", "-o", P("r2l1"), "--base", "/", L("hello"), "--rw", "/w/a=" + B, "--rw", "/w=" + W,
                 "--hide", "/w/a/secret")
    ok = r.returncode == 0 and order(P("r2l1"), "/w", "/w/a", "/w/a/secret")
    got = x.run(P("r2l1"), "printf 'got=[%s]\\n' \"$(cat /w/a/secret)\"; mv /w/a /w/a2 2>&1; echo LS; ls /w") if ok else None
    check("sec N-1 r2 H-1: --rw /w/a=B --rw /w=W --hide /w/a/secret: ns has /w before /w/a; in the proc the hide holds "
          "and mv /w/a fails (busy)",
          ok and "got=[]" in got["out"] and "busy" in got["out"].lower() and "a2" not in got["out"].split("LS")[-1],
          (r.returncode, r.stderr[-300:], got and got["out"][-300:]))

    # H-1 (2): the deeper --rw from an outer pack (outer entries come first)
    build(P("r2o"), "--base", "/", L("hello"), "--rw", "/w/a=" + B)
    r = pack_cmd("build", "-o", P("r2l2"), L("tools"), "--pack", P("r2o"), "--rw", "/w=" + W, "--hide", "/w/a/secret")
    check("sec N-1 r2 H-1: outer --rw /w/a=B, then --pack outer --rw /w=W --hide /w/a/secret: /w before /w/a",
          r.returncode == 0 and order(P("r2l2"), "/w", "/w/a", "/w/a/secret"), (r.returncode, r.stderr[-300:]))

    # H-1 (3): --at /w/a=A --rw /w=W --hide /w/a/secret (--at used to be written before every --rw)
    r = pack_cmd("build", "-o", P("r2l3"), "--base", "/", "--at", "/w/a=" + A, "--rw", "/w=" + W, "--hide",
                 "/w/a/secret")
    check("sec N-1 r2 H-1: --at /w/a=A --rw /w=W --hide /w/a/secret: /w before /w/a before the hide",
          r.returncode == 0 and order(P("r2l3"), "/w", "/w/a", "/w/a/secret"), (r.returncode, r.stderr[-300:]))

    # H-1 on an old pack.json (or a hand-edited one) in the bad order: pack run refuses it, nothing runs
    shutil.copytree(P("r2l1"), P("r2old")) if os.path.isdir(P("r2l1")) else os.makedirs(P("r2old"))

    def bad_order(j):
        ns = j["ns"]
        i = next(k for k, e in enumerate(ns) if e["dst"] == "/w")
        k = next(k for k, e in enumerate(ns) if e["dst"] == "/w/a")
        if i < k:
            ns[i], ns[k] = ns[k], ns[i]
    try:
        edit_json(P("r2old/pack.json"), bad_order)
        r = pack_cmd("run", P("r2old"), "--", "/bin/cat", "/w/a/secret")
    except (OSError, StopIteration, ValueError) as e:
        r = subprocess.CompletedProcess([], 99, "", repr(e))
    check("sec N-1 r2 H-1: a pack.json with --rw /w/a written before --rw /w (and the hide): pack run refused",
          refused(r, word="") and "SECRET" not in r.stdout, (r.returncode, r.stdout[-200:], r.stderr[-400:]))

    # H-1 in mount order, as the check sees it (parent entries first, then the child's): unit checks
    rw = lambda d, s: {"type": "bind", "src": s, "dst": d, "rw": True}  # noqa: E731
    hide = lambda d: {"type": "bind", "src": "/p/aos/hide-file", "dst": d}  # noqa: E731
    u1 = pk.deep_cover_problems([rw("/w/a", "/h/b"), rw("/w", "/h/w"), hide("/w/a/secret")],
                                places=[rw("/c", "/h/c")])
    u2 = pk.deep_cover_problems([{"type": "bind", "src": "/h/a", "dst": "/w/a"}, rw("/w", "/h/w")])
    u3 = pk.deep_cover_problems([rw("/w", "/h/w"), rw("/w/a", "/h/b"), hide("/w/a/secret")])
    check("sec N-1 r2 H-1: deep_cover_problems goes by mount order (the child's /w/a then /w then a hide at "
          "/w/a/secret refused; an entry hidden by a later one refused; shallow first is fine)",
          u1 and u2 and not u3, (u1, u2, u3))

    # H-1 and L-2 with --inside: --rw /c/a=/w --rw /c=/w --hide /c/a/x: /c first, the hide looked up in /w/x (the
    # place on top, /c/a); looked up through /c it would be /w/a/x, not there. (Was --rw /c/a=/w/x: aos-daemon's
    # nesting rule, main's 【擬】, refuses a child's source inside the parent's writable /w placed elsewhere.)
    build(P("r2par"), "--base", "/", L("hello"), "--rw", "/w=" + W)
    r = pack_cmd("build", "-o", P("r2k1"), "--inside", P("r2par"), "--rw", "/c/a=/w", "--rw", "/c=/w",
                 "--hide", "/c/a/x")
    check("sec N-1 r2 H-1, L-2: build --inside --rw /c/a=/w --rw /c=/w --hide /c/a/x: /c before /c/a, and the "
          "hide is made (looked up in /w/x, the place on top)",
          r.returncode == 0 and order(P("r2k1"), "/c", "/c/a", "/c/a/x"), (r.returncode, r.stderr[-300:]))

    # M-1: a layer symlink x -> /w/a; --rw /x/secret=B, --hide /x/secret, and the same in a child pack: refused
    sl = P("r2sl")
    os.makedirs(os.path.join(sl, ".aos", "decl", "aos"))
    open(os.path.join(sl, ".aos", "decl", "aos", "layer"), "w").close()
    with open(os.path.join(sl, ".aos", "description"), "w") as f:
        f.write("a symlink x -> /w/a (r2)\n")
    os.symlink("/w/a", os.path.join(sl, "x"))
    r1 = pack_cmd("build", "-o", P("r2m1"), "--base", "/", sl, "--rw", "/w=" + W, "--rw", "/x/secret=" + B)
    r2 = pack_cmd("build", "-o", P("r2m2"), "--base", "/", sl, "--rw", "/w=" + W, "--hide", "/x/secret")
    build(P("r2spar"), "--base", "/", sl, "--rw", "/w=" + W)
    r3 = pack_cmd("build", "-o", P("r2m3"), "--inside", P("r2spar"), "--hide", "/x/secret")
    check("sec N-1 r2 M-1: a DST or a hide through a symlink of the sky (layer x -> /w/a): --rw /x/secret, --hide "
          "/x/secret, --inside --hide /x/secret refused, no pack.json",
          all(refused(r, P(n + "/pack.json"), "symlink") for r, n in ((r1, "r2m1"), (r2, "r2m2"), (r3, "r2m3"))),
          [(r.returncode, r.stderr[-300:]) for r in (r1, r2, r3)])

    # L-1: the parent's --rw place: the advice is only --hide of the first-level folder, not an --rw with a host path
    r = pack_cmd("build", "-o", P("r2k2"), "--inside", P("r2par"), "--hide", "/w/a/secret")
    check("sec N-1 r2 L-1: build --inside --hide /w/a/secret (the parent's --rw /w): refused, advice --hide /w/a only",
          refused(r, P("r2k2/pack.json")) and "--hide /w/a" in r.stderr and "--rw /w/a=" not in r.stderr,
          (r.returncode, r.stderr[-400:]))

    # L-3: a child's first-level hide is still there at the parent's path: a note says so
    # (was --rw /c=/w/a --hide /c/secret: refused now by aos-daemon's nesting rule, main's 【擬】)
    r = pack_cmd("build", "-o", P("r2k3"), "--inside", P("r2par"), "--rw", "/c=/w", "--hide", "/c/a")
    check("sec N-1 r2 L-3: build --inside --rw /c=/w --hide /c/a builds with a note naming /w/a",
          r.returncode == 0 and "still at /w/a " in r.stdout + r.stderr and "note" in r.stdout + r.stderr,
          (r.returncode, r.stdout[-400:], r.stderr[-300:]))

    # L-4: a DST in pack.json that is not a normal absolute path (.., ., //, a trailing /): pack run refused
    build(P("r2n"), "--base", "/", L("hello"), "--rw", "/w=" + W, "--hide", "/w/x")
    bad = []
    for i, dst in enumerate(("/w/a/../x", "/w/./x", "/w//x", "/w/x/")):
        shutil.copytree(P("r2n"), P("r2n%d" % i))
        edit_json(P("r2n%d/pack.json" % i),
                  lambda j, dst=dst: [e.update(dst=dst) for e in j["ns"] if e["dst"] == "/w/x"])
        rr = pack_cmd("run", P("r2n%d" % i), "--", "/bin/true")
        if not refused(rr, word="normal"):
            bad.append((dst, rr.returncode, rr.stderr[-200:]))
    check("sec N-1 r2 L-4: a pack.json DST with .., ., // or a trailing / is refused at pack run", not bad, bad)


def n1r3_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """The second review of rule 10: M-1 (an --at/--rw DST or a hide through a symlink INSIDE a source folder, not an ns
    symlink entry: aos-daemon follows it and the cover lands deep in a writable place), L-1 (a hide that is a symlink
    in a writable place: refused, not only noted), L-2 (run_checks passes every extra entry), L-3 (the --rw advice says
    instead of, and rule 9 lines are not printed twice)."""
    def refused(r, made=None, word="symlink"):
        return r.returncode == 2 and no_tb(r) and word in r.stderr and not (made and os.path.lexists(made))

    W, X, Y, E = P("r3w"), P("r3x"), P("r3y"), P("r3e")
    for d in (W + "/deep/er", X, Y, E):
        os.makedirs(d)
    with open(W + "/deep/er/secret", "w") as f:
        f.write("SECRET-DEEP\n")
    os.symlink("deep/er", W + "/a")       # repro 1: a relative symlink in the --rw source
    os.symlink("/w/deep", X + "/l")       # repro 2: an absolute symlink in a read-only --at source
    r1 = pack_cmd("build", "-o", P("r3m1"), "--base", "/", "--rw", "/w=" + W, "--at", "/w/a=" + X)
    r2 = pack_cmd("build", "-o", P("r3m2"), "--base", "/", "--rw", "/w=" + W, "--at", "/d=" + X, "--at", "/d/l/er=" + Y)
    res = [(r1, "r3m1"), (r2, "r3m2")]
    if os.path.islink("/var/run"):  # repro 3: the host's /var/run -> ../run is inside the --base / bind of /var
        r3 = pack_cmd("build", "-o", P("r3m3"), "--base", "/", "--rw", "/run=" + W, "--at",
                      "/var/run/user/1000=" + E)
        res.append((r3, "r3m3"))
    check("sec N-1 r3 M-1: a DST through a symlink inside a source folder (W/a -> deep/er under --rw /w=W; X/l -> /w/deep "
          "in an --at source; the host's /var/run -> ../run under --base /): build refused, no pack.json",
          all(refused(r, P(n + "/pack.json")) for r, n in res), [(r.returncode, r.stderr[-300:]) for r, _ in res])

    # M-1 at run: built fine (W2/a a folder), then W2/a becomes a symlink: pack run refused before anything runs
    W2 = P("r3w2")
    os.makedirs(W2 + "/a")
    os.makedirs(W2 + "/deep/er")
    with open(W2 + "/deep/er/secret", "w") as f:
        f.write("SECRET-DEEP2\n")
    r = pack_cmd("build", "-o", P("r3m4"), "--base", "/", "--rw", "/w=" + W2, "--at", "/w/a=" + X)
    ok = r.returncode == 0
    if ok:
        os.rmdir(W2 + "/a")
        os.symlink("deep/er", W2 + "/a")
        rr = pack_cmd("run", P("r3m4"), "--", "/bin/cat", "/w/deep/er/secret")
    check("sec N-1 r3 M-1: a source folder that got a symlink after build (W/a -> deep/er): pack run refused, nothing ran",
          ok and refused(rr) and "SECRET" not in rr.stdout, (r.returncode, r.stderr[-200:], ok and rr.stderr[-300:]))

    # L-1: a hide that is a symlink in a writable place (first level): refused (the proc can repoint it anyway)
    W3 = P("r3w3")
    os.makedirs(W3 + "/real")
    os.symlink("real", W3 + "/ln")
    r = pack_cmd("build", "-o", P("r3l1"), "--base", "/", "--rw", "/w=" + W3, "--hide", "/w/ln")
    check("sec N-1 r3 L-1: --rw /w=W --hide /w/ln (W/ln a symlink): refused, no pack.json",
          refused(r, P("r3l1/pack.json")), (r.returncode, r.stderr[-300:]))

    # L-2: run_checks gives every extra entry (a tmpfs too) to the rule 10 check
    W4 = P("r3w4")
    os.makedirs(W4 + "/a")
    build(P("r3l2"), "--base", "/", L("hello"), "--rw", "/w=" + W4)
    try:
        pk.run_checks(load(P("r3l2")), P("r3l2"), P("r3tmp"), "r3", extra_ns=[{"type": "tmpfs", "dst": "/w/a/b"}])
        got = "not refused"
    except pk.PackError as e:
        got = str(e)
    check("sec N-1 r3 L-2: run_checks with an extra tmpfs at /w/a/b (2 levels below --rw /w): refused",
          "first level" in got, got[-300:])

    # L-3: the advice says "instead of" (an added --rw nested in the first one breaks rule 9); rule 9 lines once
    W5 = P("r3w5")
    os.makedirs(W5 + "/a")
    ra = pack_cmd("build", "-o", P("r3l3"), "--base", "/", "--rw", "/w=" + W5, "--hide", "/w/a/secret")
    rb = pack_cmd("build", "-o", P("r3l3b"), "--base", "/", "--rw", "/w=" + W5, "--rw", "/w/a=" + W5 + "/a",
                  "--hide", "/w/a/secret")
    lines = [l for l in rb.stderr.splitlines() if l.startswith("  ")]
    check("sec N-1 r3 L-3: the --rw advice says 'instead of --rw /w=W'; rule 9 does not print a line twice",
          refused(ra, word="instead of --rw /w=") and rb.returncode == 2 and lines and len(lines) == len(set(lines)),
          (ra.stderr[-300:], rb.stderr[-600:]))


def n1r4_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """The third review of rule 10: L-1 (a hide does not cover another path of the same folder: said at build), L-2 (a
    hide under another hide: dropped with a note, the pack starts), L-3 (a child's --rw SRC through a symlink in the
    parent's sky: refused at build --inside and at run --in)."""
    envd = dict(os.environ, AOS_ROOT=x.d.dir)

    def notes(out):
        try:
            with open(os.path.join(out, ".aos", "pack", "notes")) as f:
                return f.read()
        except OSError:
            return ""

    # L-1: --rw /w=W --rw /w2=W --hide /w/secret: /w2/secret is the same folder, not hidden; a note says so
    W = P("r4w")
    os.makedirs(W + "/secret")
    os.makedirs(W + "/d1/sub")
    r = pack_cmd("build", "-o", P("r4l1"), "--base", "/", "--rw", "/w=" + W, "--rw", "/w2=" + W, "--hide", "/w/secret")
    n = notes(P("r4l1"))
    check("sec N-1 r4 L-1: --rw /w=W --rw /w2=W --hide /w/secret: builds, a note names /w2/secret (not hidden)",
          r.returncode == 0 and "/w2/secret" in n and "not hidden" in n, (r.returncode, r.stderr[-300:], n))
    # the child: --inside P --rw /c=/w --hide /w/d1: /c/d1 is the same folder
    build(P("r4par"), "--base", "/", L("hello"), "--rw", "/w=" + W)
    r = pack_cmd("build", "-o", P("r4kid"), "--inside", P("r4par"), "--rw", "/c=/w", "--hide", "/w/d1")
    n = notes(P("r4kid"))
    check("sec N-1 r4 L-1: child --inside P --rw /c=/w --hide /w/d1: builds, a note names /c/d1 (not hidden)",
          r.returncode == 0 and "/c/d1" in n and "not hidden" in n, (r.returncode, r.stderr[-300:], n))

    # L-2: --hide /w/a --hide /w/a/b: the deeper one is dropped (with a note), and the pack starts
    W2 = P("r4w2")
    os.makedirs(W2 + "/a/b")
    r = pack_cmd("build", "-o", P("r4l2"), "--base", "/", L("hello"), "--rw", "/w=" + W2, "--hide", "/w/a",
                 "--hide", "/w/a/b")
    ok = r.returncode == 0
    dsts = [e["dst"] for e in load(P("r4l2"))["ns"]] if ok else []
    rr = pack_cmd("run", P("r4l2"), "--", "/bin/ls", "-A", "/w/a") if ok else None
    check("sec N-1 r4 L-2: --hide /w/a --hide /w/a/b: /w/a/b dropped with a note, the pack starts (/w/a empty)",
          ok and "/w/a/b" not in dsts and "/w/a" in dsts and "/w/a/b" in notes(P("r4l2")) and rr.returncode == 0
          and rr.stdout.strip() == "", (r.returncode, r.stderr[-300:], dsts, rr and (rr.returncode, rr.stderr[-300:])))

    # L-3 at build --inside: the child's --rw SRC goes through a symlink in the parent's writable source
    W3 = P("r4w3")
    os.makedirs(W3 + "/real")
    os.makedirs(W3 + "/x")
    os.symlink("real", W3 + "/ln")
    build(P("r4par3"), "--base", "/", L("hello"), "--rw", "/w=" + W3)
    r = pack_cmd("build", "-o", P("r4l3"), "--inside", P("r4par3"), "--rw", "/c=/w/ln")
    check("sec N-1 r4 L-3: child --rw /c=/w/ln (W/ln a symlink in the parent's --rw source): build --inside refused",
          r.returncode == 2 and no_tb(r) and "symlink" in r.stderr and not os.path.lexists(P("r4l3/pack.json")),
          (r.returncode, r.stderr[-300:]))
    # L-3 at run --in: built fine (/w/x a folder), then W/x becomes a symlink: run --in refused, nothing ran
    # (pinned where it shows, --rw /w/x=/w/x: aos-daemon's nesting rule, main's 【擬】, refuses /c=/w/x)
    build(P("r4kid3"), "--inside", P("r4par3"), "--rw", "/w/x=/w/x")
    os.rmdir(W3 + "/x")
    os.symlink("real", W3 + "/x")
    path, _ = pk.proc_config(load(P("r4par3")), "r4par3", ["/usr/bin/sleep", "600"], "/", P(""))
    x.d.ctl("start " + path)
    t_end = time.monotonic() + 10
    while (x.d.read("r4par3", "state") or "").strip() != "alive" and time.monotonic() < t_end:
        time.sleep(0.01)
    try:
        r = pack_cmd("run", P("r4kid3"), "--reuse", "--in", "r4par3", "--name", "r4kid3", "--", "/bin/echo", "RAN",
                     env=envd)
    finally:
        try:
            x.d.ctl("kill r4par3 KILL")
            x.d.wait_dead("r4par3", 5)
            x.d.ctl("forget -k r4par3")
        except pk.PackError:
            pass
    check("sec N-1 r4 L-3: child --rw /w/x=/w/x, then W/x becomes a symlink: run --in refused by the tool, nothing ran",
          r.returncode == 2 and no_tb(r) and "symlink" in r.stderr and "RAN" not in r.stdout
          and "StartFailed" not in r.stderr,  # the tool says it, not only aos-daemon (it refuses too: O_NOFOLLOW)
          (r.returncode, r.stdout[-200:], r.stderr[-300:]))


def round6_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """Round 6 (sixth re-review of e7d949474), the lows that were fixed: L-1 (a lone surrogate, a NUL, very deep JSON:
    a pack: error line, not a traceback), L-2 (an outer pack's static hide with a newline), L-3 (R/file/ with a
    trailing slash: ENOTDIR), L-4 (pack show escapes control characters)."""
    def refused(r):
        return r.returncode == 2 and no_tb(r) and "pack: error" in r.stderr

    # L-1: a lone surrogate in an outer build.json's packs entry (build --pack)
    o = P("r6o1")
    build(o, L("hello"))
    edit_json(o + "/.aos/pack/build.json", lambda j: j.update(packs=["/x\ud800"]))
    r1 = pack_cmd("build", "-o", P("r6i1"), L("tools"), "--pack", o)
    # L-1: a NUL in pack.json's inside (pack run --reuse --in)
    k = P("r6k")
    build(k, L("hello"))
    edit_json(k + "/pack.json", lambda j: j.update(inside="/x\0y"))
    r2 = pack_cmd("run", k, "--reuse", "--in", "par", "--", "/bin/true", env=dict(os.environ, AOS_ROOT=x.d.dir))
    # L-1: very deep JSON in pack.json (pack show) and in an outer build.json (build --pack)
    dp = P("r6d")
    build(dp, L("hello"))
    with open(dp + "/pack.json", "w") as f:
        f.write("[" * 200000 + "]" * 200000)
    r3 = pack_cmd("show", dp)
    o2 = P("r6o2")
    build(o2, L("hello"))
    with open(o2 + "/.aos/pack/build.json", "w") as f:
        f.write("[" * 200000 + "]" * 200000)
    r4 = pack_cmd("build", "-o", P("r6i2"), L("tools"), "--pack", o2)
    check("sec L-1 (round 6): a lone surrogate in an outer packs entry, a NUL in inside, very deep JSON (pack.json, "
          "build.json): a pack: error line, no traceback, no pack.json",
          all(refused(r) for r in (r1, r2, r3, r4)) and not os.path.lexists(P("r6i1/pack.json"))
          and not os.path.lexists(P("r6i2/pack.json")),
          [(r.returncode, r.stderr[-200:]) for r in (r1, r2, r3, r4)])

    # L-2: an outer pack's static hide with a newline (or not absolute)
    res = []
    for i, h in enumerate(("/etc/x\nextra line", "etc/x")):
        o = P("r6h%d" % i)
        build(o, L("hello"))
        edit_json(o + "/.aos/pack/build.json", lambda j, h=h: j["static"][0].update(hide=[h]))
        r = pack_cmd("build", "-o", P("r6hi%d" % i), L("tools"), "--pack", o)
        res.append((r, os.path.lexists(P("r6hi%d/pack.json" % i))))
    check("sec L-2 (round 6): an outer build.json's static hide with a newline, or not absolute: build --pack refused",
          all(refused(r) and not made for r, made in res), [(r.returncode, made, r.stderr[-200:]) for r, made in res])

    # L-3: R/file/ (a trailing slash after a file) is ENOTDIR, as the kernel; R/dir/ and a not-there R/new/ still walk
    os.makedirs(P("r6f/dir"))
    open(P("r6f/file"), "w").close()
    os.symlink("file", P("r6f/lnk"))
    bad, ok = [], []
    for q in ("r6f/file/", "r6f/lnk/", "r6f/file/."):
        try:
            pk.walk_path(P(q))
            bad.append(q)
        except pk.PackError:
            pass
    for q, want in (("r6f/dir/", P("r6f/dir")), ("r6f/new/", P("r6f/new")), ("r6f/file", P("r6f/file"))):
        try:
            got = pk.walk_path(P(q))[1]
        except pk.PackError as e:
            got = str(e)
        if os.path.realpath(got) != os.path.realpath(want):
            ok.append((q, got))
    check("sec L-3 (round 6): walk_path refuses R/file/, R/symlink-to-file/ (ENOTDIR); R/dir/, R/new/ and R/file walk",
          not bad and not ok, (bad, ok))

    # L-4: pack show escapes control characters from the pack's files (an ESC in the description, in aos/notes)
    sp = P("r6s")
    build(sp, L("hello"))
    edit_json(sp + "/pack.json", lambda j: j.update(description="evil \x1b[2J\x07 desc\tok"))
    with open(sp + "/.aos/pack/notes", "a") as f:
        f.write("note \x1b]0;title\x07 here\n")
    rs = pack_cmd("show", sp)
    check("sec L-4 (round 6): pack show writes control characters as escapes (\\x1b), keeps tab",
          rs.returncode == 0 and "\x1b" not in rs.stdout and "\x07" not in rs.stdout and "\\x1b[2J" in rs.stdout
          and "\\x1b]0;title" in rs.stdout and "desc\tok" in rs.stdout, (rs.returncode, rs.stdout[:300], rs.stderr[-200:]))


def n1_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """N-1 (third re-review; the user 11-29 ~17:22 chose 乙): a cover (hide, --at, a nested --rw, any ns entry) two or
    more levels below a writable --rw place is refused: the proc can rename the folder above it, and the next run puts
    the cover on a new empty folder. At the first level the cover is the mount point itself (rename: EBUSY)."""
    def refused(r, made=None):
        return r.returncode == 2 and no_tb(r) and "first level" in r.stderr and not (made and os.path.lexists(made))

    W = P("n1w")
    os.makedirs(W + "/a")
    for f in ("a/secret", "secret"):
        with open(os.path.join(W, f), "w") as fh:
            fh.write("SECRET-N1\n")
    src = P("n1src")
    os.makedirs(src)

    # the reproduction from the review: --rw /w=W --hide /w/a/secret
    r = pack_cmd("build", "-o", P("n1a"), "--base", "/", L("hello"), "--rw", "/w=" + W, "--hide", "/w/a/secret")
    check("sec N-1: --rw /w=W --hide /w/a/secret (two levels below the writable place): build refused, no pack.json; "
          "the message says how (--rw /w/a=..., or --hide /w/a)",
          refused(r, P("n1a/pack.json")) and "--rw /w/a=" in r.stderr and "--hide /w/a" in r.stderr,
          (r.returncode, r.stderr[-600:]))
    RECORD["n1_build_error"] = r.stderr.strip()

    # the same through a layer's .aos/hide
    lay = P("n1layer")
    os.makedirs(os.path.join(lay, ".aos", "decl", "aos"))
    open(os.path.join(lay, ".aos", "decl", "aos", "layer"), "w").close()
    with open(os.path.join(lay, ".aos", "description"), "w") as f:
        f.write("hides /w/a/secret (n1)\n")
    with open(os.path.join(lay, ".aos", "hide"), "w") as f:
        f.write("/w/a/secret\n")
    r = pack_cmd("build", "-o", P("n1b"), "--base", "/", lay, "--rw", "/w=" + W)
    check("sec N-1: the same hide from a layer's .aos/hide: build refused, no pack.json",
          refused(r, P("n1b/pack.json")), (r.returncode, r.stderr[-400:]))

    # through an outer pack: its --rw with an inner --hide; and an older outer pack whose build.json has the deep hide
    build(P("n1o"), "--base", "/", L("hello"), "--rw", "/w=" + W, "--hide", "/w/secret")
    r1 = pack_cmd("build", "-o", P("n1c"), L("tools"), "--pack", P("n1o"), "--hide", "/w/a/secret")
    shutil.copytree(P("n1o"), P("n1o2"))
    edit_json(P("n1o2/.aos/pack/build.json"), lambda j: j.update(hide=[{"path": "/w/a/secret", "from": None}]))
    r2 = pack_cmd("build", "-o", P("n1d"), L("tools"), "--pack", P("n1o2"))
    check("sec N-1: through an outer pack (its --rw, an inner --hide; an outer build.json with the deep hide): build "
          "refused, no pack.json", refused(r1, P("n1c/pack.json")) and refused(r2, P("n1d/pack.json")),
          [(r.returncode, r.stderr[-300:]) for r in (r1, r2)])

    # an old pack (made before this check) with the deep hide in its pack.json: pack run refuses it, run_in too
    shutil.copytree(P("n1o"), P("n1old"))

    def deepen(j):
        for e in j["ns"]:
            if e["dst"] == "/w/secret":
                e["dst"] = "/w/a/secret"
    edit_json(P("n1old/pack.json"), deepen)
    r = pack_cmd("run", P("n1old"), "--", "/bin/cat", "/w/a/secret")
    try:
        got = x.run(P("n1old"), "cat /w/a/secret")
        why = None
    except pk.PackError as e:
        got, why = None, str(e)
    check("sec N-1: an old pack.json with a cover two levels below its --rw place: pack run refused (nothing run), "
          "run_in too", refused(r) and "SECRET" not in r.stdout and got is None and why and "first level" in why,
          (r.returncode, r.stdout[-200:], r.stderr[-400:], got and got["out"], why))

    # the first level still works, and the proc cannot rename the cover's mount point (EBUSY)
    build(P("n1ok"), "--base", "/", L("hello"), "--rw", "/w=" + W, "--hide", "/w/secret")
    r = x.run(P("n1ok"), "printf 'got=[%s]\\n' \"$(cat /w/secret)\"; mv /w/secret /w/moved 2>&1; ls /w")
    check("sec N-1: --hide /w/secret (the first level of --rw /w) still builds and hides; mv of it fails (busy)",
          "got=[]" in r["out"] and "busy" in r["out"].lower() and "moved" not in r["out"].split("busy")[-1], r)

    # other covers: --at and a second --rw inside an --rw place; first level fine, deeper refused
    ra = pack_cmd("build", "-o", P("n1e"), "--base", "/", "--rw", "/w=" + W, "--at", "/w/a/live=" + src)
    rb = pack_cmd("build", "-o", P("n1f"), "--base", "/", "--rw", "/w=" + W, "--rw", "/w/a/b=" + src)
    rc = pack_cmd("build", "-o", P("n1g"), "--base", "/", "--rw", "/w=" + W, "--at", "/w/live=" + src)
    rd = pack_cmd("build", "-o", P("n1h"), "--base", "/", "--rw", "/w/a=" + W + "/a", "--hide", "/w/a/secret")
    check("sec N-1: --at /w/a/live and --rw /w/a/b inside --rw /w refused; --at /w/live and the fix "
          "(--rw /w/a=W/a --hide /w/a/secret) build",
          refused(ra, P("n1e/pack.json")) and refused(rb, P("n1f/pack.json")) and rc.returncode == 0
          and rd.returncode == 0, [(r.returncode, r.stderr[-300:]) for r in (ra, rb, rc, rd)])

    # the pack's own /tmp (a fresh tmpfs every start) is not a writable place in this sense: a deep --at there builds
    r = pack_cmd("build", "-o", P("n1t"), "--base", "/", "--at", "/tmp/x/y/live=" + src)
    check("sec N-1: --at /tmp/x/y/live (under the pack's own fresh /tmp, not an --rw place) still builds",
          r.returncode == 0, r.stderr[-300:])

    # --inside: the parent's --rw places and the child's own count the same way
    build(P("n1par"), "--base", "/", L("hello"), "--rw", "/w=" + W)
    k1 = pack_cmd("build", "-o", P("n1k1"), "--inside", P("n1par"), "--hide", "/w/a/secret")
    k2 = pack_cmd("build", "-o", P("n1k2"), "--inside", P("n1par"), "--rw", "/x=/w", "--hide", "/x/a/secret")
    k3 = pack_cmd("build", "-o", P("n1k3"), "--inside", P("n1par"), "--hide", "/w/secret")
    check("sec N-1: build --inside: a hide two levels below the parent's --rw place, or below the child's own --rw, "
          "refused; the first level builds",
          refused(k1, P("n1k1/pack.json")) and refused(k2, P("n1k2/pack.json")) and k3.returncode == 0,
          [(r.returncode, r.stderr[-300:]) for r in (k1, k2, k3)])

    # run --in: an old child pack.json with the deep hide is refused against the running parent's sky (ns.json)
    shutil.copytree(P("n1k3"), P("n1k4"))
    edit_json(P("n1k4/pack.json"), lambda j: [e.update(dst="/w/a/secret") for e in j["ns"] if e["dst"] == "/w/secret"])
    path, _ = pk.proc_config(load(P("n1par")), "n1par", ["/usr/bin/sleep", "600"], "/", x.tmp)
    x.d.ctl("start " + path)
    t_end = time.monotonic() + 10
    while (x.d.read("n1par", "state") or "").strip() != "alive" and time.monotonic() < t_end:
        time.sleep(0.01)
    got = why = None
    try:
        got = pk.run_in(x.d, load(P("n1k4")), ["/bin/cat", "/w/a/secret"], "n1kid", tmp=x.tmp, timeout=10,
                        inside="n1par", pack_dir=P("n1k4"))
    except pk.PackError as e:
        why = str(e)
    finally:
        try:
            x.d.ctl("kill n1par KILL")
            x.d.wait_dead("n1par", 5)
            x.d.ctl("forget -k n1par")
        except pk.PackError:
            pass
    check("sec N-1: pack run --in with an old child pack.json whose hide is two levels below the parent's --rw place: "
          "refused", got is None and why and "first level" in why, (got and got["out"], why))


def round3_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """Round 3 (re-review of 6f81da483), N-2..N-5 folded into one rule: no path the tool trusts may be under, be, or
    hold a writable source of the pack; symlinks resolved hop by hop. Plus the lows L-i, L-iii, L-iv."""
    def refused(r):
        return r.returncode == 2 and no_tb(r)

    # N-2: an --rw source inside an outer --pack folder, or inside a layer's .aos
    build(P("n2outer"), L("hello"))
    shutil.copytree(L("hello"), P("n2lay"), symlinks=True)
    ra = pack_cmd("build", "-o", P("n2a"), "--base", "/", L("tools"), "--pack", P("n2outer"),
                  "--rw", "/o=" + P("n2outer/aos"))
    rb = pack_cmd("build", "-o", P("n2b"), "--base", "/", P("n2lay"), "--rw", "/x=" + P("n2lay/.aos"))
    rc = pack_cmd("build", "-o", P("n2c"), "--base", "/", P("n2lay"), "--rw", "/x=" + P("n2lay"))
    check("sec N-2: an --rw source inside an outer --pack folder, inside a layer's .aos, or a layer root itself: build "
          "refused, no pack.json", all(refused(r) for r in (ra, rb, rc))
          and not any(os.path.lexists(P(n + "/pack.json")) for n in ("n2a", "n2b", "n2c")),
          [(r.returncode, r.stderr[-200:]) for r in (ra, rb, rc)])

    # N-3: chained symlinks: l1 (outside the rw source) -> proj/l2 (inside) -> store
    os.makedirs(P("n3proj"))
    os.makedirs(P("n3store/sub"))
    os.symlink(P("n3store"), P("n3proj/l2"))
    os.symlink(P("n3proj/l2"), P("n3l1"))
    ro = pack_cmd("build", "-o", P("n3l1/A"), "--base", "/", L("hello"), "--rw", "/w=" + P("n3proj"))
    rat = pack_cmd("build", "-o", P("n3B"), "--base", "/", L("hello"), "--rw", "/w=" + P("n3proj"),
                   "--at", "/d=" + P("n3l1/sub"))
    check("sec N-3: OUT and an --at source named through a chain of symlinks whose second link sits in the --rw source: "
          "build refused, no pack.json", refused(ro) and refused(rat) and not os.path.lexists(P("n3store/A/pack.json"))
          and not os.path.lexists(P("n3B/pack.json")), (ro.returncode, ro.stderr[-200:], rat.returncode, rat.stderr[-200:]))

    # N-4: every other path argument named through a symlink inside an --rw source
    os.makedirs(P("n4proj"))
    for n in ("data", "rwdir", "basedir"):
        os.makedirs(P("n4" + n))
    shutil.copytree(L("hello"), P("n4lay"), symlinks=True)
    build(P("n4outer"), L("tools"))
    build(P("n4par"), "--base", "/", L("hello"), "--rw", "/w=" + P("n4proj"))
    for link, target in (("datalink", "n4data"), ("rwlink", "n4rwdir"), ("laylink", "n4lay"), ("baselink", "n4basedir"),
                         ("packlink", "n4outer"), ("parlink", "n4par")):
        os.symlink(P(target), P("n4proj/" + link))
    W = ["--rw", "/w=" + P("n4proj")]
    n4 = {"--at": pack_cmd("build", "-o", P("n4a"), "--base", "/", L("hello"), "--at", "/d=" + P("n4proj/datalink"), *W),
          "--rw": pack_cmd("build", "-o", P("n4b"), "--base", "/", L("hello"), "--rw", "/r=" + P("n4proj/rwlink"), *W),
          "layer": pack_cmd("build", "-o", P("n4c"), "--base", "/", P("n4proj/laylink"), *W),
          "--base": pack_cmd("build", "-o", P("n4d"), "--base", P("n4proj/baselink"), L("hello"), *W),
          "--pack": pack_cmd("build", "-o", P("n4e"), "--base", "/", L("hello"), "--pack", P("n4proj/packlink"), *W),
          "--inside": pack_cmd("build", "-o", P("n4f"), "--inside", P("n4proj/parlink"))}
    made = [n for n in ("n4a", "n4b", "n4c", "n4d", "n4e", "n4f") if os.path.lexists(P(n + "/pack.json"))]
    check("sec N-4: --at, --rw, a layer DIR, --base, --pack, --inside named through a symlink in an --rw source: each "
          "build refused, no pack.json", all(refused(r) for r in n4.values()) and not made,
          ({k: (r.returncode, r.stderr[-160:]) for k, r in n4.items()}, made))

    # N-5: the tool's temp folder (TMPDIR) under the pack's --rw source: refused before the daemon starts
    os.makedirs(P("n5proj/tmpd"))
    build(P("n5"), "--base", "/", L("hello"), "--rw", "/w=" + P("n5proj"))
    r5 = pack_cmd("run", P("n5"), "--", "/bin/echo", "ran", env=dict(os.environ, TMPDIR=P("n5proj/tmpd")))
    r5ok = pack_cmd("run", P("n5"), "--", "/bin/echo", "ran-ok")
    check("sec N-5: pack run with TMPDIR under the pack's --rw source is refused (nothing runs); with a normal TMPDIR "
          "it runs", refused(r5) and "ran" not in r5.stdout and r5ok.returncode == 0 and r5ok.stdout == "ran-ok\n",
          (r5.returncode, r5.stderr[-200:], r5ok.returncode, r5ok.stderr[-200:]))

    # L-i: a top-level run's stdout is read at most OUT_MAX bytes (as --in)
    build(P("li"), "--base", "/", L("hello"))
    r = x.run(P("li"), "head -c %d /dev/zero | tr '\\0' a" % (pk.OUT_MAX + (1 << 20)), timeout=60)
    check("sec L-i: a top-level run's stdout is cut at OUT_MAX with a note", len(r["out"]) <= pk.OUT_MAX + 100
          and "output cut" in r["out"], (len(r["out"]), r["out"][-80:]))

    # L-iii: a refused build leaves no OUT (or OUT/.aos, OUT/aos) behind; a refused rebuild leaves the old pack as it was
    # (T4, 11-30: the pack info is in OUT/.aos/pack, OUT/aos is a symlink to it)
    rr = pack_cmd("build", "-o", P("l3new"), L("hello"), "--env", "bad")
    build(P("l3old"), L("hello"), "--desc", "old one")
    before = (open(P("l3old/pack.json")).read(), open(P("l3old/.aos/pack/description")).read(),
              sorted(os.listdir(P("l3old/.aos/pack"))), sorted(os.listdir(P("l3old/.aos"))))
    rr2 = pack_cmd("build", "-o", P("l3old"), L("tools"), "--desc", "new one", "--env", "bad")
    after = (open(P("l3old/pack.json")).read(), open(P("l3old/.aos/pack/description")).read(),
             sorted(os.listdir(P("l3old/.aos/pack"))), sorted(os.listdir(P("l3old/.aos"))))
    check("sec L-iii: a refused build makes no OUT/.aos or OUT/aos; a refused rebuild leaves the old pack.json and .aos/ "
          "as they were",
          refused(rr) and not os.path.lexists(P("l3new/aos")) and not os.path.lexists(P("l3new/.aos")) and refused(rr2)
          and before == after and sorted(os.listdir(P("l3old"))) == [".aos", "aos", "pack.json"],
          (rr.returncode, os.path.lexists(P("l3new/aos")), before == after, os.listdir(P("l3old"))))

    # L-iv: a pack.json root_size that is not a size is refused
    build(P("l4"), L("hello"))
    edit_json(P("l4/pack.json"), lambda j: j.update(root_size="1g; x"))
    r4 = pack_cmd("show", P("l4"))
    check("sec L-iv: a pack.json root_size that is not a size is refused", refused(r4) and "root_size" in r4.stderr,
          (r4.returncode, r4.stderr[-200:]))


def round4_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """Round 4 (re-review of 02f7c2a15): rule 9 reads "a trusted path never passes through a writable source (.. too)";
    M-A (.. walked lexically), M-B (an outer pack's recorded paths), L-1 (the tool's own folder), L-3, L-4."""
    def refused(r):
        return r.returncode == 2 and no_tb(r)

    # M-A: OUT given as W/build/../../packs/out: lexically outside W, but it passes through W/build
    W = P("mw")
    os.makedirs(W + "/build")
    os.makedirs(P("mpacks"))
    ra = pack_cmd("build", "-o", W + "/build/../../mpacks/a", "--base", "/", L("hello"), "--rw", "/w=" + W)
    ra_made = os.path.lexists(P("mpacks/a/pack.json"))
    # the attack: a pack built at the plain path; the proc turns /w/build into a symlink to W/x/y and puts its own
    # pack.json at W/mpacks/a, which `pack run W/build/../../mpacks/a` would then load
    build(P("mpacks/a"), "--base", "/", L("hello"), "--rw", "/w=" + W)
    os.makedirs(W + "/x/y")
    os.makedirs(W + "/mpacks/a")
    shutil.copy(P("mpacks/a/pack.json"), W + "/mpacks/a/pack.json")
    edit_json(W + "/mpacks/a/pack.json", lambda j: j.update(description="the proc's own pack.json"))
    os.rmdir(W + "/build")
    os.symlink(W + "/x/y", W + "/build")
    rr = pack_cmd("run", W + "/build/../../mpacks/a", "--", "/bin/echo", "ran-ma")
    check("sec M-A: OUT given with .. through a folder in the --rw source: build refused (no pack.json); pack run "
          "through a .. path the proc can repoint, the planted pack.json still listing the --rw: refused, nothing runs",
          refused(ra) and not ra_made and refused(rr) and "ran-ma" not in rr.stdout,
          (ra.returncode, ra.stderr[-200:], rr.returncode, rr.stdout[-100:], rr.stderr[-200:]))
    # KNOWN M-1 (round 5, open, the decision is the user's): pack run takes the writable list from the pack.json it
    # reaches; the proc's planted pack.json simply leaves the --rw entry out, so nothing is writable to check against
    # and the run goes ahead. This check asserts the CURRENT behaviour (it runs); it is not a fix. Until decided: run a
    # pack only by the same path it was built with, never through a folder a pack can write.
    edit_json(W + "/mpacks/a/pack.json", lambda j: j.update(ns=[e for e in j["ns"] if not e.get("rw")]))
    rk = pack_cmd("run", W + "/build/../../mpacks/a", "--", "/bin/echo", "ran-m1")
    RECORD["known_m1"] = (rk.returncode, rk.stdout[-100:], rk.stderr[-200:])
    check("sec KNOWN M-1 (open, not fixed): the planted pack.json without the --rw entry, run through the same .. path: "
          "pack run still goes ahead (current behaviour asserted; the rule for the user is in README)",
          rk.returncode == 0 and "ran-m1" in rk.stdout, RECORD["known_m1"])

    # M-A: a symlink (outside W) whose target walks through W/sub and back out with ..
    W2 = P("mw2")
    os.makedirs(W2 + "/sub")
    os.makedirs(P("mdata"))
    os.symlink(W2 + "/sub/../../mdata", P("mlink"))
    rl = pack_cmd("build", "-o", P("mb1"), "--base", "/", L("hello"), "--rw", "/w=" + W2, "--at", "/d=" + P("mlink"))
    # M-A: .. after a name that is not there (W2/missing/../../mdata)
    rm = pack_cmd("build", "-o", P("mb2"), "--base", "/", L("hello"), "--rw", "/w=" + W2,
                  "--at", "/d=" + W2 + "/missing/../../mdata")
    rm2 = pack_cmd("build", "-o", P("mnot/missing/../mb3"), "--base", "/", L("hello"))
    check("sec M-A: a link target that goes through a folder of the --rw source and back out with .., and .. after a "
          "missing name: build refused, no pack.json",
          refused(rl) and refused(rm) and refused(rm2)
          and not any(os.path.lexists(P(n + "/pack.json")) for n in ("mb1", "mb2", "mb3")),
          [(r.returncode, r.stderr[-200:]) for r in (rl, rm, rm2)])

    # M-A cross-check (also L-2): /proc/<pid>/root/... of a process with its own mounts reads as "/" but is not the
    # host's folder there: the given path and the walked one are not the same file
    os.makedirs(P("mns/x"))
    sl = None
    try:
        sl = subprocess.Popen(["unshare", "-Urm", "sh", "-c", 'mount -t tmpfs t "$1" && mkdir "$1/x" && echo ok '
                               '&& exec sleep 60', "sh", P("mns")], stdout=subprocess.PIPE, text=True)
        ok = sl.stdout.readline().strip() == "ok"
        given = "/proc/%d/root%s/x" % (sl.pid, P("mns"))
        rx = pack_cmd("build", "-o", P("mb4"), "--base", "/", L("hello"), "--at", "/d=" + given) if ok else None
    finally:
        if sl:
            sl.kill()
            sl.wait()
    check("sec M-A: a path whose walked end is another file than the path itself (/proc/<pid>/root of other mounts): "
          "build refused", rx is not None and refused(rx) and not os.path.lexists(P("mb4/pack.json")),
          rx and (rx.returncode, rx.stderr[-200:]))

    # M-B: an outer pack's recorded --at and --rw sources turned into symlinks after it was built
    for n in ("bdata", "brw", "bsecret", "bsecret2"):
        os.makedirs(P(n))
    build(P("bouter"), "--base", "/", L("hello"), "--at", "/d=" + P("bdata"), "--rw", "/w=" + P("brw"))
    os.rename(P("bdata"), P("bdata.old"))
    os.symlink(P("bsecret"), P("bdata"))
    r1 = pack_cmd("build", "-o", P("bin1"), L("tools"), "--pack", P("bouter"))
    os.unlink(P("bdata"))
    os.rename(P("bdata.old"), P("bdata"))
    os.rename(P("brw"), P("brw.old"))
    os.symlink(P("bsecret2"), P("brw"))
    r2 = pack_cmd("build", "-o", P("bin2"), L("tools"), "--pack", P("bouter"))
    check("sec M-B: an outer pack's recorded --at source, and --rw source, that became a symlink: build --pack refused, "
          "no pack.json", refused(r1) and refused(r2)
          and not os.path.lexists(P("bin1/pack.json")) and not os.path.lexists(P("bin2/pack.json")),
          [(r.returncode, r.stderr[-200:]) for r in (r1, r2)])

    # L-1: the tool's own folder under an --rw source
    os.makedirs(P("ltool/bin"))
    shutil.copy(C.PACK, P("ltool/bin/pack"))
    env = dict(os.environ, AOS_DAEMON_BIN=pk.DAEMON_BIN)
    rt = subprocess.run([sys.executable, P("ltool/bin/pack"), "build", "-o", P("lt1"), "--base", "/", L("hello"),
                         "--rw", "/w=" + P("ltool")], capture_output=True, text=True, timeout=20, env=env)
    check("sec L-1: the tool's own folder under an --rw source: build refused, no pack.json",
          refused(rt) and not os.path.lexists(P("lt1/pack.json")), (rt.returncode, rt.stderr[-200:]))

    # L-3: pack.json a FIFO: refused, no hang
    os.makedirs(P("lfifo"))
    os.mkfifo(P("lfifo/pack.json"))
    rf = pack_cmd("show", P("lfifo"))
    check("sec L-3: a pack.json that is a FIFO: pack show refused, no hang", refused(rf), (rf.returncode, rf.stderr[-200:]))

    # L-4: a planted OUT/.pack.json.tmp symlink is not followed on a rebuild
    build(P("ltmp"), L("hello"))
    with open(P("ltarget"), "w") as f:
        f.write("keep\n")
    os.symlink(P("ltarget"), P("ltmp/.pack.json.tmp"))
    rb = pack_cmd("build", "-o", P("ltmp"), L("tools"))
    check("sec L-4: a planted OUT/.pack.json.tmp symlink: the rebuild does not write through it, pack.json is a file",
          open(P("ltarget")).read() == "keep\n" and not os.path.islink(P("ltmp/pack.json")),
          (rb.returncode, rb.stderr[-200:], open(P("ltarget")).read()[:80], os.path.islink(P("ltmp/pack.json"))))


def round5_tests(x, P, L, pack_cmd, edit_json, no_tb):
    """Round 5 (re-review of 164a51365): M-2 (an --rw source that passes through itself), L-1 (pack show and an aos
    symlink), L-2 (an outer build.json's from/base_from/packs), L-3 (a file in the middle of a path), L-4 (an lstat
    error other than "not there"), L-5 (an OSError is a pack: error line)."""
    def refused(r):
        return r.returncode == 2 and no_tb(r)

    # M-2: --rw /w=R/W/sub/.. (really R/W) passes through R/W/sub, a folder of that very source: the proc can turn
    # W/sub into a symlink and the next build records wherever it points as writable
    W = P("r5w")
    os.makedirs(W + "/sub")
    r1 = pack_cmd("build", "-o", P("r5a"), "--base", "/", L("hello"), "--rw", "/w=" + W + "/sub/..")
    # M-2: --rw /w=R/W2/me with W2/me -> . (a symlink sitting in the source itself)
    W2 = P("r5w2")
    os.makedirs(W2)
    os.symlink(".", W2 + "/me")
    r2 = pack_cmd("build", "-o", P("r5b"), "--base", "/", L("hello"), "--rw", "/w=" + W2 + "/me")
    # the plain form is still fine
    r3 = pack_cmd("build", "-o", P("r5c"), "--base", "/", L("hello"), "--rw", "/w=" + W)
    check("sec M-2: an --rw source that passes through itself (W/sub/.., W/me -> .): build refused, no pack.json; "
          "--rw /w=W itself still builds",
          refused(r1) and refused(r2) and r3.returncode == 0 and not os.path.lexists(P("r5a/pack.json"))
          and not os.path.lexists(P("r5b/pack.json")),
          [(r.returncode, r.stderr[-200:]) for r in (r1, r2, r3)])

    # L-1: pack show with the pack info a symlink to another folder: not followed (T4, 11-30: the pack info is
    # OUT/.aos/pack, so OUT/.aos/pack and OUT/.aos are the ones swapped; before, OUT/aos)
    os.makedirs(P("r5secret/pack"))
    for f_ in (P("r5secret/layers"), P("r5secret/pack/layers")):
        with open(f_, "w") as f:
            f.write("SECRET-R5-L1\n")
    shows = []
    for sub, target in ((".aos/pack", P("r5secret")), (".aos", P("r5secret"))):
        o = P("r5s" + sub.replace("/", "_"))
        build(o, L("hello"))
        shutil.rmtree(os.path.join(o, sub))
        os.symlink(target, os.path.join(o, sub))
        shows.append(pack_cmd("show", o))
    check("sec L-1 (round 5): pack show does not follow an OUT/.aos/pack or OUT/.aos symlink",
          all("SECRET-R5-L1" not in rs.stdout and no_tb(rs) for rs in shows),
          [(rs.returncode, rs.stdout[-200:], rs.stderr[-200:]) for rs in shows])

    # L-2: an outer pack's build.json with a non-string from, a non-string base_from, a newline in a packs entry
    res = []
    for i, fn in enumerate((lambda j: j["static"][0].update({"from": 5}),
                            lambda j: j.update(base_from=["x"], base="/"),
                            lambda j: j.update(packs=["/x\nextra line"]))):
        o = P("r5o%d" % i)
        build(o, L("hello"))
        edit_json(o + "/.aos/pack/build.json", fn)
        r = pack_cmd("build", "-o", P("r5i%d" % i), L("tools"), "--pack", o)
        res.append((r, os.path.lexists(P("r5i%d/pack.json" % i))))
    check("sec L-2 (round 5): an outer build.json with a non-string from or base_from, or a newline in packs: build "
          "--pack refused before anything is written",
          all(refused(r) and not made for r, made in res), [(r.returncode, made, r.stderr[-200:]) for r, made in res])

    # L-3: a file in the middle of a path (R/file/../out): the kernel says ENOTDIR, so does walk_path
    os.makedirs(P("r5f"))
    open(P("r5f/file"), "w").close()
    rf = pack_cmd("build", "-o", P("r5f/file/../out"), L("hello"))
    check("sec L-3 (round 5): OUT through a file in the middle (R/file/../out): refused, no pack.json",
          refused(rf) and not os.path.lexists(P("r5f/out/pack.json")), (rf.returncode, rf.stderr[-200:]))

    # L-4 and L-5: a name that cannot be looked at (EACCES) is not "not there"; and no traceback
    os.makedirs(P("r5l/locked"))
    os.chmod(P("r5l/locked"), 0)
    try:
        rl = pack_cmd("build", "-o", P("r5l/locked/out"), L("hello"))
    finally:
        os.chmod(P("r5l/locked"), 0o755)
    check("sec L-4/L-5 (round 5): OUT under a folder that cannot be searched: refused as 'cannot look up', no traceback",
          refused(rl) and "cannot look up" in rl.stderr, (rl.returncode, rl.stderr[-300:]))


AOS_EXEC_BIN = os.path.normpath(os.path.join(C.HERE, "..", "..", "cpp", "aos-exec", "build", "bin", "aos-exec"))


def t4_layer(d, desc_new=None, desc_old=None, exec_text=None):
    """A layer folder for the T4 checks: description at the decided place (.aos/decl/aos/description) and/or the
    old one (.aos/description), and optionally an .aos/kernel/exec of its own."""
    os.makedirs(os.path.join(d, ".aos", "decl", "aos"))
    open(os.path.join(d, ".aos", "decl", "aos", "layer"), "w").close()
    if desc_new is not None:
        with open(os.path.join(d, ".aos", "decl", "aos", "description"), "w") as f:
            f.write(desc_new)
    if desc_old is not None:
        with open(os.path.join(d, ".aos", "description"), "w") as f:
            f.write(desc_old)
    if exec_text is not None:
        os.makedirs(os.path.join(d, ".aos", "kernel"))
        with open(os.path.join(d, ".aos", "kernel", "exec"), "w") as f:
            f.write(exec_text)
        os.chmod(os.path.join(d, ".aos", "kernel", "exec"), 0o755)
    return d


def t4_entry(path, text):
    with open(path, "w") as f:
        f.write("#!/bin/sh\necho \"%s: $*\"\n" % text)
    os.chmod(path, 0o755)
    return path


def t4_sh(argv, **kw):
    """C.sh, but a command that cannot be started (no such file) is a result, not an exception."""
    try:
        return C.sh(argv, **kw)
    except OSError as e:
        return subprocess.CompletedProcess(argv, 127, "", "cannot run: %s" % e)


def t4_tests(x, tmp):
    """T4 (11-30): the pack looks the same from outside and inside. Outside OUT is a kernel folder (OUT/.aos/kernel/exec,
    OUT/.aos/decl/aos/description, the pack info at OUT/.aos/pack); inside /.aos has decl, layers, pack (and
    kernel/exec only when someone answers); layer descriptions at .aos/decl/aos/description (the old .aos/description is
    still read)."""
    L = lambda n: os.path.join(C.LAYERS, n)  # noqa: E731
    P = lambda n: os.path.join(tmp, "t4", n)  # noqa: E731
    os.makedirs(P(""), exist_ok=True)
    o = P("lay")
    build(o, "--base", "/", L("hello"), "--pids", "20", "--desc", "t4 pack")
    a = os.path.join(o, ".aos")
    ex = os.path.join(a, "kernel", "exec")
    want = {"description", "layers", "build.json", "winners", "hidden", "notes", "layer-descriptions", "limits",
            "hide-file", "hide-dir", "no-exec"}
    have = set(os.listdir(os.path.join(a, "pack"))) if os.path.isdir(os.path.join(a, "pack")) else set()
    check("t4 outside: OUT/.aos/kernel/exec is a regular executable file; OUT/.aos/decl/aos/description is the pack's; "
          "OUT/.aos/decl/aos/pack says it is a pack",
          os.path.isfile(ex) and not os.path.islink(ex) and os.access(ex, os.X_OK)
          and open(os.path.join(a, "decl", "aos", "description")).read() == "t4 pack\n"
          and os.path.isfile(os.path.join(a, "decl", "aos", "pack")), sorted(os.listdir(a)) if os.path.isdir(a) else a)
    check("t4 outside: the pack info is in OUT/.aos/pack/ (a real folder); OUT/aos is a symlink to .aos/pack "
          "(the old place, kept one release)",
          os.path.isdir(os.path.join(a, "pack")) and not os.path.islink(os.path.join(a, "pack")) and want <= have
          and os.path.islink(os.path.join(o, "aos")) and os.readlink(os.path.join(o, "aos")) == ".aos/pack",
          (sorted(have), sorted(want - have), os.path.islink(os.path.join(o, "aos"))))
    pj = load(o)
    dsts = {e["dst"]: e for e in pj["ns"]}
    check("t4 pack.json: /.aos/pack is OUT/.aos/pack, /.aos/decl is OUT/.aos/decl (read-only); no /.aos/kernel/exec",
          dsts.get("/.aos/pack", {}).get("src") == os.path.join(o, ".aos", "pack")
          and dsts.get("/.aos/decl", {}).get("src") == os.path.join(o, ".aos", "decl")
          and not dsts["/.aos/decl"].get("rw") and "/.aos/kernel/exec" not in dsts, [e for e in pj["ns"] if e["dst"].startswith("/.aos")])
    rels = (".aos/decl/aos/description", ".aos/pack/description", ".aos/pack/limits/pids", ".aos/pack/layers")
    r = x.run(o, "ls -A /.aos | tr '\\n' ,; echo; [ -e /.aos/kernel/exec ] && echo exec-there || echo no-exec; "
              + "".join("echo '== %s'; cat /%s; " % (rel, rel) for rel in rels)
              + "touch /.aos/decl/x; grep ' /\\.aos/decl ' /proc/self/mountinfo | cut -d' ' -f6")
    outside = "".join("== %s\n%s" % (rel, open(os.path.join(o, rel)).read()) for rel in rels if os.path.exists(os.path.join(o, rel)))
    RECORD["t4_inside"] = r["out"]
    check("t4 inside: /.aos holds decl, layers, pack (plain run: nobody to ask, so no /.aos/kernel/exec)",
          r["out"].startswith("decl,layers,pack,\nno-exec\n"), r)
    check("t4 same path both ways: .aos/decl/aos/description, .aos/pack/description, .aos/pack/limits/pids, "
          ".aos/pack/layers read the same inside (from /) and outside (from OUT)",
          outside and outside in r["out"], (outside, r["out"]))
    check("t4 inside: /.aos/decl is read-only", "Read-only file system" in r["err"]
          and r["out"].rstrip().endswith("ro,nosuid,nodev,noatime"), r)
    # the outside entry: CMD in a proc of this pack (pack run); private daemon, or $AOS_ROOT's daemon
    env0 = {k: v for k, v in os.environ.items() if k != "AOS_ROOT"}
    r1 = t4_sh([ex, "/bin/sh", "-c", "echo via-entry; cat /.aos/decl/aos/description; cat /proc/self/cgroup; exit 7"],
              env=env0)
    scope = os.path.basename(x.d.cgroup_dir() or "?")
    r2 = t4_sh([ex, "/bin/sh", "-c", "cat /proc/self/cgroup"], env=dict(os.environ, AOS_ROOT=x.d.dir))
    RECORD["t4_entry"] = {"private": [r1.returncode, r1.stdout, r1.stderr[-300:]], "root": [r2.returncode, r2.stdout],
                          "scope": scope}
    check("t4 OUT/.aos/kernel/exec CMD (no AOS_ROOT): runs CMD in a private daemon, output and exit code 7 pass through",
          r1.returncode == 7 and r1.stdout.startswith("via-entry\nt4 pack\n") and scope not in r1.stdout, r1)
    check("t4 OUT/.aos/kernel/exec CMD with AOS_ROOT: runs in that daemon (its scope %s in the proc's cgroup)" % scope,
          r2.returncode == 0 and scope in r2.stdout, r2)
    if os.access(AOS_EXEC_BIN, os.X_OK):
        r3 = t4_sh([AOS_EXEC_BIN, ex, "/bin/echo", "via-aos-exec"], env=env0)
        check("t4 aos-exec OUT/.aos/kernel/exec CMD: the standard call works on a pack folder", r3.returncode == 0
              and r3.stdout == "via-aos-exec\n", r3)
    else:
        check("t4 aos-exec OUT/.aos/kernel/exec CMD: skipped (no %s)" % AOS_EXEC_BIN, True)
    # layer descriptions: the decided place, the old place (still read, noted), both (the decided one wins, noted)
    ln = t4_layer(P("lnew"), desc_new="new place\n")
    lo = t4_layer(P("lold"), desc_old="old place\n")
    lb = t4_layer(P("lboth"), desc_new="new wins\n", desc_old="old loses\n")
    rc = C.sh([C.PACK, "check", ln, lo, lb])
    rb = C.sh([C.PACK, "build", "-o", P("ldesc"), ln, lo, lb])
    descs = open(P("ldesc/.aos/pack/layer-descriptions")).read() if os.path.exists(P("ldesc/.aos/pack/layer-descriptions")) else ""
    check("t4 layer description: .aos/decl/aos/description read; old .aos/description still read with a note; "
          "both: the decided place wins, noted",
          rc.returncode == 0 and rb.returncode == 0 and descs == "new place\nold place\nnew wins\n"
          and "lold: description at the old place .aos/description" in rb.stdout
          and "lboth: .aos/description (old place) is not used" in rb.stdout, (rc.stdout, rb.stdout, rb.stderr, descs))
    roots = [C.LAYERS] + [os.path.join(C.HERE, s, "layers") for s in ("scenario", "intercept", "miniswap")]
    old, new = [], []
    for root in roots:
        for n in sorted(os.listdir(root)):
            d = os.path.join(root, n, ".aos")
            if os.path.isdir(d):
                (old if os.path.exists(os.path.join(d, "description")) else new).append(os.path.relpath(d, C.HERE))
                if not os.path.exists(os.path.join(d, "decl", "aos", "description")):
                    old.append(os.path.relpath(d, C.HERE) + " (no new one)")
    check("t4 the repo's own layers use .aos/decl/aos/description, none the old place (%d layers)" % len(new),
          not old and len(new) >= 14, old)


def t4_sec_tests(x, tmp):
    """T4 (11-30) security: what a hostile layer or a writable source could do with the new files. The entry at
    /.aos/kernel/exec only from --exec (a trusted path, rule 9; read-only; who it is shown), never a layer's .aos/kernel/exec; the new
    layer description place read as carefully as the old one; the new OUT/.aos paths checked like OUT/aos was; a child
    (--inside, pack run --in) is not offered the parent's entry (narrowing rule)."""
    L = lambda n: os.path.join(C.LAYERS, n)  # noqa: E731
    P = lambda n: os.path.join(tmp, "t4s", n)  # noqa: E731
    os.makedirs(P(""), exist_ok=True)

    def pack_cmd(*argv, env=None):
        try:
            return subprocess.run([sys.executable, C.PACK] + list(argv), capture_output=True, text=True, timeout=30, env=env)
        except subprocess.TimeoutExpired as e:
            return subprocess.CompletedProcess(e.cmd, 124, "", "TIMEOUT (hung)")

    def no_tb(r):
        return "Traceback" not in r.stderr

    def bld(out, *argv):  # not build(): on the tool before T4 (--exec unknown) the checks below fail one by one
        return pack_cmd("build", "-o", out, *argv).returncode == 0

    entry = t4_entry(P("entry"), "entry from --exec")
    hostile = t4_layer(P("hostile"), desc_new="a layer with its own entry\n",
                       exec_text="#!/bin/sh\necho PWNED-LAYER-ENTRY\n")
    os.makedirs(os.path.join(hostile, ".aos", "decl", "aos", "exec"))
    with open(os.path.join(hostile, ".aos", "decl", "aos", "exec", "path"), "w") as f:
        f.write("exec\n")
    # a layer's .aos/kernel/exec is that layer's: at /.aos/layers/<name>/kernel/exec, never /.aos/kernel/exec; said at build
    rb = pack_cmd("build", "-o", P("hl"), "--base", "/", hostile)
    r = x.run(P("hl"), "[ -e /.aos/kernel/exec ] && echo exec-there || echo no-exec; /.aos/layers/hostile/kernel/exec") \
        if rb.returncode == 0 else {"out": "", "err": "", "code": -1}
    check("t4 sec: a layer's .aos/kernel/exec is not promoted to /.aos/kernel/exec (it stays at /.aos/layers/hostile/kernel/exec); build "
          "says so", rb.returncode == 0 and r["out"] == "no-exec\nPWNED-LAYER-ENTRY\n"
          and "hostile has .aos/kernel/exec" in rb.stdout and "/.aos/layers/hostile/kernel/exec" in rb.stdout, (rb.stdout, rb.stderr, r))
    # --exec E: /.aos/kernel/exec is E (read-only), shown at build and in pack show; the layer's stays where it was
    rb = pack_cmd("build", "-o", P("hx"), "--base", "/", hostile, "--exec", entry)
    rs = pack_cmd("show", P("hx"))
    r = x.run(P("hx"), "/.aos/kernel/exec a b; /.aos/layers/hostile/kernel/exec; echo x > /.aos/kernel/exec; chmod 777 /.aos/kernel/exec; "
              "grep ' /\\.aos/kernel/exec ' /proc/self/mountinfo | cut -d' ' -f6") if rb.returncode == 0 else {"out": "", "err": ""}
    check("t4 sec: --exec E puts E at /.aos/kernel/exec, read-only (write and chmod fail), the layer's entry stays at "
          "/.aos/layers/hostile/kernel/exec; build and pack show say which file it is",
          rb.returncode == 0 and r["out"].startswith("entry from --exec: a b\nPWNED-LAYER-ENTRY\n")
          and r["out"].rstrip().endswith("ro,nosuid,nodev,noatime") and r["err"].count("Read-only file system") == 2
          and ("exec: /.aos/kernel/exec = %s (--exec)" % entry) in rb.stdout and ("bind %s /.aos/kernel/exec ro" % entry) in rs.stdout,
          (rb.stdout, rb.stderr[-300:], r, rs.stdout[-400:]))
    # rule 9 for the entry: not in (or through) a writable source, not changeable by others, a regular file
    W = P("w")
    os.makedirs(W + "/d")
    t4_entry(W + "/e", "entry in rw")
    os.symlink(W + "/e", P("elink"))
    os.symlink(entry, W + "/d/l")
    gw = t4_entry(P("gw"), "group writable")
    os.chmod(gw, 0o775)
    res = []
    for tag, e in (("under --rw", W + "/e"), ("symlink into --rw", P("elink")), ("through a symlink in --rw", W + "/d/l")):
        rr = pack_cmd("build", "-o", P("bad-%d" % len(res)), "--base", "/", L("hello"), "--rw", "/w=" + W, "--exec", e)
        res.append((tag, rr.returncode == 2 and "rule 9" in rr.stderr and no_tb(rr)
                    and not os.path.exists(P("bad-%d/pack.json" % (len(res)))), rr.stderr[-200:]))
    for tag, e, word in (("group writable", gw, "writable by group"), ("a folder", W, "regular file"),
                         ("missing", P("nope"), "not there")):
        rr = pack_cmd("build", "-o", P("bad-%d" % len(res)), "--base", "/", L("hello"), "--exec", e)
        res.append((tag, rr.returncode == 2 and word in rr.stderr and no_tb(rr)
                    and not os.path.exists(P("bad-%d/pack.json" % (len(res)))), rr.stderr[-200:]))
    check("t4 sec: --exec refused (exit 2, no pack.json) when the file is under an --rw source, a symlink into one, "
          "through a symlink in one (rule 9), group writable, a folder, missing", all(ok for _, ok, _ in res),
          [z for z in res if not z[1]])
    # after build: the entry source turned into a symlink -> pack run refused before anything starts
    e2 = t4_entry(P("e2"), "entry two")
    bld(P("hy"), "--base", "/", L("hello"), "--exec", e2)
    os.rename(e2, P("e2-real"))
    os.symlink(P("e2-real"), e2)
    rr = pack_cmd("run", P("hy"), "--", "/bin/echo", "RAN")
    check("t4 sec: the --exec source replaced by a symlink after build: pack run refused, nothing ran",
          rr.returncode == 2 and "RAN" not in rr.stdout and "now resolves to" in rr.stderr, (rr.returncode, rr.stdout, rr.stderr[-300:]))
    # the new OUT/.aos paths: swapped for a symlink after build -> pack run refused (the /.aos/pack and /.aos/decl
    # bind sources must still be their own real paths)
    os.makedirs(P("decoy/pack"))
    os.makedirs(P("decoy/decl/aos"))
    with open(P("decoy/pack/description"), "w") as f:
        f.write("DECOY\n")
    res = []
    for sub in (".aos", ".aos/pack", ".aos/decl"):
        o = P("sw-" + sub.replace("/", "_"))
        bld(o, L("hello"))
        real = os.path.join(o, sub)
        if not os.path.lexists(real):
            res.append((sub, False, "no %s" % real))
            continue
        os.rename(real, real + ".real")
        os.symlink(P("decoy/" + os.path.basename(sub)) if sub != ".aos" else P("decoy"), real)
        rr = pack_cmd("run", o, "--", "/bin/cat", "/.aos/pack/description")
        res.append((sub, rr.returncode == 2 and "DECOY" not in rr.stdout and no_tb(rr), rr.stderr[-200:]))
    check("t4 sec: OUT/.aos, OUT/.aos/pack or OUT/.aos/decl swapped for a symlink after build: pack run refused",
          all(ok for _, ok, _ in res), res)
    # a rebuild over a planted OUT/.aos symlink does not write through it
    bld(P("pl"), L("hello"))
    shutil.rmtree(P("pl/.aos"), ignore_errors=True)
    os.makedirs(P("plt"))
    os.symlink(P("plt"), P("pl/.aos"))
    rr = pack_cmd("build", "-o", P("pl"), L("tools"))
    check("t4 sec: a rebuild over a planted OUT/.aos symlink: nothing written through it (refused: the /.aos/pack and "
          "/.aos/decl sources would resolve through it)",
          os.listdir(P("plt")) == [] and rr.returncode == 2 and "now resolves to" in rr.stderr and no_tb(rr)
          and os.path.islink(P("pl/.aos")), (rr.returncode, rr.stderr[-200:], os.listdir(P("plt"))))
    # the new description place is read as carefully as the old one (M2): a symlink to a host file is refused
    secret = P("host-secret")
    with open(secret, "w") as f:
        f.write("HOST-SECRET-T4\n")
    d1 = t4_layer(P("dlink"), desc_old="fine\n")
    os.symlink(secret, os.path.join(d1, ".aos", "decl", "aos", "description"))
    d2 = t4_layer(P("dfifo"), desc_old="fine\n")
    os.mkfifo(os.path.join(d2, ".aos", "decl", "aos", "description"))
    r1 = pack_cmd("build", "-o", P("dl"), d1)
    r2 = pack_cmd("check", d2)
    leak = any(os.path.exists(p) and "HOST-SECRET" in open(p).read()
               for p in (P("dl/.aos/pack/layer-descriptions"),))
    check("t4 sec: .aos/decl/aos/description as a symlink to a host file or a FIFO: refused (no hang), not copied",
          r1.returncode == 2 and r2.returncode == 1 and not leak and no_tb(r1) and no_tb(r2),
          (r1.returncode, r1.stderr[-200:], r2.returncode, r2.stdout[-200:], leak))
    # an outer pack's recorded entry is a recorded path like the others: under this build's --rw -> refused
    W2 = P("w2")
    os.makedirs(W2)
    t4_entry(W2 + "/e", "outer entry in rw")
    bld(P("outer"), L("hello"), "--exec", entry)
    bp = P("outer/.aos/pack/build.json")
    if os.path.exists(bp):
        with open(bp) as f:
            j = json.load(f)
        j["exec"] = {"src": W2 + "/e", "from": None}
        with open(bp, "w") as f:
            json.dump(j, f)
    rr = pack_cmd("build", "-o", P("inner"), L("tools"), "--pack", P("outer"), "--rw", "/w=" + W2)
    r2 = pack_cmd("build", "-o", P("inner2"), L("tools"), "--pack", P("outer"))
    check("t4 sec: an outer pack's recorded --exec under this build's --rw: refused; carried over otherwise and shown in "
          "'outer pack gives'", rr.returncode == 2 and "rule 9" in rr.stderr and not os.path.exists(P("inner/pack.json"))
          and r2.returncode == 0 and ("exec %s" % (W2 + "/e")) in r2.stderr
          and any(e["dst"] == "/.aos/kernel/exec" for e in load(P("inner2"))["ns"]) if r2.returncode == 0 else False,
          (rr.returncode, rr.stderr[-300:], r2.returncode, r2.stderr[-300:]))
    # /.aos places stay closed to --at and --rw (only --exec puts something there)
    rs = [pack_cmd("build", "-o", P("dst%d" % i), L("hello"), opt, "%s=%s" % (dst, src))
          for i, (opt, dst, src) in enumerate((("--at", "/.aos/kernel/exec", entry), ("--rw", "/.aos/decl", W),
                                                ("--at", "/.aos", W)))]
    check("t4 sec: --at /.aos/kernel/exec, --rw /.aos/decl, --at /.aos refused", all(z.returncode == 2 and "may not be"
                                                                                    in z.stderr for z in rs),
          [z.stderr[-150:] for z in rs])
    # plain pack run (private daemon, no init): nobody answers an entry, so a pack's --exec is left out (said)
    rr = pack_cmd("run", P("hx"), "--", "/bin/sh", "-c", "[ -e /.aos/kernel/exec ] && echo exec-there || echo no-exec")
    check("t4 sec: plain pack run of a pack with --exec: no /.aos/kernel/exec inside (nobody to ask), a note says so",
          rr.returncode == 0 and rr.stdout == "no-exec\n" and "/.aos/kernel/exec left out" in rr.stderr, (rr.stdout, rr.stderr[-300:]))

    # narrowing (plan 二-4): a run --in child is not offered the parent's entry
    os.makedirs(P("pw"))
    bld(P("par"), "--base", "/", L("hello"), "--exec", entry, "--pids", "40", "--desc", "t4 parent",
        "--rw", "/pw=" + P("pw"))
    rk = pack_cmd("build", "-o", P("kid"), "--inside", P("par"), "--pids", "8", "--desc", "t4 child")
    kj = load(P("kid")) if rk.returncode == 0 else {"ns": []}
    check("t4 narrowing: build --inside a pack with an entry adds a cover for /.aos/kernel/exec (the parent's no-exec)",
          {"type": "bind", "src": "/.aos/pack/no-exec", "dst": "/.aos/kernel/exec"} in kj["ns"], (rk.stderr[-300:], kj["ns"]))
    if rk.returncode == 0:
        shutil.copytree(P("kid"), P("kidbare"), symlinks=True)
        edit = load(P("kidbare"))
        edit["ns"] = [e for e in edit["ns"] if e["dst"] != "/.aos/kernel/exec"]
        with open(P("kidbare/pack.json"), "w") as f:
            json.dump(edit, f)
    envd = dict(os.environ, AOS_ROOT=x.d.dir)
    par = subprocess.Popen([sys.executable, C.PACK, "run", P("par"), "--reuse", "--name", "t4par", "--", "/usr/bin/sleep",
                            "600"], env=envd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t_end = time.monotonic() + 10
        while (x.d.read("t4par", "state") or "").strip() != "alive" and time.monotonic() < t_end:
            time.sleep(0.01)
        rp = pack_cmd("run", P("par"), "--reuse", "--name", "t4sib", "--", "/bin/sh", "-c",
                      "/.aos/kernel/exec from-parent; ls -A /.aos | tr '\\n' ,", env=envd)
        script = ("ls -A /.aos | tr '\\n' ,; echo; cat /.aos/decl/aos/description; ls -A /.aos/parent | tr '\\n' ,; "
                  "echo; [ -e /.aos/parent/exec ] && echo parent-exec || echo no-parent-exec; /.aos/kernel/exec /bin/echo SIBLING; "
                  "echo rc=$?")
        rc1 = pack_cmd("run", P("kid"), "--reuse", "--in", "t4par", "--name", "t4kid", "--", "/bin/sh", "-c", script, env=envd)
        rc2 = pack_cmd("run", P("kidbare"), "--reuse", "--in", "t4par", "--name", "t4kid2", "--", "/bin/sh", "-c", script,
                       env=envd)
    finally:
        try:
            x.d.ctl("kill t4par KILL")
        except pk.PackError:
            pass
        par.wait(10)
    RECORD["t4_narrowing"] = {"parent": [rp.returncode, rp.stdout, rp.stderr[-300:]],
                              "child": [rc1.returncode, rc1.stdout, rc1.stderr[-400:]],
                              "child_without_cover": [rc2.returncode, rc2.stdout, rc2.stderr[-400:]]}
    check("t4 narrowing: the parent (pack run --reuse) has /.aos/kernel/exec (its --exec entry)",
          rp.returncode == 0 and rp.stdout.startswith("entry from --exec: from-parent\ndecl,kernel,layers,pack,"), rp)
    for tag, rc in (("with the cover from build --inside", rc1), ("a child pack.json without it (pack run --in adds it)", rc2)):
        check("t4 narrowing, %s: the child sees its own declarations (t4 child), /.aos/parent has no exec, and /.aos/kernel/exec "
              "refuses (exit 126, says why); SIBLING never runs" % tag,
              rc.returncode == 0 and rc.stdout.startswith("decl,kernel,layers,pack,parent,\nt4 child\n")
              and "no-parent-exec\n" in rc.stdout
              and "SIBLING" not in rc.stdout and "rc=126" in rc.stdout and "narrower" in rc.stderr,
              (rc.returncode, rc.stdout, rc.stderr[-400:]))


def tree_of(d):
    """What is in folder d (not following symlinks): relative path -> ("dir",) / ("file", bytes, inode) / ("link", target)."""
    out = {}
    if not os.path.lexists(d):
        return None
    for root, dirs, files in os.walk(d, followlinks=False):
        for n in dirs + files:
            p = os.path.join(root, n)
            st = os.lstat(p)
            rel = os.path.relpath(p, d)
            if os.path.islink(p):
                out[rel] = ("link", os.readlink(p))
            elif os.path.isdir(p):
                out[rel] = ("dir",)
            else:
                with open(p, "rb") as f:
                    out[rel] = ("file", f.read(), st.st_ino)
    return out


def t4fix_tests(x, tmp):
    """The T4 review's lows (11-30): L1 a build never replaces an OUT/.aos or OUT/aos it did not write (a layer folder,
    a folder of yours) and OUT is never one of the input layers; L2 the --exec file (and the pack's own hide-file) may
    have no second hard link; L5 a failed build leaves OUT as it was (no mix of new and old, no temp files); L6 build
    --inside a parent built before 11-30 is refused; pack check prints a layer's description filtered."""
    L = lambda n: os.path.join(C.LAYERS, n)  # noqa: E731
    P = lambda n: os.path.join(tmp, "t4f", n)  # noqa: E731
    os.makedirs(P(""), exist_ok=True)

    def pack_cmd(*argv):
        try:
            return subprocess.run([sys.executable, C.PACK] + list(argv), capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired as e:
            return subprocess.CompletedProcess(e.cmd, 124, "", "TIMEOUT (hung)")

    def refused(r, word=None):
        return r.returncode == 2 and "Traceback" not in r.stderr and (word is None or word in r.stderr)

    def strays(d):
        return [n for n in os.listdir(d) if n.startswith((".aos-new-", ".aos-old-", ".pack.json.tmp", ".aos-link"))]

    # L1: OUT is a layer folder (given as a layer too): refused, the layer's .aos untouched
    lay = t4_layer(P("lay1"), desc_new="my layer\n")
    with open(os.path.join(lay, ".aos", "hide"), "w") as f:
        f.write("/etc/hostname\n")
    t0 = tree_of(lay)
    r1 = pack_cmd("build", "-o", lay, "--base", "/", lay)
    # OUT inside a layer, OUT holding a layer
    r2 = pack_cmd("build", "-o", os.path.join(lay, "sub"), "--base", "/", lay)
    cont_lay = t4_layer(P("cont/lay"), desc_new="inner layer\n")
    r3 = pack_cmd("build", "-o", P("cont"), cont_lay)
    check("t4fix L1: -o equal to, inside, or holding an input layer: refused (exit 2), the layer's .aos untouched, no "
          "pack.json", refused(r1, "layer") and refused(r2, "layer") and refused(r3, "layer") and tree_of(lay) == t0
          and not os.path.exists(P("cont/pack.json")) and not os.path.exists(os.path.join(lay, "pack.json")),
          (r1.returncode, r1.stderr[-200:], r2.returncode, r2.stderr[-200:], r3.returncode, r3.stderr[-200:]))
    # L1: an OUT whose .aos, aos or pack.json pack did not write: refused, nothing touched
    res = []
    for tag, files in ((".aos/precious/file", {".aos/precious/file": "precious\n"}),
                       ("aos/mydata/f", {"aos/mydata/f": "mine\n"}),
                       ("a layer's .aos", {".aos/decl/aos/layer": "", ".aos/decl/aos/description": "x\n"}),
                       ("pack.json alone", {"pack.json": "{\"mine\": 1}\n"})):
        u = P("u%d" % len(res))
        for rel, text in files.items():
            os.makedirs(os.path.dirname(os.path.join(u, rel)), exist_ok=True)
            with open(os.path.join(u, rel), "w") as f:
                f.write(text)
        b = tree_of(u)
        r = pack_cmd("build", "-o", u, L("hello"))
        res.append((tag, refused(r, "not written by pack") and tree_of(u) == b, r.returncode, r.stderr[-200:]))
    check("t4fix L1: an OUT holding a .aos, aos or pack.json pack did not write (a folder of yours, a layer's .aos): "
          "refused, says why, nothing in OUT touched", all(z[1] for z in res), [z for z in res if not z[1]])
    # rebuilding over a real earlier output still works: this tool's, and an 11-29 one (pack info in a real OUT/aos)
    o = P("rb")
    ra = pack_cmd("build", "-o", o, L("hello"))
    rb = pack_cmd("build", "-o", o, L("tools"))
    o2 = P("rb-old")
    pack_cmd("build", "-o", o2, L("hello"))
    if os.path.isdir(os.path.join(o2, ".aos", "pack")):
        os.unlink(os.path.join(o2, "aos"))
        os.rename(os.path.join(o2, ".aos", "pack"), os.path.join(o2, "aos"))
        os.makedirs(os.path.join(o2, "aos", "interfaces", "aos"))
        open(os.path.join(o2, "aos", "interfaces", "aos", "pack"), "w").close()
        shutil.rmtree(os.path.join(o2, ".aos"))
    rc = pack_cmd("build", "-o", o2, L("tools"))
    check("t4fix L1: rebuilding over this tool's earlier output, and over an 11-29 output (OUT/aos a real folder), "
          "still works (new layout after it)", ra.returncode == 0 and rb.returncode == 0 and rc.returncode == 0
          and os.path.islink(os.path.join(o2, "aos")) and os.path.isdir(os.path.join(o2, ".aos", "pack"))
          and not strays(o) and not strays(o2), (ra.stderr[-200:], rb.stderr[-200:], rc.stderr[-200:]))
    # L1 (--inside): -o equal to the parent pack: refused, the parent untouched
    pp = P("ipar")
    pack_cmd("build", "-o", pp, "--base", "/", L("hello"))
    tp = tree_of(pp)
    ri = pack_cmd("build", "-o", pp, "--inside", pp, "--pids", "4")
    check("t4fix L1: build --inside P -o P (the child over its own parent): refused, the parent untouched",
          refused(ri) and tree_of(pp) == tp, (ri.returncode, ri.stderr[-200:]))

    # L2: the --exec file with a second hard link (here inside an --rw source; outside one too: where the other name
    # is cannot be told) is refused, saying why
    W = P("w")
    os.makedirs(W)
    e = t4_entry(P("entry"), "entry")
    os.link(e, os.path.join(W, "same-entry"))
    rr = pack_cmd("build", "-o", P("hl1"), "--base", "/", L("hello"), "--rw", "/w=" + W, "--exec", e)
    e2 = t4_entry(P("entry2"), "entry two")
    os.link(e2, P("entry2-other-name"))
    rn = pack_cmd("build", "-o", P("hl2"), L("hello"), "--exec", e2)
    check("t4fix L2: --exec FILE with a second hard link (in an --rw source, or anywhere): refused, says 'hard link', "
          "no pack.json", refused(rr, "hard link") and refused(rn, "hard link") and not os.path.exists(P("hl1/pack.json"))
          and not os.path.exists(P("hl2/pack.json")), (rr.returncode, rr.stderr[-300:], rn.returncode, rn.stderr[-300:]))
    # L2 after build: the entry, or the pack's own hide-file, given a second name later -> pack run refused
    e3 = t4_entry(P("entry3"), "entry three")
    ok3 = pack_cmd("build", "-o", P("hl3"), "--base", "/", L("hello"), "--exec", e3, "--hide", "/etc/hostname").returncode == 0
    os.link(e3, os.path.join(W, "e3-later"))
    r3a = pack_cmd("run", P("hl3"), "--", "/bin/echo", "RAN")
    os.unlink(os.path.join(W, "e3-later"))
    hf = P("hl3/.aos/pack/hide-file")
    if os.path.exists(hf):
        os.link(hf, os.path.join(W, "hide-file-later"))
    r3b = pack_cmd("run", P("hl3"), "--", "/bin/echo", "RAN")
    check("t4fix L2: after build, a second hard link to the --exec file or to the pack's hide-file: pack run refused, "
          "nothing ran", ok3 and refused(r3a, "hard link") and refused(r3b, "hard link") and "RAN" not in r3a.stdout + r3b.stdout,
          (ok3, r3a.returncode, r3a.stderr[-300:], r3b.returncode, r3b.stderr[-300:]))

    # L5: OUT/pack.json is a non-empty folder: refused before anything is touched (old .aos, aos as they were, no temp)
    o5 = P("mix")
    pack_cmd("build", "-o", o5, L("hello"))
    os.unlink(os.path.join(o5, "pack.json"))
    os.makedirs(os.path.join(o5, "pack.json", "x"))
    t5 = tree_of(o5)
    r5 = pack_cmd("build", "-o", o5, L("tools"))
    check("t4fix L5: OUT/pack.json a non-empty folder: the build is refused (exit 2, no traceback), OUT as it was, no "
          "temp files left", refused(r5) and tree_of(o5) == t5 and not strays(o5), (r5.returncode, r5.stderr[-300:], strays(o5)))
    # L5: a failure at the very last step (pack.json put in place) puts the old .aos, aos back (in-process)
    o6 = P("mix2")
    pack_cmd("build", "-o", o6, L("hello"))
    t6 = tree_of(o6)
    real_replace = pk.os.replace

    def failing(a, b, *k, **kw):
        if os.path.basename(str(b)) == "pack.json":
            raise OSError(errno.EIO, "injected failure")
        return real_replace(a, b, *k, **kw)
    err = None
    pk.os.replace = failing
    try:
        pk.write_out(o6, lambda a: open(os.path.join(a, "description"), "w").close(), {"description": "new", "ns": []}, "new", "#!/bin/sh\n")
    except Exception as ex:  # noqa: BLE001
        err = ex
    finally:
        pk.os.replace = real_replace
    check("t4fix L5: the last step of a build fails: the old OUT/.aos, OUT/aos and pack.json are back as they were, no "
          "temp files left", err is not None and tree_of(o6) == t6 and not strays(o6),
          (repr(err), strays(o6), sorted(set(tree_of(o6) or {}) ^ set(t6 or {}))[:10]))

    # L6: build --inside a parent built before 11-30 (pack info in a real OUT/aos, no /.aos/decl): refused
    op = P("oldpar")
    pack_cmd("build", "-o", op, "--base", "/", L("hello"))
    if os.path.isdir(os.path.join(op, ".aos", "pack")):
        os.unlink(os.path.join(op, "aos"))
        os.rename(os.path.join(op, ".aos", "pack"), os.path.join(op, "aos"))
        shutil.rmtree(os.path.join(op, ".aos"))
        pj = json.load(open(os.path.join(op, "pack.json")))
        pj["ns"] = [dict(e, src=os.path.join(op, "aos")) if e["dst"] == "/.aos/pack" else e for e in pj["ns"]
                    if e["dst"] != "/.aos/decl"]
        with open(os.path.join(op, "pack.json"), "w") as f:
            json.dump(pj, f)
    r6 = pack_cmd("build", "-o", P("oldkid"), "--inside", op, "--pids", "4")
    check("t4fix L6: build --inside a parent built before 11-30: refused (rebuild it), no child pack.json",
          refused(r6, "before 11-30") and not os.path.exists(P("oldkid/pack.json")), (r6.returncode, r6.stderr[-300:]))

    # note: pack check prints a layer's description (and the rest from the layer) filtered, as build and show do
    esc = t4_layer(P("esc"), desc_new="evil \x1b]0;title\x07\x1b[31mred\n")
    rk = pack_cmd("check", esc)
    check("t4fix note: pack check writes a layer description's control characters as escapes (no raw ESC, BEL)",
          rk.returncode == 0 and "\x1b" not in rk.stdout and "\x07" not in rk.stdout and "\\x1b" in rk.stdout,
          (rk.returncode, ascii(rk.stdout[-200:])))


def main():
    before = C.snapshot()
    print("leftover snapshot before: %s" % json.dumps({k: len(v) for k, v in before.items()}))
    tmp = C.mkdtemp("t")
    os.chmod(tmp, 0o755)  # the uid 1 procs read packs in here
    live = C.Live(tmp)
    d = None
    t0 = time.monotonic()
    try:
        if "--sec" not in sys.argv:
            live.start()
        d = pk.Daemon(tmp=tmp)
        RECORD["daemon_status_cgroup"] = d.cgroup_dir()
        if os.environ.get("PK_TEST_T4FIX_ONLY"):  # only the checks of the T4 review's lows (11-30)
            t4fix_tests(Ctx(d, tmp), tmp)
        elif os.environ.get("PK_TEST_T4_ONLY"):  # only the T4 checks (layout, entry, narrowing; 11-30)
            if "--sec" not in sys.argv:
                t4_tests(Ctx(d, tmp), tmp)
            t4_sec_tests(Ctx(d, tmp), tmp)
        elif "--sec" in sys.argv:  # only the security checks (they need the daemon, not the live layers)
            sec_tests(Ctx(d, tmp), tmp)
        else:
            tests(Ctx(d, tmp), live, tmp)
    except Exception as e:  # report and still clean up
        import traceback
        traceback.print_exc()
        check("no exception", False, repr(e))
    finally:
        if d is not None:
            rc = d.stop()
            RECORD["daemon_exit"] = rc
        live.stop()
        C.cleanup_tmp(tmp)
    time.sleep(0.5)  # systemd collects the scope
    after = C.snapshot()
    left = C.diff(before, after)
    print("leftover snapshot after: %s" % json.dumps({k: len(v) for k, v in after.items()}))
    check("leftovers: no processes, mounts, aos-daemon scopes or temp folders left", not left, json.dumps(left))
    res_dir = os.path.join(C.HERE, "results")
    os.makedirs(res_dir, exist_ok=True)
    with open(os.path.join(res_dir, "test-sec.json" if "--sec" in sys.argv else "test.json"), "w") as f:
        json.dump({"results": [{"name": n, "ok": ok} for n, ok, _ in RESULTS], "record": RECORD,
                   "before": before, "after": after, "seconds": round(time.monotonic() - t0, 1)}, f, indent=1)
    bad = [n for n, ok, _ in RESULTS if not ok]
    print("%d checks, %d failed, %.1f s" % (len(RESULTS), len(bad), time.monotonic() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
