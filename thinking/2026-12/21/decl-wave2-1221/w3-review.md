This file holds opus's adoption table for Argon's review of the wave 3 plan (w3-plan.md); each item was checked against the code it cites before adopting, and w3-plan.md was revised after it.

# decl-wave2-1221 / w3-review

← [w3-plan](w3-plan.md)｜[w3-fable](w3-fable.md)｜[review (wave 2)](review.md)

Raw text: `~/aos/scratch/decl-wave2-1221-argon-w3.out` (not in the repo). 21 items, 14 MUST, 7 COULD. Adopted 17, partly 4, rejected 0. `S=proto9/spec`, `T=proto9/test`, `L=proto9/lib`.

| # | Argon said | Adopt | Checked / how |
|---|---|---|---|
| 1 | `skip:` is never seen: on exit 0 the checker prints only `ok … exit 0 …ms` | yes | `L/base/decl-check:157-159`; the spec says so too: `S/base/cmd/decl.md:33` "the reason (only on `fail`)". The `skip:` FAIL rule and "a plain pass says skip:" are gone. fit-test instead runs a **canary** at start: a spec folder inside `T/fit/` (not `S`) whose `test/` has one gated require per word that exits 1 after the guard; with each word set it must not fit, with none it must fit. Proves the variable reaches requires and the guard opens. Showing skips on plain `--test` is a checker and spec change: question 2b (w3-plan-2.md §6). |
| 2 | slow and real gates collide in `agent/eca*` `test/`; real rows also run stub-written tests on a real CLI | partly | A test may need several words; a cost test skipping in `--slow` is correct, which item 1 already removed as a FAIL. For the second half: every `agent/eca`, `eca-a2a`, `eca/claude` test that assumes a CLI that never answers starts with "the CLI on X's llm line answers `--version`, then `exit 0`" (optional-item form, writing-decl "Optional items"); line 7 first runs the whole `test/` on the real eca with `cost` unset and the call counter on: any FAIL or any new call gets that guard. Real rows keep `stop slow cost`. |
| 3 | static `envs` check is incomplete | yes | Replaced by a grep: the variable's name appears in `S/**/test/` only inside the guard script; anything else FAILs. |
| 4 | re-probe is unspecified | yes | After a slow/real cell: `aos-decl-check X --spec Y` (read-only, the four places) must fit, then the "as found" lists compare. |
| 5 | `aos-inst` SIGKILLs 0.3 s after SIGTERM: a restart trap cannot finish | partly | The 0.3 s is for a TERM forwarded from the checker (`L/base/aos-inst:96-99`); on its own `timeout_ms` it waits 2 s (:104-110), but the checker kills the group at `timeout_ms`+1000 (`decl-check:144`, `declrun.py:57-62`, 0.5 s). So a trap has about 1 s either way. Fix: the restart helper keeps its own deadline 3 s inside `timeout_ms`, and its trap starts X **detached** (`setsid … &`, outside the group: decl-detail.md:81 "a child that left the group is not stopped"). fit-test's re-probe still FAILs a dead X. |
| 6 | `spec-zh gen` in step 0 breaks AGENTS.md | yes | AGENTS.md:21 "中文頁不進 repo，線不產". Removed. |
| 7 | `registry: off` restart leaves children stopped | yes | `S/proc/kernel/registry.md`. That cell uses its own NK; its trap restores `conf.json` and starts the children. |
| 8 | `--slow` near 15 min; `peer-sync` adds +2 min to every default `test/run` | yes | `fit-test --slow` and `--real` now run **only** their tables (and only their builders after core); `test/run --slow` runs default fit-test, then `fit-test --slow`. `--slow` alone ≤10 min. peer-sync's default share goes to question 3 (w3-plan-2.md §6). |
| 9 | 40-call cap: per run? checked late | yes | Per `fit-test --real` run; checked after each cell, abort on cap. |
| 10 | `tmux -L fit-real-<pid>` cannot work | yes | `L/agent/eca/ecascreen.py:12,17`: always `aos-eca-<sha1(root)[:10]>`, already its own server. Trap runs `tmux -L <that name> kill-server` per real eca after `aos-shutdown`. The name stops being a question. |
| 11 | Claude Code's folder-trust question blocks screen tests | yes | `L/agent/eca/ecallmscreen.py:40-42` (`waits_on_trust`). Real ecas run with `--cwd` set to one fixed folder trusted once by hand; part of question 4's manual step (w3-plan-2.md §6). The fixture does not write into the config dir (user.md: no reading its login files). |
| 12 | no guard against falling back to `~/.claude` | yes | `L/agent/eca/ecalib.py:69`. `tree-real-eca.sh` refuses to build when `CLAUDE_CONFIG_DIR` is unset or is `$HOME/.claude` (unless he picks 4b). Passed to the ecas by `kernel exec --env`. |
| 13 | `usage.jsonl` misses screen turns | yes | Confirmed: `ecallmscreen.py:38-39` returns without `keep_usage` (`ecallmusage.py:62`). Argon's `events.jsonl` source was not found in `L/agent/eca/*.py`; step 7a's lead picks a verified source, else each screen test counts its own turns into the harness total. |
| 14 | `mem_peak` needs user systemd; line 7 too big | partly | The code reads cgroup v2 at `/sys/fs/cgroup` (`L/agent/eca/kernel/ecakmeasure.py:9`), not the user bus; the ledger has `measured: false` (`ecakledger.py:22`). The test accepts either form the spec allows and lists the machine's case. Line 7 split: 7a off-screen, 7b screen, one after the other. |
| 15 | `test/run --slow` never reaches peer-sync's slow cases | yes | `test/run --slow` passes `--slow` to `peer-sync` too. |
| 16 | git isolation, two-root teardown | yes | As `T/base/peer-link.sh:11-12` (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_SYSTEM=/dev/null`, `-c commit.gpgsign=false`); trap `aos-shutdown`s both roots, then `rec_pid`s. |
| 17 | ownership of `T/run`; `--spec` must filter the new tables | yes | Lead adds `peer-sync` to `T/run` HARNESSES and `T/README.md`; `--spec` limits `slow-*`/`real-*` rows too (step 0). |
| 18 | line 5 overloaded | yes | Butler (`S/agent/attention`) and webchat limits (`S/webchat`) move to line 4. |
| 19 | Q2a (w3-plan-2.md §6) misstates plain `--test` | yes | Rewritten: gated tests pass silently; 2b adds the checker change. |
| 20 | Q1 and Q3 (w3-plan-2.md §6) disagree on peer-sync's +2 min | yes | Question 3 now says the default `test/run` grows ~2 min, with the option to put peer-sync under `--slow`. |
| 21 | Q4a (w3-plan-2.md §6) `~/.claude-test` hits user.md:41 | partly | user.md:41 "不在 `~/` 底下新開夾" is why it is his question, not ours. Argon's `$XDG_CONFIG_HOME` is `~/.config`, still under `~/`. Options now name the rule; the trusted `--cwd` folder joins the same question. |

Argon's proposals B1–B6 are folded into the rows above; B1's harness-set log variable was not taken (a second variable read by spec scripts would be another name for him; the canary covers the harness).
