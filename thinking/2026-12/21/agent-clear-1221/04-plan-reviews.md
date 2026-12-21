The plan's changes after fable's two reviews (v2, v3), continuing 04-plan.md; they override it where they differ.

# Plan: changes after review

## v2: changes after fable's review (round 1)

1. `ctl pause` holds take-in (`loop()` takes no inbox item while paused), so under pause a `say` stays in the inbox and does not block clear. Spec and handbook carry no "clear under pause" claim; the recipe for a busy agent is `ctl cancel`, then `clear` (if a new round started in between, clear refuses again: repeat). Test set-up for "unfinished": llm set to a failing program → the round stalls → `clear` → 1 naming its id; `ctl cancel` → `clear` → 0. A running round: llm set to a script that sleeps a few seconds → `say` → `clear` → 1.
2. On an eca, under the one lock and after all refusal checks: forget the CLI session first (session.json, claude recap.json), then empty the record. Missing files are not an error (clear on a never-run eca → 0; tested).
3. The eca test runs one round on the stub CLI after `clear` and checks a new session id and no recap text in what the CLI received.
4. One range rule for all four words incl. `--`: rm and set drop a leading `--` too (`rm -- -1` tested). `parse_range` is a full match: `3--`, `-3-x`, `--3` are bad ranges (tested; also in decl).
5. Check order. clear: usage (2) → stopping (1) → screen open on an eca (1) → compact running (1) → unfinished rounds (1) → do it. Ranges: syntax → empty history → each index outside 1-N → ends before it starts.

Optional ones taken: (a) `pull_range` reads the value flags from the word's parser; tests `summarize -2- --role assistant`, `ls -a -3-`. (b) summarize help: "for a model-written summary use `agent compact` (if this agent has compact)"; not in eca help. (c) handbook `## clear`: an agent cannot clear itself from inside its own round; inbox messages survive into the new conversation. (d) tokens.md: "`last` becomes unknown after compact and clear". (e) dropped: no per-word exit lines (the user narrowed the help). (f) not taken (no cheap way to hold a compact open with the fake llm; the spec states it).

## v3: fable round 2 (OK after three text fixes, done above) and stdin

- fable round 2: "## Tests" rewritten as the whole list (polling, not sleeps; cancel after the running case); `set` gets its own one-entry line; `2--2` explained. No further round.
- The user, 12-21: 「stdin給，要說當我沒給的時候，他會不會卡住」. Fact: `aos req` pumps the caller's stdin to the request and the word reads it to the end, so from a terminal append, set and summarize wait until Ctrl-D. Behaviour unchanged (KISS; the called side cannot see a terminal). Each of their one-line help sentences ends with `(reads stdin; in a terminal it waits until Ctrl-D)`; the handbook says the same once.
