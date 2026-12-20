This file continues 01-eca-kernel.md: alt-audit-1220 item 1 part B (eca kernel and eca-a2a), findings 6 to 9 and unverified leads.

# 01 eca kernel + eca-a2a: code vs spec (continued)

## 6. LOW — `<cli>` with a trailing newline is accepted

- Spec: `proto9/spec/agent/eca/kernel/main-detail.md:27` "`<cli>`: 1 to 64 characters, lowercase letters, digits, and `-` …". The call is wrong (2) for "a `<cli>` not of that form" (`:31`).
- Code: `proto9/lib/agent/eca/kernel/ecakbase.py:18` `CLI_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')` is used with `.match`. Python's `$` also matches before a final `\n`. Request words can carry a newline, because the first line is JSON-quoted (`lib/base/req/aoswire.py:31-37`). The same pattern is used for `"cli"` in limits.json (`ecaklimit.py:33`) and by eca-run (`eca-run:49`).
- What happens: `aos req K eca-kernel take "claude\n"` gets a slot instead of 2. Its `cli` holds a newline, so its `eca-kernel queue` row (`ecakline.py:48`) splits into two lines, which breaks the `number TAB …` format. A `"cli": "claude"` limit does not count it, because `'claude' != 'claude\n'`, so it bypasses the claude limit.
- Snippet: `CLI_RE.match('claude\n')` → True; `parse(['claude\n', …])` → `(['claude\n'], …)`.
- Confidence: verified by running a snippet. Use `\Z` or `fullmatch`.

## 7. LOW — a bad own flag in the llm line makes eca open skip the eca kernel the line names

- Spec: `proto9/spec/agent/eca/main-screen.md:41` "When X's llm line names an eca kernel, the screen's CLI holds a slot … `open` reads it from that line."
- Code: `proto9/lib/agent/eca/ecaopts.py:95-102` `a2a_of` returns None when `own_opts` raises anywhere in the prefix. `agenteca.py:56` turns None into `{}`, and `agenteca.py:119` then passes `kernel ''`, so `slot_take` returns None at once (`agentecaslot.py:82-83`). `split_llm` (`ecaopts.py:89-92`) falls back to all of `llm[2:]` as the CLI's flags.
- What happens: take the line `aos-eca-llm claude --eca-kernel /…/eca-kernel --a2a-wait soon`. eca-llm refuses every call with 2. `eca open` asks K nothing, writes no slot, and starts the pane as `claude --eca-kernel /… --a2a-wait soon …` (the stray flags go to Claude Code), uncounted. The same happens with `--eca-kernel relative/path`: the line names a kernel, eca-llm exits 2 (the test checks this), but open still starts uncounted. It should refuse as the llm path does.
- Confidence: verified by reading.

## 8. LOW — a timed-out round's reminder hides a leading slash from the slash rule

- Spec: `proto9/spec/agent/eca/eca-a2a/main.md:85` "If any message in this round starts with a slash (for example `/compact`), do not put the messages in." `:56` says the reminder is prepended to the messages put in.
- Code: `proto9/lib/agent/agenttimeout.py:60-78` `cut_note` writes the reminder into `round[first].text` (`note + '\n' + text`) before the llm call. `eca-a2a/ecaa2awire.py:64-66` `slashed` then tests `text.lstrip().startswith('/')` on that changed text.
- What happens: a round `/compact` runs off screen and hits the time limit. A person opens the screen, and the round goes again with the reminder. Its text is now `(the last try … )\n/compact`, so it is not caught and goes into the inbox. The spec wants it blocked, with the request to type it on the screen.
- Confidence: verified by reading both sides (the combination is not run).

## 9. LOW — stale old-design leftovers (spec example, comments, lib docs)

- `proto9/spec/agent/eca/kernel/impl/run.md:83-84` (and `spec-zh/…/run.md:83`) gives as "a turn and a screen's CLI" `aos-eca-run claude -- claude -p …` and `aos-eca-run --adopt 12 … --how screen claude -- claude …`, neither with `--eca-kernel`. Under the new rule (`run.md:17`) and the code (`eca-run:90-91` → `plain()`), the first runs uncounted. The second execs the CLI and silently ignores `--adopt`, so the agent's handover would time out after 10 s and close the screen (`agentecaslot.py:115-126`). The code itself always passes `--eca-kernel` (`ecallmslot.py:19`, `agentecaslot.py:105`), so only the example is wrong.
- `proto9/lib/agent/eca/ecallmslot.py:3` says the CLI "starts as `aos-eca-run <cli> -- <argv>`". `proto9/lib/agent/eca/docs/02-choices.md:20` says "`aos-eca-run <cli> --`". Both lack `--eca-kernel`.
- Related, not a code bug: eca-run silently accepts `--adopt` or `--nowait` without `--eca-kernel` (`eca-run:90`). A wrong call there could be 125 instead.
- Confidence: verified by reading.

## Unverified leads

- **A turn that ends with StopFailure hangs the a2a round.** `eca-a2a-hook:115-117` writes no `stop` line for StopFailure, and `ecaa2arun.py:127` applies T only before every message is acked. A round whose turn fails on an API error therefore waits for the llm time limit, then goes again with the reminder. The spec says nothing explicit about a failed turn ("Getting the answer" assumes a completed one). Worth a decision.
- **agy from WSL may be measured.** `ecakspawn.py:29-34` skips the scope only when the program file starts with `MZ`. If `agy` on PATH is a shell wrapper around a `.exe`, it gets a scope and the Linux-side wrapper is measured, while `kernel/main.md` "A CLI on Windows" says its cpu and memory are not measured. Not checked, because the real agy install is not in the repo.
- **Own flags are read only before the CLI's flags** (`ecaopts.py:41-71` stops at the first unknown flag). `aos-eca-llm claude --model sonnet --eca-kernel K` therefore hands `--eca-kernel K` to Claude Code, and nothing is counted. This matches the a2a impl's "own flags before the CLI's flags", but `kernel/main.md` "Which eca kernel is asked" does not say where in the line K must stand.
- **Spec pages disagree on an unreachable K.** `kernel/main.md:113` says the starter "tries again for a while"; `main-screen.md:45` and `impl/main.md:30` say open refuses at once. The code follows main-screen.md. This is a spec-only inconsistency.
