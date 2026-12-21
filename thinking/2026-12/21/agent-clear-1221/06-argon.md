Argon's full answer (agy eca argon, agent ask, 12-21) to the plan review request of agent-clear-1221; the adoption table is 05-adoption.md.

### (A) Review

1. **Regex bug in `parse_range`** ([agentbasecheck.py:51](proto9/lib/agent/agentbasecheck.py#L51), Plan "Code"): `(-?\d+)(?:-(-?\d+)?)?` puts the separator `-` in a non-capturing group, so `"3"` and `"3-"` return identical groups `("3", None)`. You cannot distinguish single-index `3` from open-ended `3-` unless `-` is captured: `(-?\d+)(?:(-)(-?\d+)?)?`.

2. **`clear` vs. `eca open` race & lock-blocking** ([agenteca.py:109-127](proto9/lib/agent/eca/agenteca.py#L109-L127), [agentecacall.py:44-55](proto9/lib/agent/eca/agentecacall.py#L44-L55), [agentscreen.py:25](proto9/lib/agent/eca/agentscreen.py#L25), Plan R4 & v2 #2): `screen_up()` invokes `tmux` (up to 20 s timeout). Calling it under `self.cv` stalls the whole agent; calling it outside `self.cv` without checking `self.screen_opening` races with an in-flight `eca open` (which reads old `session.json`, opens tmux, and writes `session.json` back after `clear` deletes it).

3. **`pull_range` and `--` edge cases** (Plan "Code", v2 #4):
   - Pulling only the *first* `-\d` token breaks when two ranges are passed (e.g., `ls 1 -2-` or `ls -1 -2`): `pull_range` extracts one and `argparse` parses the other into `a.range`, silently dropping one unless you reject >1 range.
   - `ls -n -3-`: Python `argparse` only recognizes `-\d+` as a negative int; `-3-` fails as an unrecognized flag instead of `-n takes a count`.
   - `rm -- --all`: stripping a leading `--` before checking `rest == ['--all']` would treat `--all` after `--` as the flag and wipe history instead of rejecting `"--all"` as a bad range.

4. **`set` accepts multi-syntax ranges and hangs on stdin on bad args** ([agenthist.py:107-127](proto9/lib/agent/agenthist.py#L107-L127)):
   - `set` currently checks `len(i) != 1`, which falsely accepts `set 2-2`, `set 3-` (when N=3), and `set -1-`, violating design §3 ("`set` takes one index").
   - Both `set` and `summarize` call `stdin.read()` before `parse_range`, so `history summarize bad` or `history set 2-3` from a terminal hangs waiting for Ctrl-D before reporting the bad range.

5. **`spec/agent/eca/main.md` will breach the 8 KB firm cap** ([eca/main.md](proto9/spec/agent/eca/main.md) is already 7,912 B; max 8,192 B in [end_check_rules.py:11](wf/tools/end_check_rules.py#L11)): Only ~280 B remain; adding `## clear on an eca` and editing the refusal paragraph will fail `end-check`.

6. **Help detail rows must be 2-tuples** ([aoshelp.py:26,61](proto9/lib/base/aoshelp.py#L26)): `help_text` formats each entry in `row[2]` as `r[0]\tr[1]`. Writing plain strings instead of `(key, desc)` pairs will print the first two characters split by a TAB.

7. **Small spec/decl inconsistencies**:
   - Design §1 says an in-flight `compact` fails with "history changed", contradicting Plan R1 (refuse `clear` while `compacting`).
   - [tokens.md:34](proto9/spec/agent/tokens.md#L34) states `"There is no reset command."` — narrow this to `total` so it does not contradict `clear`/`compact` resetting `last`.
   - Plan v2 #4 says `3--`, `-3-x`, `--3` go in `decl`, but the `decl` section omits them. Also ensure `decl/ctl.json` checks only exit 2 + English for `history rm` (on an eca, [eca_refused](proto9/lib/agent/agenthist.py#L12-L16) fires instead of the usage line).

8. **`wca` behavior on `clear` is unaddressed** ([wca/main-session.md:36](proto9/spec/agent/wca/main-session.md#L36), [agentwca.py:35-49](proto9/lib/agent/wca/agentwca.py#L35-L49)): `clear` leaves `X/wca/session.json` intact, so `wca session` still reports the old conversation until the next round mismatches; `main-session.md:36` ("Four reasons to switch") does not mention `clear`.

9. **Test harness wiring & overlay path** ([proto9/test/run:5,80](proto9/test/run#L5)): Plan mentions both `test/base/history-clear.sh` and "eca (in `test/eca/`)" without clarifying whether `test/eca/` adds a second registered harness. Also, `proto9/test/run <env>/home` runs tests/specs from `HERE` (working tree), not `<env>/repo`; verifying `--overlay` requires `<env>/repo/proto9/test/run <env>/home`.

---

### (B) Proposals

1. **Validate range syntax before `stdin.read()`** in `set` and `summarize`, and add a `single=True` mode to `parse_range` for `set` (reject any separator `-`).
2. **Tighten `pull_range`**: stop at `--`; reject multiple range tokens (including pulled + positional); inspect `-n`'s next token before `argparse` so `-n -3` and `-n -3-` both give the friendly `-n` error.
3. **Serialize `clear` with `eca open` without holding `self.cv` across `tmux`**: on an eca, check `stopping`/`compacting`/`screen_opening`/unfinished under `self.cv`, set `self.screen_opening = True` briefly, run `screen_up()` outside `self.cv`, then re-check under `self.cv`, call `eca_forget()` + clear, and release `screen_opening` in `finally`.
4. **Put `clear on an eca` in [as-eca.md](proto9/spec/agent/eca/as-eca.md)** (5,333 B, plenty of room) and keep the `eca/main.md` refusal edit to one short phrase, staying under 8 KB.
5. **Decide `wca` explicitly**: either add `wca_forget()` (touch `X/wca/new` or drop `session.json`, mirroring `eca_forget()`) or add `clear` to `wca/main-session.md:36` and note the lazy switch.
6. **Make the eca stub return valid JSON (exit 0)** while logging argv+stdin so the post-`clear` round completes cleanly without stalling, and state explicitly whether the eca test lives in `test/base/history-clear.sh` or its own registered `test/eca/` harness.
