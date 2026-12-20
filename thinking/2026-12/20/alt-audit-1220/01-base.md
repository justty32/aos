Audit findings, part 1 of 2: proto9 code under lib/base, the aos launcher and the installer, checked against proto9/spec/base (not base/ext).

# alt-audit-1220 item 1: base, code against spec

Scope read: spec/base main*, call*, decl*, impl.md, cmd/, req/, home/. Code: lib/base/cmd/* (the `aos` launcher is `lib/base/cmd/aos`; `proto9/aos/` holds only `__pycache__`), aosmt.py, req/aosreq.py, aossock.py, aoswire.py, aosserve.py, aoscaller.py, aoslater.py, layout-check, decl-check, declrun.py, declref.py, aos-inst, aoshelp.py, aosargs.py, iface/aosiface.py, aospath.py, install/install*. aosfile/aosdata/aoslimit/aoslog*/aostime implement other specs (impl, agent, proc) and were only skimmed for base rules; none apply.

Snippets ran in `mktemp -d` folders under /tmp, and they called decl-check, declrun, aosquick, aoshelpobj and aosops directly. Nothing ran `aos` or touched `~/aos`.

## F1 HIGH: the decl checker does not stop at the time limit; one require can hold it for as long as any process keeps its pipes open

- Spec: `proto9/spec/base/decl.md:104`: "On the limit the checker sends SIGTERM to the require's process group, waits 0.5 s, then SIGKILL; the require fails." `decl.md:74`: aos-inst runs argv "in its own process group".
- Code: `proto9/lib/base/declrun.py:32-40`. After the SIGKILL it calls `p.communicate()` with no timeout, which waits for EOF on stdout and stderr. `proto9/lib/base/aos-inst:84` starts the command with `start_new_session=True` and without its own stdout, so the command shares the checker's pipes but is not in the group the checker kills.
- What happens: an inst-way require (the default way) whose command ignores SIGTERM. The checker's SIGTERM is forwarded and ignored, and the SIGKILL kills only aos-inst. The command keeps the pipes, and the checker blocks until the command exits. Ran `{"requires": [["sh","-c","trap '' TERM; sleep 6; exit 0"]]}` with the limit at 2000 ms: the report says `timeout 2000ms  6015ms` and the checker returned after 6 s. With `sleep 600` it would sit for 10 minutes. The shell way does the same with `setsid cmd &`.
- Confidence: verified by running a snippet.

## F2 MED: a require that exits 0 is reported `timeout` (fail) when a background child still holds its stdout

- Spec: `decl.md:108`: "Its exit code, and nothing else: 0 passes, anything else fails." `decl.md:110`: "Output is never read to decide."
- Code: `declrun.py:32` uses `p.communicate(data, timeout=limit)`. The timeout covers EOF on the pipes, not the process's exit.
- What happens: `declrun.run(['/bin/sh','-c','sleep 4 & exit 0'], None, env, 2000)` returns `(0, True, 2001, '')`: exit code 0 and timed out. decl-check then reports `fail … timeout 2000ms`. A require that starts something in the background without redirecting its output never passes.
- Confidence: verified by running a snippet.

## F3 MED: `timeout_ms: 0` takes away the time limit instead of giving 1000 ms

- Spec: `decl.md:104`: "In the inst way with `timeout_ms` N, N + 1000 ms." `decl-detail.md:54`: timeout_ms is "a non-negative integer".
- Code: `proto9/lib/base/decl-check:149`: `limit = (tm + 1000 if tm else 0) if type(tm) is int and tm >= 0 else 2000`. Then `declrun.py:32` gets `timeout=None` when the limit is 0. `aos-inst:99` also treats 0 as "no limit".
- What happens: `{"argv":["sh","-c","sleep 4; exit 0"],"timeout_ms":0}` gives `ok … exit 0 4016ms`, which is 4 s past the 1000 ms the spec gives. A require that never ends hangs the check.
- Confidence: verified by running a snippet.

## F4 MED: a `$ref` that cannot be resolved inside `requires` does not make the file bad: the other requires still run

- Spec: `decl.md:43`: "The checker resolves it before anything runs." `decl.md:44`: a bad file "fails". `decl-detail.md:29`: a file is bad when "A `$ref` cannot be resolved". `decl-detail.md:31`: "A bad file adds one failure and runs nothing". `impl.md:17`: "reads and resolves `$ref` once per file."
- Code: `decl-check:59` resolves only `envs` and `use` in `load_decl`. `decl-check:130-135` resolves each require only when its turn comes, and a failure there is reported `not run` and counted as a failed require.
- What happens: `{"requires": [ok-require, ["x"], {"$ref":"nope.json#/a"}]}` runs requires 0 and 1. Require 2 is reported `fail decl.json#/requires/2 not run …bad $ref…`, and the summary says `… 2 failed, 1 files, 0 bad`. The spec expects a single `fail decl.json bad file: …` line, nothing run, and `1 bad`. The exit code is still 1, but requires ran from a file that should have run nothing (they may change things in `test/`).
- Confidence: verified by running a snippet.

## F5 MED: `bin/` holds names that are not `aos` and do not start with `aos-`

- Spec: `proto9/spec/base/home/main.md:13`: "Every name in it is `aos` or starts with `aos-`."
- Code: `proto9/install/install-bin:15-17` links `kernel layout-check llm-kernel eca-llm webchat webchat-llm eca-usage me` into `$D/bin/` without the prefix. The comment calls them transitional, and `install:14` says the same.
- What happens: every install puts 8 names in `bin/` that the rule forbids. This is knowingly temporary, but it is not marked anywhere in the spec.
- Confidence: verified by reading.

## F6 MED: `aos help <plain folder> <word>` prints nothing at all and exits 1

- Spec: `proto9/spec/base/cmd/help.md:73-78`: when X neither takes requests nor has its own exec metatable, and the first word does not name an attached `X/<word>`, "Print one stderr sentence stating what X is and what to type next" with exit code 1. `cmd/main-detail.md:83`: that sentence "names X, says what X is, and ends with what to type".
- Code: `proto9/lib/base/cmd/aoshelpobj.py:43-45` returns None when words are given and none of them is attached. That leaves `kind` None, so `:91-108` has no notes, no groups and an empty listing, and returns `NOTHING` silently. The sentence is only built in the `kind == 'attached'` branch (`:94-98`), and that branch is reached only with no words.
- What happens: `aoshelpobj.main('<tmp>/plain', ['foo'], …)` returns `rc 1 said []`. Without `foo` it says the expected sentence.
- Confidence: verified by running a snippet.
