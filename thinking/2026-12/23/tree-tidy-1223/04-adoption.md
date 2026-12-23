This file is the adoption table for Argon's review of the plan: what was taken, what was changed, what was not, checked against the code by the leading opus.

# Adoption table

Review: [05-argon](05-argon.md). Verdict: "build after the corrections". The corrections are already in [03-plan](03-plan.md).

| # | Point | Decision | Why, and where |
|---|---|---|---|
| A1 | `exec --stopped` leaves `b` startable; use `--staging` and a temporary name, publish with `rename` | **taken** | `kerncalls.py:191,200` refuse start and wake of a staging entry; `kernrename.py:60` clears it. The entry `b.mv` also marks an unfinished move. Step 2, 5-9; runbook 5. Not run yet |
| A1 | Someone starts `a` between kill and rename | **taken** | look for live processes again after the rename and go back. A few ms stay open: the kernels share no lock |
| A1 | `rm --kill a` could delete something recreated at OLD | **taken in part** | the entry keeps the name taken, so only a hand-made folder could be there; the inode of the moved folder is checked too |
| A2 | Runbook: `kill` errors on a stopped proc; `mv` may copy; the recovery line can delete the moved instance | **taken** | the last one was a real way to lose everything. Now `os.rename`, an inode check, and "look where the content is" before any clean-up |
| A3 | Reading `registry.json` raw: `$AOS_HOME` is folded; the registry may be off | **taken** | `kernreg.read` unfolds, `registry_on` tells |
| A3 | Children of a moved sub-kernel may name OLD | **taken** | listed and refused |
| A4 | Read the llm line from the running agent, not `save.json` | **not taken** | the running agent prints one text line; `save.json` keeps the words, which is what must be sent back. Instead: reread just before, read back after |
| A4 | Check that NEW answers the right domain | **taken** as "answers `state`" | checking the domain would need a list of domains in the tool |
| A4 | `eca/slot`: show all, not only live ones | **taken** | the plan contradicted itself |
| A5 | A running sandboxed caller holds the old socket after a link moves; a dangling link stops its start | **taken** | `kernns.py:105-131`; class `restart` reads `ns/list.json`; said in step 3 |
| A6, B5 | Do not promise the move in the spec yet | **taken** | step 5 is split: two notes now, the promise after a real move |
| B1-B3 | the same as A1, A3, A5 | taken | |
| B4 | `aos-top -q` must not fail without the link | already so | one stderr line, same exit code |
