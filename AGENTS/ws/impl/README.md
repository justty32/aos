Workstation of impl, the program side of proto9: what it owns, which rules hold, where the tools are; read by agents dispatched to change code there.

# ws/impl

← [AGENTS.md](../../../AGENTS.md)｜[now](now.md)｜[map](map.md)

## Owns

- `proto9/lib` (code per spec: the code of `spec/<path>` is in `lib/<path>`), `proto9/tool`, `proto9/src` (shipped source folders), `proto9/test`.
- Not here: `proto9/spec`, `AGENTS/` (ws/keep); the install `~/aos/home` and the live tree `~/aos/run` (the window only).

## Rules

- [proto9/spec/impl/main.md](../../../proto9/spec/impl/main.md) and `impl/py/`: a code file ≤900 lines and ≤24 KB, lines ≤200 chars, first line one sentence; split an oversized file you touch. Docs people read (Chinese, specs, `thinking/`): `README.md` ≤4 KB (8 KB under `thinking/`), others ≤8 KB, firm; English docs for agents three times that.
- The spec wins: read `proto9/spec/<same path>` before changing `proto9/lib/<path>`.
- [user.md](../../user.md) 「被派出去的 agent」「交件」: live tree untouched, aos runs only in scratch, hand in via commit-request.
- Program output (messages, logs) in English; new interfaces designed for AI callers.

## How to work

1. Find: [map.md](map.md) lists folders, files, first sentences, functions with line numbers. One folder in full: `AGENTS/tools/codemap/codemap proto9/lib/<folder>`. Then `grep -n` and read only that range.
2. Run aos: `AGENTS/tools/scratch up --line <line> --overlay-changed`, then `scratch run <env> -- <cmd>`, then `scratch down <env> --rm`.
3. Test: `proto9/test/run <env>/home`; old against new: `scratch up … --base <commit>` and add `--base <env>/base-home`.
4. Before hand-in: `AGENTS/tools/end-check` prints ok.
5. Hand in: `AGENTS/tools/commit-request submit --line <line> --files … --msg-file …`; overwrite [now.md](now.md) in the same hand-in.

## Files

| File | What |
|---|---|
| `README.md` | this |
| `now.md` | the task in hand; overwrite, never append (≤12 KB) |
| `map.md` | `AGENTS/tools/codemap/codemap --ws impl` writes it; not edited by hand (≤24 KB) |
