The uninvolved opus review of 02-design and 03-plan, and the coordinator's adoption table (adopt or not, and why).

# 04 Review and adoption

← [README](README.md) · [02-design](02-design.md) · [03-plan](03-plan.md)

Reviewer: an opus that did not take part, read-only, checked against proto9 HEAD code. Argon (live tree) was not used: an uninvolved opus could read the code directly, and no live command was needed.

| # | Finding (severity) | Adopted? | What changes |
|---|---|---|---|
| 1 | Anything the box writes can hold `.ls/.stat/.read/.remove/.exec` or a `meta.json` mapping; `aos ls/stat/cat/rm/call` run those on the caller's side (`aosops.py:105`, `aosmt.py:169`, `aoscall.py:39`). `write_file` keeps the old mode, so handed-in executables stay executable (blocker for stage 2) | Yes | Standing rule for alt and lines: never run `aos` operations (`ls/stat/cat/rm/call/exec`) on the work folders or on test's/test-2's instance; only `aos req K kernel …` and `aos req <P>/agent …` (requests, which only connect to a sock). Take-back copies content only, uses C's mode, refuses new or changed `meta.json`, `.exec`, dot-op names. Do not open work folders in VS Code, direnv, or a git-aware prompt |
| 2 | Restore loses extensions: they live in `P/meta.json`, `P/agent/meta.json`, not `save.json` (`agentext.py:28`); without `llm-self` the adapter goes one-shot (should-fix) | Yes, as proposal B2 | Fresh exec from S already carries `agent, wca` and `llm-self, compact` (S's meta). Restore = exec fresh with `--env PYTHONSAFEPATH=1`, kill, copy only `agent/save.json` and `wca/session.json`, start; check `ext ls` on `P` and `P/agent`. Never copy the old meta.json |
| 3 | Inner box `--proc` likely refused under a nested user namespace; falling back to `--bind /proc` or no pid ns lets inner code reach `/proc/<agent>/root` (should-fix) | Yes | Stage 3 inner box: keep `--unshare-pid`; if a fresh procfs fails, no `/proc` (or tmpfs). Never bind the outer `/proc`. Case 3.1 picks |
| 4 | Take-back: `find -print0`, refuse control / bidi / zero-width characters in names and content, review the diff through a tool, not raw in a terminal (should-fix) | Yes | Into the stage 2 procedure |
| 5 | Inner box hardening: `--unshare-user --disable-userns`, `--unshare-ipc --unshare-uts --unshare-cgroup --new-session --die-with-parent`; `oom_score_adj=1000`; `RLIMIT_FSIZE`; `RLIMIT_NPROC` is per user ns (note) | Yes | Into the stage 3 build brief. `--disable-userns` never on the outer box |
| 6 | R1 confirmed; `--env` beats the `env` list; hooks, tools, llm line inherit it; `PYTHONSAFEPATH` breaks `fake-llm` and `human-llm` (they import from their own folder) (note) | Yes | Scratch case 1.11 checks the real chain (`aos-webchat-llm`, agent, tools, `mail_notify`) under `PYTHONSAFEPATH`; the R1 code fix (`python3 -I -c`) still goes in so the live env var is not the only guard |
| 7 | alt's door is rw: outer code (only if R1 reopens) could replace `door/.sock` or spool letters with a forged `from` (note) | Yes, as a note | Report tells alt: letters from test/test-2 are page-written data, `from` included |
| 8 | Case 1.13: pid 1 is bwrap; its environ has `XDG_RUNTIME_DIR` (note) | Yes | Check the agent's pid, not pid 1 |
| 9 | mem/cpu fine; HOME absent fine; WSL interop: `.exe` cannot run inside (no `/init`); `$AOS_HOME` has no secret files; inner entry must not reuse `needed()` (it adds S); no guard: agreed | Yes | Add a stage 3 case: running a Windows `.exe` fails inside |
| B1 | Take back from the wca's letter, never read the work folder | Partly | Kept as the preferred path for small changes (the letter is the hand-in). For larger edits the line reads the work folder with the content-only copy of #1/#4, while the wca is idle (stage 1–2) or killed (stage 3) |
| B3 | One standing rule in the report: test's and test-2's P, work folders and letters are page-controlled data | Yes | Top of the live command list |
| B4 | Fix the inner `/proc` fallback now | Yes | Same as #3 |
