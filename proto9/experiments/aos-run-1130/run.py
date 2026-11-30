#!/usr/bin/env python3
"""run.py (aos-run-1130): checks the C and sh versions of aos-run against the Python one, prints PASS/FAIL and SUMMARY."""
# python3 run.py [--n 30] [--kexec-n 3] [--skip-kexec] [--keep]
#  1. make (build/aos-run, static C)
#  2. U*: the three versions side by side on small kernels in a temp folder, with a stand-in aos-exec that prints
#     what it got: same exit code, stdout, stderr (sh: some cases are expected to stop, see README)
#  3. kernel-exec-1129/run.py, unchanged, imported and run once per version (Python as the control, then C, sh);
#     its results/run.json is written to this folder's scratch instead (its open() is wrapped), and the packs it
#     builds with kernel-exec-1129 visible also get this folder (so the new aos-run can be called inside skies)
#  4. timing: median of --n calls of "X /usr/bin/true --kernel $AOS_ROOT" on a private daemon (aos-boot-1130's
#     daemon.json, copied to the scratch folder), X = Python / C / sh aos-run and the daemon's entry itself
# Temporary files: $TMPDIR (default ~/.aos/scratch/aos-run-1130)/run-<pid>; removed unless --keep.

import argparse
import contextlib
import importlib.util
import io
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXPS = os.path.dirname(HERE)
P9 = os.path.dirname(EXPS)
KEXEC = os.path.join(EXPS, "kernel-exec-1129")
PY = os.path.join(KEXEC, "aos-run")
C = os.path.join(HERE, "build", "aos-run")
SH = os.path.join(HERE, "aos-run.sh")
IMPLS = {"py": PY, "c": C, "sh": SH}
DAEMON = os.environ.get("AOS_DAEMON_BIN") or os.path.join(P9, "cpp", "aos-daemon", "build", "bin", "aos-daemon")
AOS_EXEC = os.path.join(P9, "cpp", "aos-exec", "build", "bin", "aos-exec")
BOOT_CFG = os.path.join(EXPS, "aos-boot-1130", "root", "daemon.json")

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, ("\n     " + detail.replace("\n", "\n     ")) if detail else ""))
    sys.stdout.flush()


def wfile(p, data, mode=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())
    if mode is not None:
        os.chmod(p, mode)


def clean_env(**kw):
    e = {k: v for k, v in os.environ.items() if not k.startswith("AOS_") and not k.startswith("KEXEC_")}
    e.update(kw)
    return e


# ---------------------------------------------------------------- U: side by side
# The declaration rule (kernel-exec-1129 README, "宣告檔怎麼讀"; 11-30 【擬】): the value is the bytes of the first line,
# up to the first \n or the end of the file, no stripping; every byte printable ASCII 0x20-0x7e; at most 4096 bytes;
# not there (ENOENT) or an empty first line = the default; there but not a regular file or not readable = stop.
# The description: .aos/interfaces/aos/description only, its first line as raw bytes (NUL bytes left out).
LINE_MAX = 4096


def unit(S):
    U = os.path.join(S, "u")
    fake = os.path.join(U, "fake-aos-exec")
    wfile(fake, '#!/bin/sh\nprintf "argv:"; printf " [%s]" "$@"; echo; echo "AOS_RUN_KERNEL=$AOS_RUN_KERNEL"\n', 0o755)
    fake_env = os.path.join(U, "fake-env")
    wfile(fake_env, "#!/usr/bin/python3 -I\nimport os\nfor k in sorted(os.environ): print('%s=%s' % (k, os.environ[k]))\n", 0o755)

    def kern(name, files=None, entry=True):
        k = os.path.join(U, name)
        os.makedirs(os.path.join(k, ".aos"), exist_ok=True)
        if entry:
            wfile(os.path.join(k, ".aos", "exec"), "#!/bin/sh\necho entry ran: \"$@\" K=$AOS_RUN_KERNEL\n", 0o755)
        for rel, data in (files or {}).items():
            wfile(os.path.join(k, rel), data)
        return k

    D = ".aos/interfaces/aos/exec/"
    DESC = ".aos/interfaces/aos/description"
    k_plain = kern("plain")
    k_rel = kern("rel", {D + "path": "bin/run\n", "bin/run": "x"})
    k_releof = kern("releof", {D + "path": "bin/run", "bin/run": "x"})
    k_relcrlf = kern("relcrlf", {D + "path": "bin/run\r\nignored\n", "bin/run": "x"})
    k_relcr = kern("relcr", {D + "path": "bin/run\rrest", "bin/run": "x"})
    k_relsp = kern("relspace", {D + "path": "bin/run \n", "bin/run": "x", "bin/run ": "y"})
    k_reltab = kern("reltab", {D + "path": "bin/run\t\n", "bin/run": "x"})
    k_reldel = kern("reldel", {D + "path": b"bin/r\x7fun\n"})
    k_relnul = kern("relnul", {D + "path": b"bin\x00/run\n", "bin/run": "x"})
    k_relnul2 = kern("relnullater", {D + "path": b"bin/run\nx\x00y\n", "bin/run": "x"})
    k_empty = kern("emptypath", {D + "path": "\nsecond\n"})
    k_empty0 = kern("emptyfile", {D + "path": ""})
    k_abs = kern("abspath", {D + "path": "/abs/entry\n"})
    k_absq = kern("absquote", {D + "path": "/it's\n"})
    k_absqq = kern("absboth", {D + "path": "/a'b\"c\\d\n"})
    k_max = kern("max", {D + "path": "a" * LINE_MAX + "\n"})
    k_maxeof = kern("maxeof", {D + "path": "b" * LINE_MAX})
    k_long = kern("long", {D + "path": "c" * (LINE_MAX + 1) + "\n"})
    k_longbad = kern("longbad", {D + "path": "d" * 10 + "\t" + "d" * LINE_MAX + "\n"})
    k_longnul = kern("longnul", {D + "path": b"e" * (LINE_MAX - 100) + b"\x00" * 200 + b"\n"})
    k_fmt_ok = kern("fmtok", {D + "format": "aos-exec\n"})
    k_fmt_okeof = kern("fmtokeof", {D + "format": "aos-exec"})
    k_fmt_okcr = kern("fmtokcr", {D + "format": "aos-exec\r\n"})
    k_fmt_oksp = kern("fmtokspace", {D + "format": "aos-exec \n"})
    k_fmt_empty = kern("fmtempty", {D + "format": "\n"})
    k_fmt_empty0 = kern("fmtemptyfile", {D + "format": ""})
    k_fmt = kern("fmt", {D + "format": "aos-inst/1\n", DESC: "  declared description \nsecond line\n"})
    k_fmt_old1 = kern("fmtold1", {D + "format": "other\n", D + "description": "old place 1\n"})
    k_fmt_old2 = kern("fmtold2", {D + "format": "other\n", ".aos/description": "old place 2\n"})
    k_fmt_none = kern("fmtnone", {D + "format": "x\n"})
    k_fmt_blank = kern("fmtblank", {D + "format": "x\n", DESC: "\nsecond line\n"})
    k_fmt_crlf = kern("fmtcrlfdesc", {D + "format": "x\n", DESC: "with CR\r\nsecond\r\n"})
    k_fmt_uni = kern("fmtuni", {D + "format": "y\n", DESC: "　  根 kernel 的說明 \n\x1f".encode()})
    k_fmt_baddesc = kern("fmtbaddesc", {D + "format": "z\n", DESC: b"bad \xff byte\n"})
    k_fmt_nuldesc = kern("fmtnuldesc", {D + "format": "z\n", DESC: b"nul \x00 byte"})
    k_fmt_longdesc = kern("fmtlongdesc", {D + "format": "z\n", DESC: "w" * 20000 + "\nx\n"})
    k_fmt_dirdesc = kern("fmtdirdesc", {D + "format": "z\n"})
    os.makedirs(os.path.join(k_fmt_dirdesc, DESC))
    k_fmt_permdesc = kern("fmtpermdesc", {D + "format": "z\n", DESC: "secret\n"})
    os.chmod(os.path.join(k_fmt_permdesc, DESC), 0)
    k_fmt_nonascii = kern("fmtnonascii", {D + "format": "café\n"})
    k_fmt_tab = kern("fmttab", {D + "format": "a\tb\n"})
    k_noentry = kern("noentry", entry=False)
    k_dangling = kern("dangling", entry=False)
    os.symlink("nowhere", os.path.join(k_dangling, ".aos", "exec"))
    k_bad1 = kern("badutf8first", {D + "path": b"bin/\xff\n"})
    k_bad2 = kern("badutf8later", {D + "path": b"bin/run\n\xe4\xb8\n", "bin/run": "x"})
    k_bad3 = kern("badutf8end", {D + "path": b"bin/run\n\xe4\xb8"})
    k_notdir = kern("aosfile", entry=False)
    os.rmdir(os.path.join(k_notdir, ".aos"))
    wfile(os.path.join(k_notdir, ".aos"), "a file\n")
    k_isdir = kern("pathdir")
    os.makedirs(os.path.join(k_isdir, D + "path"))
    k_fifo = kern("pathfifo")
    os.makedirs(os.path.join(k_fifo, D))
    os.mkfifo(os.path.join(k_fifo, D + "path"))
    k_perm = kern("pathperm", {D + "path": "bin/run\n"})
    os.chmod(os.path.join(k_perm, D + "path"), 0)
    k_dirperm = kern("dirperm", {D + "path": "bin/run\n"})
    os.chmod(os.path.join(k_dirperm, D), 0o600)        # readable, not searchable
    k_loop = kern("pathloop")
    os.makedirs(os.path.join(k_loop, D))
    os.symlink("path", os.path.join(k_loop, D + "path"))
    k_dpath = kern("pathdangling")
    os.makedirs(os.path.join(k_dpath, D))
    os.symlink("nowhere", os.path.join(k_dpath, D + "path"))
    k_dfmt = kern("fmtdangling")
    os.makedirs(os.path.join(k_dfmt, D))
    os.symlink("nowhere", os.path.join(k_dfmt, D + "format"))
    k_lpath = kern("pathlink", {"decl/p": "bin/run\n", "bin/run": "x"})
    os.makedirs(os.path.join(k_lpath, D))
    os.symlink("../../../../decl/p", os.path.join(k_lpath, D + "path"))

    env = clean_env(AOS_EXEC_BIN=fake)
    q = dict(env, AOS_RUN_QUIET="1")

    def P(k, name="path"):
        return os.path.join(k, D + name)
    RULE = "a declaration's first line is printable ASCII (0x20-0x7e) up to the first \\n"
    # (name, argv after the program, env, cwd, what sh does: same | stop | differs, expected (rc, [bytes in out+err]))
    cases = [
        ("help", ["-h"], env, None, "same", None),
        ("help-long", ["--help"], env, None, "same", None),
        ("no args", [], env, None, "same", None),
        ("--kernel without value", ["--kernel"], env, None, "same", None),
        ("unknown flag", ["-x", "y"], env, None, "same", None),
        ("'-' is a CMD", ["-", "--kernel", k_plain], env, None, "same", None),
        ("no kernel", ["/bin/x"], env, None, "same", None),
        ("AOS_KERNEL", ["/bin/x", "a"], dict(env, AOS_KERNEL=k_plain), None, "same", None),
        ("empty --kernel does not fall back to AOS_KERNEL", ["--kernel", "", "/bin/x"],
         dict(env, AOS_KERNEL=k_plain), None, "same", None),
        ("CMD --kernel K ARGS", ["/bin/x", "--kernel", k_plain, "a", "--kernel", "b"], env, None, "same", None),
        ("CMD --kernel=K ARGS", ["/bin/x", "--kernel=" + k_plain, "a"], env, None, "same", None),
        ("--kernel K -- CMD", ["--kernel", k_plain, "--", "-weird", "a"], env, None, "same", None),
        ("CMD --kernel (no value) is an argument", ["/bin/x", "--kernel"], dict(env, AOS_KERNEL=k_plain), None, "same",
         None),
        ("kernel not a directory", ["/bin/x", "--kernel", fake], env, None, "same", None),
        ("relative kernel with ..", ["/bin/x", "--kernel", "u/plain/../plain/"], env, S, "same", None),
        ("kernel '.'", ["/bin/x", "--kernel", "."], env, k_plain, "same", None),
        # ---- declaration lines
        ("declared path", ["/bin/x", "--kernel", k_rel], env, None, "same", (0, ["[%s/bin/run]" % k_rel])),
        ("declared path, no \\n at the end", ["/bin/x", "--kernel", k_releof], env, None, "same",
         (0, ["[%s/bin/run]" % k_releof])),
        ("declared path, CRLF refused (0x0d)", ["/bin/x", "--kernel", k_relcrlf], env, None, "same",
         (2, ["%s: byte 0x0d at offset 7 of the first line; %s; 0x0d is \\r: write the file with \\n line ends, "
              "not \\r\\n" % (P(k_relcrlf), RULE)])),
        ("declared path, CR in the middle refused", ["/bin/x", "--kernel", k_relcr], env, None, "same",
         (2, ["byte 0x0d at offset 7"])),
        ("declared path, trailing space is part of the value", ["/bin/x", "--kernel", k_relsp], env, None, "same",
         (0, ["[%s/bin/run ]" % k_relsp])),
        ("declared path with a tab refused", ["/bin/x", "--kernel", k_reltab], env, None, "same",
         (2, ["byte 0x09 at offset 7"])),
        ("declared path with DEL refused", ["/bin/x", "--kernel", k_reldel], env, None, "same",
         (2, ["byte 0x7f at offset 5"])),
        ("declared path with NUL refused", ["/bin/x", "--kernel", k_relnul], env, None, "same",
         (2, ["byte 0x00 at offset 3"])),
        ("NUL after the first line is not looked at", ["/bin/x", "--kernel", k_relnul2], env, None, "same",
         (0, ["[%s/bin/run]" % k_relnul2])),
        ("empty first line = default", ["/bin/x", "--kernel", k_empty], env, None, "same",
         (0, ["[%s/.aos/exec]" % k_empty])),
        ("empty path file = default", ["/bin/x", "--kernel", k_empty0], env, None, "same",
         (0, ["[%s/.aos/exec]" % k_empty0])),
        ("absolute path refused", ["/bin/x", "--kernel", k_abs], env, None, "same",
         (2, ['path: "/abs/entry" must be relative to the kernel'])),
        ("absolute path with ' (no escaping)", ["/bin/x", "--kernel", k_absq], env, None, "same",
         (2, ['"/it\'s" must be'])),
        ("absolute path with ' \" \\ (no escaping)", ["/bin/x", "--kernel", k_absqq], env, None, "same",
         (2, ['"/a\'b"c\\d" must be'])),
        ("first line of 4096 bytes is fine", ["/bin/x", "--kernel", k_max], env, None, "same",
         (2, ["has no entry at " + "a" * LINE_MAX + " ("])),
        ("4096 bytes, no \\n, is fine", ["/bin/x", "--kernel", k_maxeof], env, None, "same",
         (2, ["has no entry at " + "b" * LINE_MAX + " ("])),
        ("first line of 4097 bytes refused", ["/bin/x", "--kernel", k_long], env, None, "same",
         (2, ["%s: the first line is longer than 4096 bytes" % P(k_long)])),
        ("too long is said before a bad byte", ["/bin/x", "--kernel", k_longbad], env, None, "same",
         (2, ["longer than 4096 bytes"])),
        ("NUL bytes count in the length", ["/bin/x", "--kernel", k_longnul], env, None, "same",
         (2, ["longer than 4096 bytes"])),
        ("format aos-exec", ["/bin/x", "--kernel", k_fmt_ok], env, None, "same", (0, ["argv:"])),
        ("format aos-exec, no \\n at the end", ["/bin/x", "--kernel", k_fmt_okeof], env, None, "same", (0, ["argv:"])),
        ("format aos-exec CRLF refused", ["/bin/x", "--kernel", k_fmt_okcr], env, None, "same",
         (2, ["%s: byte 0x0d at offset 8" % P(k_fmt_okcr, "format")])),
        ("format 'aos-exec ' (trailing space) is another format", ["/bin/x", "--kernel", k_fmt_oksp], env, None,
         "same", (2, ['has format "aos-exec "'])),
        ("empty format first line = default aos-exec", ["/bin/x", "--kernel", k_fmt_empty], env, None, "same",
         (0, ["argv:"])),
        ("empty format file = default aos-exec", ["/bin/x", "--kernel", k_fmt_empty0], env, None, "same",
         (0, ["argv:"])),
        ("other format: the description's first line, not stripped", ["/bin/x", "--kernel", k_fmt], env, None,
         "same", (2, ['has format "aos-inst/1"', "the kernel says:   declared description \n"])),
        ("other format: exec/description (old place) is not read", ["/bin/x", "--kernel", k_fmt_old1], env, None,
         "same", (2, ["the kernel says: (no description)\n"])),
        ("other format: .aos/description (old place) is not read", ["/bin/x", "--kernel", k_fmt_old2], env, None,
         "same", (2, ["the kernel says: (no description)\n"])),
        ("other format, no description", ["/bin/x", "--kernel", k_fmt_none], env, None, "same",
         (2, ["(no description)"])),
        ("other format, empty first line of the description", ["/bin/x", "--kernel", k_fmt_blank], env, None, "same",
         (2, ["the kernel says: (no description)\n"])),
        ("other format, description CRLF: \\r kept", ["/bin/x", "--kernel", k_fmt_crlf], env, None, "same",
         (2, ["the kernel says: with CR\r\n"])),
        ("other format, description in UTF-8, as is", ["/bin/x", "--kernel", k_fmt_uni], env, None, "same",
         (2, ["the kernel says: 　  根 kernel 的說明 \n".encode().decode("latin-1")])),
        ("description not UTF-8: raw bytes", ["/bin/x", "--kernel", k_fmt_baddesc], env, None, "same",
         (2, ["the kernel says: bad \xff byte\n"])),
        ("description with NUL: NUL left out", ["/bin/x", "--kernel", k_fmt_nuldesc], env, None, "same",
         (2, ["the kernel says: nul  byte\n"])),
        ("description of 20000 bytes on one line", ["/bin/x", "--kernel", k_fmt_longdesc], env, None, "same",
         (2, ["the kernel says: " + "w" * 20000 + "\n"])),
        ("description is a folder", ["/bin/x", "--kernel", k_fmt_dirdesc], env, None, "same",
         (2, ["(no description)"])),
        ("format with non-ASCII refused", ["/bin/x", "--kernel", k_fmt_nonascii], env, None, "same",
         (2, ["byte 0xc3 at offset 3"])),
        ("format with a tab refused", ["/bin/x", "--kernel", k_fmt_tab], env, None, "same",
         (2, ["byte 0x09 at offset 1"])),
        ("no entry", ["/bin/x", "--kernel", k_noentry], env, None, "same", None),
        ("dangling entry symlink still counts", ["/bin/x", "--kernel", k_dangling], env, None, "same", None),
        ("path not UTF-8 on line 1 refused", ["/bin/x", "--kernel", k_bad1], env, None, "same",
         (2, ["byte 0xff at offset 4"])),
        ("path not UTF-8 on line 2: not looked at", ["/bin/x", "--kernel", k_bad2], env, None, "same", (0, ["argv:"])),
        ("path cut UTF-8 after line 1: not looked at", ["/bin/x", "--kernel", k_bad3], env, None, "same", None),
        # ---- not there vs there but not readable
        (".aos is a file: stop", ["/bin/x", "--kernel", k_notdir], env, None, "same",
         (2, ["cannot read %s: Not a directory" % P(k_notdir)])),
        ("path is a directory: stop", ["/bin/x", "--kernel", k_isdir], env, None, "same",
         (2, ["cannot read %s: not a regular file" % P(k_isdir)])),
        ("path is a FIFO: stop, no hang", ["/bin/x", "--kernel", k_fifo], env, None, "same",
         (2, ["cannot read %s: not a regular file" % P(k_fifo)])),
        ("path symlink loop: stop", ["/bin/x", "--kernel", k_loop], env, None, "same",
         (2, ["cannot read %s: Too many levels of symbolic links" % P(k_loop)])),
        ("path dangling symlink = not there = default", ["/bin/x", "--kernel", k_dpath], env, None, "same",
         (0, ["[%s/.aos/exec]" % k_dpath])),
        ("format dangling symlink = not there = aos-exec", ["/bin/x", "--kernel", k_dfmt], env, None, "same",
         (0, ["argv:"])),
        ("path symlink to a file is followed", ["/bin/x", "--kernel", k_lpath], env, None, "same",
         (0, ["[%s/bin/run]" % k_lpath])),
        ("K under /proc: note", ["/bin/x", "--kernel", "/proc/self/cwd"], env, k_plain, "same", None),
        ("K under /proc: AOS_RUN_QUIET", ["/bin/x", "--kernel", "/proc/self/cwd"], q, k_plain, "same", None),
        ("aos-exec from the proto9 build (no AOS_EXEC_BIN)", ["/bin/x", "--kernel", k_plain, "a"], clean_env(), None,
         "same", None),
        ("no aos-exec anywhere", ["/bin/x", "--kernel", k_plain], dict(clean_env(), PATH="/usr/bin"), None,
         "same", None),
    ]
    if os.getuid() != 0:
        cases += [
            ("path unreadable: stop", ["/bin/x", "--kernel", k_perm], env, None, "same",
             (2, ["cannot read %s: Permission denied" % P(k_perm)])),
            ("exec/ folder not searchable: stop", ["/bin/x", "--kernel", k_dirperm], env, None, "same",
             (2, ["cannot read %s: Permission denied" % P(k_dirperm)])),
            ("description unreadable", ["/bin/x", "--kernel", k_fmt_permdesc], env, None, "same",
             (2, ["the kernel says: (no description)\n"])),
        ]

    def run(impl, argv, e, cwd):
        try:
            r = subprocess.run([IMPLS[impl]] + argv, capture_output=True, env=e, cwd=cwd, timeout=10)
            return r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            return "timeout", b"", b""

    for name, argv, e, cwd, sh_mode, want in cases:
        if name == "no aos-exec anywhere":
            # the proto9 build is found first; copy the programs where ../../cpp (../../../cpp for C) is empty
            iso = os.path.join(S, "iso", "a", "b", "c")
            os.makedirs(os.path.join(iso, "build"), exist_ok=True)
            got = {}
            for impl, src in (("py", PY), ("c", C), ("sh", SH)):
                dst = os.path.join(iso, "build", "aos-run") if impl == "c" else os.path.join(iso, impl + "-aos-run")
                shutil.copy(src, dst)
                r = subprocess.run([dst] + argv, capture_output=True, env=e, timeout=30)
                got[impl] = (r.returncode, r.stdout, r.stderr)
        else:
            got = {impl: run(impl, argv, e, cwd) for impl in IMPLS}
        p = got["py"]
        if want is not None:
            text = (p[1] + p[2]).decode("latin-1")
            miss = [w for w in want[1] if w not in text]
            check("U %s: Python does what the rule says (rc %s)" % (name, want[0]), p[0] == want[0] and not miss,
                  "py %r\nmissing %r" % (p, miss) if (p[0] != want[0] or miss) else "")
        check("U %s: C = Python" % name, got["c"] == p, "py %r\nc  %r" % (p, got["c"]) if got["c"] != p else "")
        s = got["sh"]
        if sh_mode == "same":
            check("U %s: sh = Python" % name, s == p, "py %r\nsh %r" % (p, s) if s != p else "")
        elif sh_mode == "stop":
            check("U %s: sh stops and says so (Python: rc %s)" % (name, p[0]),
                  s[0] == 2 and b"the sh version stops here" in s[2] and s[1] == b"",
                  "py %r\nsh %r" % (p, s))
        else:
            print("NOTE U %s: sh differs (expected, see README)\n     py %r\n     sh %r" % (name, p, s))
    os.chmod(os.path.join(k_dirperm, D), 0o755)          # so the scratch folder can be removed
    os.chmod(os.path.join(k_perm, D + "path"), 0o644)
    os.chmod(os.path.join(k_fmt_permdesc, DESC), 0o644)

    # the environment aos-exec gets
    envs = {}
    for impl in IMPLS:
        r = subprocess.run([IMPLS[impl], "/bin/x", "--kernel", k_plain], capture_output=True, text=True,
                           env=clean_env(AOS_EXEC_BIN=fake_env, SHLVL="1"), timeout=30)
        envs[impl] = dict(l.split("=", 1) for l in r.stdout.splitlines() if "=" in l)

    def diff(a, b):
        ks = sorted(set(a) | set(b))
        return ["%s: %r -> %r" % (k, a.get(k), b.get(k)) for k in ks if a.get(k) != b.get(k)]
    dc, ds = diff(envs["py"], envs["c"]), diff(envs["py"], envs["sh"])
    check("U environment aos-exec gets: C = Python", not dc, "\n".join(dc))
    print("NOTE U environment aos-exec gets, sh vs Python: %s" % ("; ".join(ds) or "same"))


# ---------------------------------------------------------------- kernel-exec-1129/run.py, per version
def kexec(impl, S, n):
    spec = importlib.util.spec_from_file_location("kexec_run_%s" % impl, os.path.join(KEXEC, "run.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.AOS_RUN = IMPLS[impl]
    results_json = os.path.join(KEXEC, "results", "run.json")
    redirected = os.path.join(S, "kexec-%s-run.json" % impl)

    def open_(p, *a, **k):
        if os.path.abspath(str(p)) == results_json:
            p = redirected
        return open(p, *a, **k)
    m.open = open_
    orig_build = m.build
    exp_at = "%s=%s" % (KEXEC, KEXEC)

    def build_(out, *args):
        if exp_at in args:          # every version gets the same packs
            args = list(args) + ["--at", "%s=%s" % (HERE, HERE)]
        return orig_build(out, *args)
    m.build = build_
    saved_env, saved_argv = dict(os.environ), sys.argv
    os.environ["TMPDIR"] = os.path.join(S, "kexec-" + impl)
    os.makedirs(os.environ["TMPDIR"])
    sys.argv = ["run.py", "--n", str(n)]
    print("---- kernel-exec-1129/run.py with AOS_RUN = %s" % IMPLS[impl])
    sys.stdout.flush()
    try:
        rc = m.main()
    except SystemExit as e:
        rc = "SystemExit %s" % e
    finally:
        os.environ.clear()
        os.environ.update(saved_env)
        sys.argv = saved_argv
    np = sum(1 for r in m.RESULTS if r["ok"])
    failed = [r["name"].split(" ")[0] for r in m.RESULTS if not r["ok"]]
    check("kernel-exec-1129 checks with the %s aos-run: %d passed, %d failed%s" % (
        impl, np, len(m.RESULTS) - np, (" (" + " ".join(failed) + ")") if failed else ""),
        rc == 0 and np == len(m.RESULTS) and np > 0, "main() returned %r" % (rc,))
    return np, len(m.RESULTS) - np


# ---------------------------------------------------------------- timing
def timing(S, n):
    cfg = os.path.join(S, "boot", "daemon.json")
    os.makedirs(os.path.dirname(cfg))
    shutil.copy(BOOT_CFG, cfg)
    log = open(os.path.join(S, "boot", "daemon.log"), "w")
    p = subprocess.Popen([DAEMON, cfg], stdout=subprocess.PIPE, stderr=log, env=clean_env())
    line = p.stdout.readline().decode()
    mm = re.match(r"export AOS_ROOT=(/proc/(\d+)/cwd)", line)
    if not mm:
        p.terminate()
        p.wait(15)
        check("timing: private daemon started", False, "first line %r; log %s" % (line, log.name))
        return {}
    R = mm.group(1)
    print("timing daemon %s (launcher pid %d)" % (R, p.pid))
    env = clean_env()
    calls = {
        "Python aos-run /usr/bin/true --kernel $AOS_ROOT": [PY, "/usr/bin/true", "--kernel", R],
        "C aos-run /usr/bin/true --kernel $AOS_ROOT": [C, "/usr/bin/true", "--kernel", R],
        "sh aos-run /usr/bin/true --kernel $AOS_ROOT": [SH, "/usr/bin/true", "--kernel", R],
        "entry directly: $AOS_ROOT/.aos/exec /usr/bin/true": [R + "/.aos/exec", "/usr/bin/true"],
        "aos-exec $AOS_ROOT/.aos/exec /usr/bin/true": [AOS_EXEC, R + "/.aos/exec", "/usr/bin/true"],
        "Python aos-run -h (start-up only)": [PY, "-h"],
        "C aos-run -h": [C, "-h"],
        "sh aos-run -h": [SH, "-h"],
    }
    xs = {k: [] for k in calls}
    bad = {k: [] for k in calls}
    try:
        for i in range(n):                      # interleaved, so drift hits all the same
            for k, argv in calls.items():
                t0 = time.monotonic_ns()
                r = subprocess.run(argv, capture_output=True, env=env, timeout=60)
                xs[k].append((time.monotonic_ns() - t0) / 1e6)
                if r.returncode != 0:
                    bad[k].append((r.returncode, r.stderr[-300:]))
    finally:
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(15)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(5)
        log.close()
    out = {}
    print("timing (median of %d, ms, whole call from subprocess.run):" % n)
    for k in calls:
        med = statistics.median(xs[k])
        out[k] = med
        print("  %-55s %7.2f   (min %.2f, max %.2f)" % (k, med, min(xs[k]), max(xs[k])))
    check("timing: every timed call exited 0 (%d each)" % n, not any(bad.values()),
          "; ".join("%s: %s" % (k, v[:2]) for k, v in bad.items() if v))
    check("timing: private daemon stopped (launcher rc %s)" % p.returncode, p.returncode is not None)
    return out


def residue(S):
    me = {os.getpid(), os.getppid()}
    procs = []
    for d in os.listdir("/proc"):
        if not d.isdigit() or int(d) in me:
            continue
        try:
            cmd = open("/proc/%s/cmdline" % d, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError:
            continue
        if (S in cmd or "aos-run-1130" in cmd) and "run.py" not in cmd:
            procs.append("%s %s" % (d, cmd[:120]))
    return procs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30, help="runs per timing")
    ap.add_argument("--kexec-n", type=int, default=3, help="--n given to kernel-exec-1129/run.py (its cost part)")
    ap.add_argument("--skip-kexec", action="store_true")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    base = os.environ.get("TMPDIR") or os.path.expanduser("~/.aos/scratch/aos-run-1130")
    os.makedirs(base, exist_ok=True)
    S = tempfile.mkdtemp(prefix="run-", dir=base)
    print("scratch %s" % S)
    r = subprocess.run(["make", "-C", HERE], capture_output=True, text=True)
    check("make: build/aos-run (static C)", r.returncode == 0 and os.access(C, os.X_OK), (r.stdout + r.stderr).strip())
    for need in (DAEMON, AOS_EXEC):
        if not os.access(need, os.X_OK):
            raise SystemExit("missing %s" % need)
    before_json = open(os.path.join(KEXEC, "results", "run.json"), "rb").read()
    try:
        unit(S)
        counts = {}
        if not a.skip_kexec:
            for impl in ("py", "c", "sh"):
                counts[impl] = kexec(impl, S, a.kexec_n)
        t = timing(S, a.n)
    finally:
        after_json = open(os.path.join(KEXEC, "results", "run.json"), "rb").read()
    check("kernel-exec-1129/results/run.json not rewritten", before_json == after_json)
    time.sleep(0.3)
    left = residue(S)
    check("residue: no process naming this run or this folder", not left, "\n".join(left))
    if not a.keep:
        shutil.rmtree(S, ignore_errors=True)
    np = sum(1 for _, ok in RESULTS if ok)
    print("kernel-exec checks: %s" % ", ".join("%s %d/%d" % (k, v[0], v[0] + v[1]) for k, v in counts.items()))
    if t:
        print("timing medians (ms): " + ", ".join("%s %.2f" % (k.split(" /usr")[0].split(":")[0], v) for k, v in t.items()))
    print("SUMMARY %d passed, %d failed" % (np, len(RESULTS) - np))
    return 0 if np == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
