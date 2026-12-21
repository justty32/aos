This file is part 2 of w3-fable.md: sections 8–9 of fable's wave 3 design (open requests, questions only he can answer).

← [w3-fable.md](w3-fable.md)

## 8. Open requests

- needs: does the checker hand the caller's environment to requires (shell way and inst way)? The gate depends on it.
- needs: what ruling 2 and writing-decl "Tests in test" say a test may do to X.
- needs: from wave-2 notes: rows on core objects, rules left, shell.md and webchat limits built or not.
- needs: what the stub `claude` can answer today; each of the 21 real rules it can answer moves to slow, free.
- needs: wall time of `test/run` and fit-test after wave 2; USD of about 30 short haiku turns from an existing `usage.jsonl`.
- needs: what object the peer spec's `test/` runs on (confirms the harness choice).
- needs: can a fixture set `butler_wait` per object? If not, butler stays prose.

## 9. Questions only he can answer

1. **Build wave 3, and how much?** (new work)
   - a. All of §2 (w3-fable.md), line 7 last (recommended): about 110 more rules checked; default test time +2 min.
   - b. Lines 0–6 now, real CLI later: no account question now; eca rounds stay unchecked.
   - c. Lines 0–4 only: peer `sync` stays untested anywhere.
2. **The gate of §1 (w3-fable.md)** (a name, and what `--test` may do to an object)
   - a. `AOS_DECL_ALLOW` with `stop`, `slow`, `cost` (recommended): `--test` never stops X or spends tokens unless asked; one new name; a plain pass says nothing about restart.
   - b. No gate, the harness picks rows: no name; `--test` on a running agent restarts it and calls its own model.
   - c. Keep these rules out of `test/`, as scripts in proto9/test: no name; the spec side stays prose for about 110 rules.
3. **How long may the default run get?**
   - a. Default almost as now, `--slow` at the moments of §4 (w3-fable.md) (recommended): fast; slow cells rot if those moments are skipped.
   - b. Everything by default: one command, about +8 min for every line; timing cells may fail when two lines test at once.
   - c. As a, and waits over 10 s stay prose: about 6 rules unchecked, `--slow` about 1.5 min shorter.
4. **Claude account for real runs on the company machine** (home uses `~/.claude-alt`)
   - a. A throwaway config dir he logs in to once (recommended): his settings, hooks and transcripts stay out of the tests; one manual step and a folder name.
   - b. His own `~/.claude`: no setup; his hooks and settings shape the results, and the session test deletes a transcript there.
   - c. Real cells only at home: nothing to do at work; they never run there.
5. **Images out** (about 5 rules)
   - a. Prose until `openai-image-gen` exists (recommended): no work; unchecked.
   - b. Build `openai-image-gen` now as its own line, tested on a local HTTP stub: new work.
   - c. A `draw` word in fake-llm: touches installed code, a new name; checks only the agent side.
