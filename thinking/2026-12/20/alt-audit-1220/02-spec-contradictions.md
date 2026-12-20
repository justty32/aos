This file holds the reading results of item 2 of alt-audit-1220: contradictions between pages of the English spec `proto9/spec`, ranked by severity, part 1 of 3 (HIGH and the first MED findings).

# 02 — spec contradictions (1/3)

All paths are under `proto9/spec/` and lines are from HEAD `d2f4fbc15`. Every finding was checked by reading both sides. Six parallel read passes covered the 205 pages, and I re-read the quoted lines of each finding kept here. Findings I could not settle are in the "Unverified leads" section of part 3. The mechanical results are in `02-spec-consistency.md`.

Tally across parts 1–3: HIGH 4, MED 20, LOW 20.

## HIGH

### H1 — Whether a tool reads argv (`tooldef`): base and llm disagree

- A: `base/call-help.md:41` "A tool is the exception. It ignores argv, so do not ask it this way"
- A2: `base/call.md:92` "A file used as a tool also takes the single word `tooldef` after those arguments and prints its description"
- B: `llm/tooldef.md:11` "Run `X tooldef`; its stdout is the description … This comes first, whether X is a file or a folder."

Three pages give three readings:
- base/call-help: a tool ignores argv.
- base/call: only a *file* tool takes `tooldef`.
- llm: every tool, folders included, is asked `X tooldef` first.

A folder tool written to base's text never answers `tooldef`, so an llm following llm/tooldef gets nothing from it. It then falls back to `tooldef.json`, or has no description.

Confidence: verified by reading.

### H2 — `aos help` decides what a tool is by `tooldef.json`; llm makes that file an optional fallback

- A: `base/cmd/help.md:43` "Folder with an exec metatable, without `tooldef.json` | Run with argv `help [words…]`"
- A2: `base/cmd/help.md:44` "… and `tooldef.json`: a tool | Run nothing; read `tooldef.json`"
- B: `llm/tooldef.md:13` "Read it only when `X tooldef` exits non-zero or prints nothing. … An implementation that reads `tooldef.json` without running `X tooldef` first does so at its own risk."

Take a folder tool that follows llm and has no `tooldef.json`. `aos help` runs it with `help …` as argv, which call-help.md:41 forbids for tools. The tool takes no argv and reads stdin, so it may hang or act.

For a folder that does have the file, `aos help` reads it directly. That is the order llm calls "at its own risk".

Confidence: verified by reading.

### H3 — webchat gives exit code 3 a meaning base forbids

- A: `base/call.md:79` "| 3 | Accepted, not finished yet. Do not send again |"
- A2: `base/call.md:83` "It cannot redefine 0, 2, or 3."
- B: `webchat/main-send.md:97` "| 3 | Sent, but no complete answer received. … do not resend it unchanged |"
- B2: `webchat/main-detail.md:43-47` lists the reasons for 3: "`-t` expired, and W pressed stop on the page.", "The page returned an error, including exhausted quota.", "The answer was stopped midway.", "The page disappeared midway."
- B3: `webchat/main-send.md:116` "webchat's 3 differs from "Exit code" 3 in aos-spec/llm."

`W webchat send` is a call with words, so base's common codes apply. webchat's 3 means a failure that will never finish (quota exhausted, page gone), not "accepted, not finished yet". A generic caller following base waits or polls on a dead call.

Confidence: verified by reading.

### H4 — The kernel spec tells users to run a command `kernel`; the home spec allows only `aos`/`aos-*` in `bin/`

- A: `base/home/main.md:13` "`$AOS_HOME/bin/`: commands people type. Every name in it is `aos` or starts with `aos-`."
- A2: `base/home/main.md:21` "kernel is a command and goes in `bin/`, as `aos-kernel`."
- B: `proc/kernel/log.md:42` "… only when started with `kernel --log <name> X`"
- B2: `proc/kernel/log.md:69` "For the top-level kernel, use `kernel --log <name> X`"

The kernel spec names a command the install spec says cannot exist. The new `base/home/decl.json` `_note` admits the drift: "our bin/ has aliases such as kernel, me; reported failing".

Confidence: verified by reading.

## MED

### M1 — `py/os.md` removes the wait for `ok` that base/req bounds at 1 s

- A: `base/req/main-detail.md:72` "Pointer file, once connected: the caller waits at most 1 second for the `ok` line after it sends the token. With no `ok` by then … (exit code 125)."
- B: `impl/py/os.md:22` "After connecting, remove the timeout: the 1-second limit applies only to connecting."

impl/py is a rule page of the code spec, not an `impl.md`. A Python caller that follows it can block for ever on a peer that accepts the connection but never sends `ok`, where base requires 125 after 1 s.

Confidence: verified by reading.

### M2 — `timer/decl.json` requires `--` always; the prose never does, and base/req says it is optional

- A: `agent/timer/decl.json:2` "3: add without -- exits exactly 2 and adds nothing"
- A2: `agent/timer/decl.json:17-19` `… agent timer add --after 1h /bin/true …; [ $? -eq 2 ]`
- B: `base/req/later.md:41` "When the action has flags of its own: to pass argv, write `--` before target."
- B2: `base/req/later-detail.md:21` "The spec of that place may require `--` always, even without argv."
- B3: `agent/main/detail.md:75` (`tools add`) "without argv it may be left out"

No timer rule page requires `--` always (`agent/timer/main.md`, `main-detail.md`). Only the decl `_note` and `agent/timer/readme.md:23` say so. A timer that follows base/req and accepts `add --after 1h /bin/true` fails the decl.

Second issue in the same file: require 1 buries the exact usage line inside a `grep -qF` string. `spec/writing-decl.md:47` ("Exact text") says "It is not buried inside a `grep` string".

Confidence: verified by reading.

### M3 — The wca adapter turns webchat's "too long" into 2, so the forced compacting in long.md never fires

- A: `webchat/main-send.md:78` "If the message exceeds "limit", do not send it; return exit code 2."
- B: `agent/wca/exit.md:14` "2: the call is wrong. Includes … webchat's exit code 2"
- C: `agent/wca/long.md:14` "The adapter does not send (or W does not accept) the content: return exit code 6"

When W refuses over-limit content, it returns 2. exit.md passes that through as 2, but long.md says the adapter returns 6 (which starts compacting).

Confidence: verified by reading.

### M4 — `ns` temp folder: main says it is always given with `fs`; the detail removes it

- A: `proc/ns/main.md:66-70` "With `"fs"` present, give these without listing them: … Its own temp folder: empty at each start."
- B: `proc/ns/main-detail.md:53` "With `rest` `"open"`, give no separate temp folder; use the outside one."

The detail overturns the main rule instead of filling it in. `proc/ns/kernel.md:78` repeats the main version ("per "What fs always gives"").

Confidence: verified by reading.

### M5 — The "call is wrong" code of an llm: llm/main says only "non-zero (not 3)", but three pages rely on 2

- A: `llm/main.md:32` "the call is wrong: return a non-zero exit code (not 3)"
- A2: `llm/main.md:57-59` (Exit code) defines only 0, non-zero and 3.
- B: `llm/kernel/main.md:158` "Also pass through 2 from a called endpoint: it says the call is wrong"
- B2: `llm/impl.md:21` "returns 2 per "stdin may carry other keys" in main"
- B3: `llm/kernel/main-detail.md:88` "A called endpoint returned 2: it says the call is wrong"

An llm is not called with words (`base/call.md:88`), so base's 2 does not reach it. Take an llm that follows llm/main and returns 1 for an unknown model. L maps that 1 to "may succeed later", and a caller retries a call that can never succeed. llm/impl.md also cites main for a 2 that main never states.

Confidence: verified by reading.

### M6 — `--throwaway` after exit 3: main-send deletes the conversation; main-stage's list does not

- A: `webchat/main-send.md:33` "`--throwaway`: open a conversation for this message, then delete it after the answer (exit code 0 or 3)."
- B: `webchat/main-stage.md:24-30` "W automatically deletes only: … An answered throwaway conversation. A newly opened conversation that received no answer. The first and third apply only to named callers."

For an unnamed (`-`) throwaway send that ends in 3, main-send deletes the conversation. main-stage's "only" list keeps it: the conversation was not answered, and the no-answer case is limited to named callers. main-stage.md:32 ("unless explicitly made `--throwaway`") leans the other way, so main-stage is not clear with itself either.

Confidence: verified by reading.

### M7 — base and ext disagree on whether the top `.aosm` can point to a domain's meta

- A: `base/main.md:65` "a key that is a domain name points to that domain's meta"
- B: `base/ext/main.md:52` "The level of any subdomain: that level's own meta (default `S/<domain>/meta.json`)"
- B2: `base/ext/main.md:58` "`.aosm` covers only its own level: the `.aosm` one layer up does not point for the levels below."

Take `S/.aosm` = `{"meta":{"a":"a.json"}}`. By base, domain `a`'s meta is `S/a.json`. By ext, `.aosm` at S cannot point for level `a`, so `S/a/meta.json` is read.

Confidence: verified by reading. Which level "domain key" means is the one open reading.

(MED continues in part 2.)
