Argon's full answer (live argon, `agent ask`, 12-21) to the plan review of blueprint-gaps-1221 (prompt: 02-design, 03-plan, collect-code); part (A) review; (B) is 06-argon-b.md; the adoption table is 04-adoption.md.

### (A) Review

1. **`aos()` has no `stdin` plumbing — `mail send` will hang on a terminal, and `goal set` / `mail send` have `-` flag hazards** ([aos_blueprint_run.py:24-31](proto9/tool/blueprint/aos_blueprint_run.py#L24-L31), [agentmail.py:204-205,240-255](proto9/lib/agent/mail/agentmail.py#L204-L205), [agentgoal.py:106-118](proto9/lib/agent/goal/agentgoal.py#L106-L118)):
   - `aos()` calls `subprocess.run(...)` without `input=`, so `agent mail send` inherits `aos-blueprint`'s own stdin and hangs waiting for Ctrl-D when run from a terminal (or sends unrelated piped bytes). Even a letter with no `text` must pass `input=''`.
   - `agent goal set` parses argv with `L.parse_words`, so passing a goal starting with `-` (or containing a `-x` word if ever split) fails as an unknown flag (`02-design §7.4` asks to test this; the code confirms it).
   - `agent mail send` also uses `L.parse_words` and `argparse`: `--topic -x` is misparsed as a flag unless written `--topic=-x`, and `mail send` rejects TAB/control chars in `title`/`topic` and `len(topic) > 80` ([send.md:20,29](proto9/spec/agent/mail/main/send.md#L20)), which `02-design §2`'s call-time checks miss (letting bad letters fail mid-build after exec).

2. **Dropping the post-exec readiness wait introduces a real race under load** (`03-plan` #1, [kernlib.py:231-233](proto9/lib/proc/kernel/kernlib.py#L231-L233), [agent.py:91-106](proto9/lib/agent/agent.py#L91-L106)):
   - `kernel exec` waits at most **0.8 s** for `PROC/.sock` before returning exit 0 (`kernlib.py:231-233`). On a busy host or slow WSL I/O, Python startup for an agent can exceed 0.8 s, so an immediate `ext` or `goal set` call hits exit 127. Also `PROC/.sock` opens at `agent.py:91`, *before* `mail/door/.sock` (`:92`) and `self.up.set()` (`:105`).
   - Passing 5 times on an idle scratch run with `src/human` does not disprove a >0.8 s startup race, while polling `agent status` costs 0 extra sleep when the agent is already up.

3. **Forcing `ext_add={'agent': ['goal']}` on `proc(goal=...)` clashes with shipped sources and `src(ext_add=...)`** (`02-design §1 Q3`, [fsm-text/agent/meta.json:1](proto9/src/fsm-text/agent/meta.json#L1), [eca-claude/agent/meta.json:1](proto9/src/eca-claude/agent/meta.json#L1)):
   - `src/fsm-text` and `src/eca-claude` already list `"goal"` in `agent/meta.json`, and a custom `src(..., ext_add={'agent': ['goal']})` carries it too. Requiring `ext_add={'agent': ['goal']}` on `proc(...)` rejects valid blueprints that get `goal` from their source, and forces redundant `there aos req ... agent ext add goal` lines in `show`/`build` (including `team.py`).
   - Also note for S4 (`03-plan` #1b): [src/human/agent/meta.json:1](proto9/src/human/agent/meta.json#L1) is `["llm-self", "image"]` — it does **not** carry `goal`, so testing case 1(b) needs either a `src()` adding `goal` or `src/fsm-text` (no model call happens on `goal set`).

4. **`mail` `ref()` checks and `check()` target validation have gaps** ([aos_blueprint.py:238-252](proto9/tool/blueprint/aos_blueprint.py#L238-L252), [aos_blueprint_run.py:238-243](proto9/tool/blueprint/aos_blueprint_run.py#L238-L243)):
   - Both `check_refs()` and `_refs_built()` currently scan only `p.env_set`. Both must also inspect `mail[].from` when it is a `Ref`.
   - `_refs_built()` (`aos_blueprint_run.py:241`) only checks strict descendants of `left` (`len(v.proc_ids) > len(ids)`), missing the case where `ref('boss')` points directly to a proc in `left` itself (a wrong/added proc that was skipped).
   - For `proc(mail=...)` or `proc(goal=...)` targeting a `Src`, `check()` must test `<base>/agent` (since `<--src>/<name>` does not exist yet). And when `mail[].from` is a `Ref`, `check()` cannot call `agent status` yet — it should check that the referenced proc's target/base has `agent/`.

5. **`destroy` must NOT run `build`'s full `check()`, and `bsrc.compare()` must not write into `--src`** ([aos_blueprint_run.py:134-152,174](proto9/tool/blueprint/aos_blueprint_run.py#L134-L152), [aos_blueprint_src.py:76-89](proto9/tool/blueprint/aos_blueprint_src.py#L76-L89)):
   - If `destroy` runs `build`'s `check()`, unsetting an `env` var, deleting a `cwd` folder, or stopping a `mail[].from` sender blocks tearing down the tree with exit 2. `destroy`'s check should validate only `AOS_HOME/bin/aos`, root `kernel ls -j`, and (if `srcs`) that `--src` was given, is absolute, and is outside `AOS_HOME` (allowing a missing `--src` dir so a second destroy still prints `not there` and exits 0).
   - `bsrc.make()` creates its temp folder inside `src_dir` (`aos_blueprint_src.py:79`). Splitting `compare()` out must short-circuit `not os.path.lexists(dest)` and create its temp folder in the system temp dir (not `src_dir`), so `compare()` is truly read-only on `src_dir`.

6. **`destroy` traversal order, `AOS_PROC_SELF` prefix bug, and `log`/`ns` matching** (`02-design §1, §3`, `03-plan #2-3`, [kerncalls.py:48-50,232-235](proto9/lib/proc/kernel/kerncalls.py#L48-L50), [kernlib.py:67-68](proto9/lib/proc/kernel/kernlib.py#L67-L68)):
   - "Reverse build order" conflicts with "if a holder differs or is stopped, do not descend into it" if implemented as `reversed(walk(bp.procs))`. S3 must use **recursive post-order** (reverse dict order per level: inspect holder first via parent's `kernel ls -j`, descend only if ours & running, then check `AOS_PROC_SELF` & empty `kernel/procs/`, then `rm --kill`).
   - `AOS_PROC_SELF` check must use `os.path.realpath` on both sides and test `self == x or self.startswith(x + os.sep)` (otherwise `/procs/work2` falsely matches `/procs/work`, and `self == x` would let a caller kill itself).
   - `_differs()` ([aos_blueprint_run.py:246-262](proto9/tool/blueprint/aos_blueprint_run.py#L246-L262)) ignores `log` and `ns` returned by `kernel ls -j` (`kerncalls.py:48-50`), so `destroy` would remove a hand-started proc with `--log` or `--ns` that happens to share id/target/cwd/env.
   - Code answers two open items from `02-design §7.4` & `03-plan #3`: an empty kernel keeps **nothing** inside `K/kernel/procs/` (`kernlib.py:67-68`), and `kernel rm --kill` waits for termination and runs `shutil.rmtree` before returning 0 (`kerncalls.py:232-235`).

7. **`timers` validation and mutability** (`02-design §2`, [timer/main-detail.md:17-29](proto9/spec/agent/timer/main-detail.md#L17-L29), [aos_blueprint_src.py:49-73](proto9/tool/blueprint/aos_blueprint_src.py#L49-L73)):
   - Missing call-time checks: non-empty `run` (str or non-empty list of non-empty strs); forbid `every`+`after` and `after`+`at`; `missed` in `('once', 'skip')`; `timeout` positive int/float (excluding `bool`); `stdin` str; `every`/`after`/`at` non-empty str.
   - `bsrc.check()` should verify `base/agent/` exists when `s.timers is not None`. In `Src`, deep-copy `timers` so post-call mutations don't break `check_srcs` equality, and check `s.timers is not None` (not `if s.timers:`) so `timers={}` can explicitly clear base timers.

8. **CLI / `load()` state & S5 verification path** ([aos-blueprint:45-55](proto9/tool/blueprint/aos-blueprint#L45-L55), [aos_blueprint.py:216-235](proto9/tool/blueprint/aos_blueprint.py#L216-L235), [proto9/test/run:5,80](proto9/test/run#L5)):
   - Left-to-right CLI parsing in S1 must reject duplicate `--src` (current `rest.index('--src')` doesn't) and unknown `-` flags cleanly.
   - `load(path, vars)` must reset module-level `_vars`/`_used` in a `finally:` block, allow calling `var('x')` multiple times in the blueprint (`_used` as a set), and raise a clear `BlueprintError` if `var()` is called outside `load()`.
   - In S5, running `proto9/test/run <env>/home` from `~/repo/aos` tests the working tree, not `--overlay-changed`; run `<env>/repo/proto9/test/run <env>/home` to verify the overlaid copy cleanly.

(B) is in [06-argon-b](06-argon-b.md).
