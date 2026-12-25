Workstation of keep, everything but the code: specs, wf (workflows, progress, tools) and the handbook; what it owns, which rules hold, where the tools are.

# ws/keep

← [AGENTS.md](../../../AGENTS.md)｜[now](now.md)｜[map](map.md)

## Owns

- `proto9/spec` (English, the master), `proto9/install/handbook`. Chinese spec pages are outside git, made on demand by `AGENTS/tools/spec-zh/spec-zh sync` if useful.
- `AGENTS/`: workflows, `progress/`, `inbox/`, and the toolbox `AGENTS/tools/`.
- Not here: `proto9/lib`, `proto9/tool`, `proto9/src`, `proto9/test` (ws/impl).

## Rules

- Specs: how to write them is the spec of specs, [proto9/spec/spec/](../../../proto9/spec/spec/readme.md) (`main.md`, `writing.md`). A changed spec file has its pair in the other tree.
- New or changed spec: a new spec folder writes its checks as executables in `decl/` (Python for logic, bash for one-liners); a changed page has its json requires rewritten that way, page by page as pages change; see "Where" in [writing-decl](../../../proto9/spec/spec/writing-decl.md) and progress `decl-exec-python` (the user 12-21: 「我希望以後要改spec的時候，AI們能注意到這事」「改spec或新增spec都是」).
- Spec checker: `python3 proto9/spec/spec/.exec proto9/spec` (`end-check` runs it for you).
- `AGENTS/` docs: Traditional Chinese for the user, English for agents; docs people read (Chinese, specs, `thinking/`) keep `README.md` ≤4 KB (8 KB under `thinking/`) and others ≤8 KB with no exceptions, English docs for agents may be three times that ([structure](../../structure.md)); split by `##`. Each layer points only to the next one down.
- Progress entries change only via `commit-request --op progress_set|progress_append|progress_delete` (optional `field`); read them with `AGENTS/tools/progress-view`.

## Toolbox

- `AGENTS/tools/`: `scratch`, `codemap`, `end-check`, `commit-request`, `scratch-sweep`, `repo-check`.
- A new tool gets one line in [user.md](../../user.md) 「被派出去的 agent」 ("to do X use Y"); a tool no one used for a month goes.
- Three agents redoing the same thing within a week: decide whether it becomes a tool.

## How to work

1. Find: [map.md](map.md); one folder in full: `AGENTS/tools/codemap/codemap <folder>`; then `grep -n` and read only that range.
2. Before hand-in: `AGENTS/tools/end-check` prints ok. Overwrite [now.md](now.md) in the same hand-in.

## Files

| File | What |
|---|---|
| `README.md` | this |
| `now.md` | the task in hand; overwrite, never append (≤12 KB) |
| `map.md` | `AGENTS/tools/codemap/codemap --ws keep` writes it; not edited by hand (≤24 KB) |
