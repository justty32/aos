Implementation plan (opus, from fable's design 03-design.md): spec, decl, code, help, handbook, tests for clear, rm --all, ranges and summarize help; listen waits for the user.

# Plan (v1)

Scope: items 1–3 of the design plus the summarize help (the user, 12-21: 「summarize這塊地操作方式，他的說明麻煩寫清楚一點」: he ran `history summarize 1` expecting a model summary; it waited on stdin). Item 4 (`listen` with no id) is NEEDS-USER and not built. All paths under `proto9/`.

## Refinements to the design (opus, from the second collection)

- R1. clear also refuses while a compact is running (`self.compacting`): `cannot clear: a compact is running; call it again when it is done`, exit 1; and while stopping (`agent is stopping`, exit 1, as say). Reason: an eca compact runs the CLI on the old session; clearing under it races the session file.
- R2. "Unfinished" = `self.round` or any `stopped_groups()` (stalled, parked, retry-queued). Inbox messages not yet taken in do not block; they go into the new conversation. Ids in the refusal: running round ids, then stopped groups' ids, in order.
- R3. eca forget = delete `X/eca/session.json` and, for claude, `X/eca/claude/recap.json` (else the next round gets a "last 0 entries" recap). `said.json`/lost marks are keyed by session id: left alone. No process to stop: every CLI is a subprocess per round (ACP too). Done in an `EcaMixin` method (`eca_forget()`), called by clear only when `ext_here('eca')`; agenthist does not know eca file names.
- R4. Screen check: `self.proc and self.screen_up()` on an eca, as compact does.
- R5. `ls` keeps today's precedence (a range wins over `-a`/`-n`), unchanged.
- R6. `append` and `set` help also say "text on stdin" (same trap as summarize).

## Spec (English only; Chinese pages are not produced by lines, AGENTS.md 12-20)

- `spec/agent/main/ctl.md` "### history": `rm <range> | --all`; summarize says: no model is called, text comes from stdin (waits for it), the range becomes one entry with that text and `--role` (default user); for a model-written summary use `agent compact`. New `### clear` after "### When history is changed": the semantics in 03-design §1 with R1, R2; one sentence on rm --all vs clear. "When history is changed" names `rm --all`.
- `spec/agent/main/detail.md` "## history": a `### Ranges` paragraph (grammar, table, strict, the `-digit` rule, `--`, `-n` count) referred to by ls, rm, set, summarize.
- `spec/agent/eca/main.md`: refusal names `agent clear`; new `## clear on an eca` (new CLI conversation, no recap, screen open → exit 1, CLI transcript not deleted); "Three things left alone" unchanged.
- `spec/agent/tokens.md`: `last` reset by compact and clear. `spec/agent/image/main.md:79` list adds clear. `spec/agent/index.md` and `readme.md`: add clear where history is listed. Spec checker must pass.

## decl (read-only, existing files)

- `spec/agent/decl/ctl.json`: one require: `clear zz` exits 2 with English text, history unchanged; `history rm --all 1` and bare `history rm` exit 2, unchanged.
- `spec/agent/decl/detail.json`: bad ranges `0`, `-0`, `3-2`, `x`, `ls -n -3` exit non-zero with English, unchanged.
- `spec/agent/eca/decl/main.json`: add `rm --all` to the refused loop.

## Code

- `lib/agent/agentbasecheck.py`: `parse_range` new grammar (regex `(-?\d+)(?:-(-?\d+)?)?` read left to right with the first-`-`-after-number rule), strict, new error texts; `pull_range(rest, value_flags)` takes out the first argument matching `-\d` that is not the value of a flag in `value_flags` (`-n`, `--role`), honours `--`.
- `lib/agent/agenthist.py`: rm `--all` (exact) or one range; ls and summarize via `pull_range`; `-n` < 0 → usage error text from 03-design; `h_clear`. If over 900 lines/24 KB, clear goes to a new `agentclear.py` mixin (unlikely; file is 128 lines).
- `lib/agent/eca/agenteca.py` (or a small eca module): `eca_forget()`.
- `lib/agent/agentcalls.py`: dispatch `clear` (not ext-gated); bare-usage string lists clear.
- Help: `agenthelpagent.py` rows (`clear`, history rows, range legend, summarize/set/append stdin wording, `HISTORY_ECA` names clear); `agenthelp.py` only if eca filtering needs it. eca refusal text (`agenthist.py` `eca_refused`) names `agent clear`.
- Maintainer docs: `lib/agent/README.md`, `lib/agent/docs/modules.md` rows if they list history files.

## Help: range format only (the user narrowed it, 12-21: 「不用這麼詳細。把range的格式講清楚就好」)

Wherever `<range>` appears (ls, rm, summarize), `help history <word>` adds short detail lines (third element of the row, as `mail send` does) with the range forms and a short example: `N, A-B, A-; a negative number counts from the end: -1 the last, -3- the last three, 2--2 from 2 to the one before the last`. `set`'s line instead: `n: an entry number; a negative number counts from the end (-1 is the last)`. Summarize's row only: "the text on stdin; no model is called (for a model-written summary: agent compact, if it has compact)". The rows' wrong "JSON on stdin" for append and set becomes "text on stdin". Each history row's sentence becomes one plain sentence of what it does (the user, 12-21: 「然後他的一些基礎作用簡單一句話講好」), e.g. `ls`: print entries with their numbers; `append`: add one entry at the end, the text on stdin; `rm`: take out a range of entries, or all with --all; `set`: replace entry n with the text on stdin; `summarize`: replace a range with the text you give on stdin (no model is called). Nothing more per word. Handbook mirrors this briefly.

## Handbook

`install/handbook/agent.md`: `## history` (the range forms with `rm -1`, `rm -3-`, `rm --all`; one line: summarize reads the text from stdin and calls no model, see `agent compact`) and new `## clear` (short). `install/handbook/eca.md` `## history`: clear on an eca.

## Tests (the whole list; v2 folded in)

New harness `test/base/history-clear.sh` (registered in `test/run` and `test/README.md` like its neighbours), fake llm, own root:
- Ranges: `ls -1`, `ls -3-`, `ls 2--2`, `ls -3--2`, `ls -a -3-`, `ls -- -1`; bad: `0`, `-0`, `3-2` (ends before it starts), `5-3` with N=2 (outside), `x`, `3--`, `-3-x`, `--3`, empty history (its own text), `ls -n -3` → all exit 2, English, history unchanged.
- `rm -1`, `rm -3-`, `rm -- -1`, `rm --all` (also on empty → 0), `rm --all 1` → 2, bare `rm` → 2; `set -1` (stdin), `set 2-3` → 2; `summarize -2-` and `summarize -2- --role assistant` (stdin).
- clear: removes all; keeps goal, tools, `known` (`listen m1` still answers); `tokens` last unknown; empty → 0; `clear x` → 2.
- Unfinished: llm set to a failing program, `say`, poll `agent status` until the round is stalled (no fixed sleep), `clear` → 1 naming its id; `ctl cancel`, `clear` → 0. Running: llm set to a script that sleeps ~5 s, `say`, poll until the agent shows the round running (the id taken in, not in the inbox), `clear` → 1; then `ctl cancel` so teardown does not wait.
- eca (in `test/eca/`, stub CLI as peek-llm.sh, the stub records its argv/stdin): never-run eca `clear` → 0; with a fake `X/eca/session.json` and `X/eca/claude/recap.json`: `clear` → 0, both gone, then one round on the stub: a new session id and no recap text in what the stub received; `history rm --all` → 2.

## Build, verify, hand in

Two sonnets in order: (1) spec + decl; (2) code + help + handbook + tests. Then `scratch up --line agent-clear-1221 --overlay <my files>`, `proto9/test/run <env>/home` all green, end-check, one hand-in with progress `agent-clear` (doing-code, open: listen waits for the user).

The changes after fable's two reviews (v2, v3) are in [04-plan-reviews.md](04-plan-reviews.md); they override this page where they differ.
