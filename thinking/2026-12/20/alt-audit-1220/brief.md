Common rules every auditor of line alt-audit-1220 follows; the per-item task is in the prompt that sent you here.

# alt-audit-1220 — auditor rules

Repo: `/home/lorkhan/repo/aos`. Current code is `proto9/` (spec in `proto9/spec`, English is the master; code in `proto9/lib`, `proto9/tool`, `proto9/src`; installer `proto9/install`; tests `proto9/test`).

## Hard rules

- You are READ-ONLY on the whole repo except your own output file(s) under `thinking/2026-12/20/alt-audit-1220/`. Other lines are editing `proto9/`, `wf/`, `AGENTS.md` right now. No `git add`, commit, stash, reset, checkout.
- Do not write, send requests or mail into `~/aos/run` (the live tree) or `~/aos/home` (the install). Do not run `aos`, do not boot anything, do not call a real model. Reading files there is not needed either: audit the repo.
- No `pkill`/`killall`. Never dump environment variables into a file or your report. litellm (localhost:4000) is not ours: do not touch it.
- You may run read-only commands (grep, wc, find, python one-liners that only read). Throwaway scripts go in a fresh `mktemp -d` under `/tmp`.
- Ignore `__pycache__`. Find files via `wf/ws/impl/map.md` and `wf/ws/keep/map.md` (file, size, one line, main functions with line numbers); `grep -n` big files, read only the parts you need.

## Output

- English. First line of each file: one sentence saying what the file is. Then `# <title>`.
- Each file at most 12 KB; when longer, continue in `<name>-2.md`, `<name>-3.md`.
- One finding = severity (HIGH / MED / LOW), a one-line claim, the spec rule as `proto9/spec/...:line` with a short quote, the code as `path:line`, what actually happens (a concrete input → wrong result when you can), and confidence (verified by reading / verified by running a snippet / suspected).
- Verify each finding by reading the code path end to end before writing it. Drop what you could not verify, or put it in a short final section "Unverified leads". No padding, no restating the spec, no praise, no generic advice. Rank by severity. Ten real findings beat fifty weak ones.
- Spec words: "must", "must not", "never", "always", "only", plain present-tense rules. `impl.md` pages are our own choices, lower weight than the rule pages.
- End your reply to me with: files written, count by severity, and the top five findings in one line each.
