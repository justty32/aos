Audit findings, part 2 of 2: the LOW findings and the unverified leads for item 1 (base) of alt-audit-1220.

# alt-audit-1220 item 1: base, code against spec (continued)

## F7 LOW: `aos help` can wait for the exec side much longer than its limit, or forever, and loses an answer that was already given

- Spec: `proto9/spec/base/cmd/help.md:68`: "Do not wait indefinitely for either side; give up and explain on stderr." `proto9/spec/base/impl.md:11`: it waits 2 seconds, then "stops the program, and counts that side as failed."
- Code: `proto9/lib/base/cmd/aosquick.py:22-29`. On timeout it calls `os.killpg` and then `p.communicate()` with no timeout. This is the same pipe-EOF wait as F1 and F2.
- What happens: `run_quick(['/bin/sh','-c','setsid sleep 5 & sleep 10'])` returned after 5 s instead of 2 s, and with `sleep 1000` it would hang. `run_quick(['/bin/sh','-c','echo hi; sleep 3 & exit 0'])` returns `(TIMED_OUT, '')`: the program answered and exited 0, but its answer is thrown away and reported as "no answer to help within 2 s".
- Confidence: verified by running a snippet.

## F8 LOW: `aos cat -- -x` prints nothing and exits 0; with several paths, the ones after `--` that start with `-` are dropped

- Spec: `proto9/spec/base/cmd/main.md:52`: "everything after `--` is a path". `:83`: "If X is a file, print its content unchanged to stdout."
- Code: `proto9/lib/base/cmd/aosops.py:110` passes `_bi('cat', [p])`, and `:100-101` passes `_bi('cat', opts + paths)`. Both drop the `--`. Then `_cat` (`:250-253`) splits the words again, so `-x` becomes an option and is never opened.
- What happens: in a folder holding a file named `-x`, `plan('cat', ['--','-x'])` gives `{'kind':'builtin','name':'cat','args':['-x']}`. Running it prints nothing and returns rc 0.
- Confidence: verified by running a snippet.

## F9 LOW: a path list is refused when a metatable is there but the recursion guard would skip it

- Spec: `cmd/main.md:95`: "If any would go through a metatable, refuse". `proto9/spec/base/main-metatable.md:49`: inside a running metatable, the same operation on the same object "uses Default behavior and does not run the metatable again".
- Code: `aosops.py:95-99` refuses on `aosmt.find_mt(d, mop, env)` alone. The single-path path (`:106-107`) also checks `aosmt.busy`.
- What happens: X's read metatable runs `aos cat X/f other` (or `aos ls X Y`) on itself. Because of `AOS_MT_BUSY`, neither path would go through a metatable, but the call is refused with exit 2.
- Confidence: verified by reading.

## F10 LOW: install creates the target folder before it refuses a path with white space

- Spec: `proto9/spec/base/home/main.md:76`: "refuse and change nothing". `proto9/spec/base/main-metatable.md:71`: AOS_HOME has "no spaces".
- Code: `proto9/install/install:57` runs `mkdir -p "$D"`. The white-space check is at `:59`, after it.
- What happens: `install "/tmp/a b/home"` exits 2 but leaves `/tmp/a b/home`, and its parents, created.
- Confidence: verified by reading.

## F11 LOW: a symlinked interface folder is never found by name

- Spec: `proto9/spec/base/home/main-detail.md:25`: "A folder symlink counts as that folder, but do not descend into it."
- Code: `proto9/lib/base/iface/aosiface.py:37-40` tests only the folders that `os.walk` visits. With `followlinks=False`, a linked folder is listed in `subs` but never visited, so it is never tested as `d`.
- What happens: `iface/agent/eca -> /elsewhere/eca` (holding a readme.md) is not found for `eca`. The path form `agent/eca` does find it.
- Confidence: verified by reading.

## F12 LOW: the `no use` report line has no time field

- Spec: `proto9/spec/base/cmd/decl.md:33`: a require that ran has the fields "`ok` or `fail`; `<file>#/requires/<i>`; `exit N`, `timeout Nms`, `not run` or `no use: <use>`; the time, `Nms`; …".
- Code: `proto9/lib/base/decl-check:157`: `out("fail", where, "no use: " + use)`. It has 3 fields, while every other kind of line has 4 or more.
- What happens: anything that parses the report by field index (time in field 4) breaks on this line.
- Confidence: verified by reading.

## F13 LOW: `aos decl` and `aos-decl-check` run directly do not give the same exit codes, and `aos decl` does not say what was wrong

- Spec: `cmd/decl.md:25`: `aos-decl-check` run directly "gives the same lines and exit codes". `:50`: on wrong use, "One line on stderr says so, then the usage."
- Code: `proto9/lib/base/cmd/aoschecker.py:12-27` refuses a repeated `--spec`, `--test` or `-v`, and a `--spec` value starting with `-`. `proto9/lib/base/decl-check:69-91` accepts all of these (the last `--spec` wins). `proto9/lib/base/cmd/aos:169` also refuses `aos decl` with exit 2 when `AOS_MTPP` has a refused part, but the checker never looks at `AOS_MTPP`. `aoschecker.py:33-35` prints only `aos: usage: …`, with no line saying what is wrong.
- What happens: `aos decl --check X --spec A --spec B` gives exit 2, while `aos-decl-check X --spec A --spec B` runs the check and gives exit 0 or 1.
- Confidence: verified by reading.

## F14 LOW: layout-check notes `X/<domain>.sock`, `.in` and `.out`, which the spec counts as inside the domain folder

- Spec: `proto9/spec/base/req/top.md:29`: "`X/<domain>.sock`, `X/<domain>.in`, `X/<domain>.out` … count as inside `X/<domain>/`."
- Code: `proto9/lib/base/req/layout-check:12,26-33` accepts only the names in its fixed list, so `X/agent.sock` gets "a file at the top level … best moved".
- What happens: a false note. It is only a note: the exit code is still 0.
- Confidence: verified by reading.

## Unverified leads

- `decl-check:52` rejects `"requires": {"$ref": …}` as "requires missing or not an array" before resolving it. `decl.md:43` allows a `$ref` for "any value in … requires". Whether the requires array itself counts as such a value is not clear from the spec.
- `aosmt.meta_map` (`aosmt.py:122`) and `meta_of` (`:87`) replace `$AOS_HOME/` from `os.environ`, not from the `env` passed to `find_mt`. Callers that pass their own env (`aoscaller.run_capture`, for hooks) may resolve a mapping with a different AOS_HOME than the program will get.
- `aosops.run_mt` and `aosmt.owner` use `os.path.abspath`, which removes `..` without looking at links. `main-detail.md:99` says AOS_OBJ "only completes the path the caller gave", so `X/link/..` could give an AOS_OBJ that differs from the folder the caller reached.
- `aos-inst:85` gives 127 for any `FileNotFoundError`. This includes a script whose `#!` interpreter is missing, which is arguably "cannot start" (126, `decl.md:75`).
