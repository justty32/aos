Task sheet for step 7b of line agent-ops-1222 (`aos-fork --recap` for eca agents: the child starts a fresh CLI conversation that opens with the recap): spec, code and test, one sol each.

# Step 7b: eca forks with `--recap`

Read first: `thinking/2026-12/22/agent-ops-1222/design-fork.md` (the `--recap` bullet), `plan-fork.md` step 7b, `proto9/spec/agent/fork.md` (7a, committed), `proto9/lib/agent/fork/agentfork.py` and `fork/aos-fork` (7a). eca code: `proto9/lib/agent/eca/ecallmturn.py` (`turn`, `agy`), `ecalib.py` (`read_session`, `write_session`), `ecallmscreen.py` (the screen path), `ecallmclaude.py`. Rules: `proto9/spec/impl/`. **Change no line you do not need; reword no comment.** Other lines have uncommitted files in `proto9/lib/agent/eca/kernel/`: do not touch that folder. Do not touch `~/aos/run`. You run no tests.

## What it does (all parts follow this exactly)

1. `aos-fork` on an eca parent (today refused with `eca agents need --recap; not in this version`): without `--recap` → exit 1, `eca agents need --recap FILE: a CLI conversation cannot be copied`. With `--recap FILE` → allowed. The parent check stays where 7a put it (source declares `eca`, or `meta.json` ext has `eca`).
2. The eca child's files: `agent/save.json` as for fsm (same copied/reset keys, `forked`) but `history` empty (`[]`) and no media; `eca/fork-recap.txt` = the file's text (UTF-8, as given); `eca/claude/` copied as a tree if the parent has it **except** generated settings (any `settings*.json` in it) — check `ecaclaude.py`/`ecaclaudellm.py` for what lives there and copy only the memory files; nothing else under `eca/`; **never** `eca/session.json`.
3. eca-llm, every provider (claude, codex, pi in `turn`; agy in `agy`; and the screen turn if it builds the prompt elsewhere): when the agent has a root, **no session id** (fresh conversation: `sid` empty, including `--fresh`), it is a round (not compact), and `<root>/eca/fork-recap.txt` exists: the prompt text becomes `<recap text>\n\n<the round's text>`. After that turn returns success (rc 0), unlink the file. A failed turn leaves it for the next try. One small helper in `ecalib.py` (`fork_recap(root)` → text or '', `fork_recap_done(root)`), used at each place.
4. The preview for an eca parent says `history: replaced by the recap for a fresh CLI conversation` and `eca: claude memory copied, session not copied`.

## sol A: spec

`proto9/spec/agent/fork.md`: replace "eca parents are refused" with the rules 1, 2, 4; `proto9/spec/agent/eca/` the page on the conversation / session (find the one describing `session.json` and fresh conversations): add rule 3 as a short section "A fork's recap". Answer: files and sections.

## sol B: code

`fork/agentfork.py`, `fork/aos-fork` (rules 1, 2, 4); `eca/ecalib.py` helper; `eca/ecallmturn.py` (and `ecallmscreen.py` only if the screen path builds its own prompt) for rule 3. Every file under the limits. Answer: files, sizes, what you could not do.

## sol C: test — append to `proto9/test/misc/p-fork.sh` before its summary

Use a scripted CLI stub as `proto9/test/misc/p-eca.sh` does (no paid model): find how it makes an eca agent whose CLI is a stub script that records its argv/stdin.
1. eca parent without `--recap` → exit 1, message names `--recap`, nothing created.
2. With `--recap R` (R has a unique word): child exists; `eca/fork-recap.txt` = R's text; no `eca/session.json` in the child even though the parent has one; child `history` empty.
3. Start the child and ask it once: the stub's recorded prompt starts with R's text then the question; afterwards `eca/fork-recap.txt` is gone and a session id is saved. Ask again: the second prompt does not carry R's text.
Answer: file, size, what you could not make work from the sheet.
