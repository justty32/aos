Round-2 brief for the three designers of resource-framework-1221: the user's addendum (verbatim), the six function axes it points to, and what to write.

# Round 2: the user's addendum, then answer each other

## His words (12-21 afternoon, verbatim; his words win over any reading of them)

Read `user-1221-addendum.md` in this folder. It is short; read it in the original Chinese.

## A reading of it (by alt, the coordinator; check it against the original)

1. **Self-declared by the exec-able object**: prerequisites (what it needs before exec); resource use split by when it happens: per unit of time, per whole run, at startup, after some event during the run, and an overall rough self-estimate covering all of these.
2. **Declared traits**: what the exec may affect, whether it is one-shot, and so on, with the function axes (below) as reference.
3. **Assessed by others**, beside the self-declared values: by reading the source, or by actually running it and measuring per unit of time, plus its effects. So one object can carry several sources (self-declared, source-read, measured, human-scored), each stating its source. All three round-1 drafts have one cost per object.
4. **Measuring is itself a function, and an agent is a function too**, so a human can be a measurer: e.g. human understandability, scored by a human.
5. **How this fits proc and kernel: interfaces, not inheritance.** An object says "I have this"; a kernel says "I can manage procs through this"; when both sides say it, they match. ("得想想這些東西如何被納入proc/kernel的範疇" — he asks us to think about how these enter the proc/kernel picture.)
6. **A resource can be JSON or an aos object**, with its own `.add`, `.sub` and so on defined under it. This leans toward argon's fork 2B (program ops), at least as an option.

## The function axes he refers to (「函數六軸」)

His own list from 10-11 (proto8 era, "for example", not closed): 1. has side effects or not; 2. idempotent or not; 3. touches outside files or not; 4. continuous (long-running) or not; 5. has an entry or not; 6. deterministic or not (running an LLM is not). A later nine-name list existed only as names (I/O type, lifetime, cross-call state, resource traits, interruptibility, execution guarantee, composition, environment, determinism). Use them as reference, not as a fixed schema.

## What hasn't changed

The brief (`brief.md`) still holds, especially the lesson: formats and a small lib, no policy, no discovery, no enforcement, no registry; everything optional. The addendum widens *what can be declared and by whom*; it does not ask for a big machine. Keep the "both sides declare, they match" idea as plain as he said it.

## What to write: `drafts/<you>-r2.md`, English, at most 10 KB

1. **Against the addendum**: what in your round-1 draft changes, what stays, what conflicts with his words. Point by point, his 6 points.
2. **Revised design**, complete enough to stand alone (you may say "same as r1 §X" for unchanged parts). Must cover: the declaration shape with several sources and the timing split; traits; how a measurer (program, agent, human) produces an assessment; resource as JSON or as an aos object with its own add/sub; the object–kernel match.
3. **On the other two round-1 drafts** (`drafts/fable.md`, `drafts/astra.md`, `drafts/argon.md`; skip your own): for each, the points you adopt, the points you reject and why, in short bullets.
4. **Forks still open for the user**, at most 4, options with consequences, your recommendation first.
