This file gives the Lua steps L0-L4 with files, sizes, tests and ways back, and the shortest honest order if he wants Lua now.

# Steps: a Lua world beside today's

Read [interface.md](interface.md) section 4 first. Who, times, folder and way back: as in [steps.md](steps.md). **[C]** = corrected or added after the probe or the code check.

## If he wants Lua now: L0, L1, L2

**[C] Neither T2 nor T3 is needed before L1.** L0 is a step the design did not have.

| Trunk step | Does L1 need it? |
|---|---|
| T1 | Only its check. L1 carries the check itself, for its own counter against a script folder. The Python counter is not needed |
| T2 | No. In W only W writes its values. Until T2 exists, a hand edit of W's files is overwritten without a word; he must know that |
| T3 | No. T3 is a Python host. W is its own host |

So the order is **L0 (a script) -> L1 (a world that stays) -> L2 (many waits at once)**. This is his 12-12 wish (496): 「這東西未必要走aos，直接把llm/agent()在lua裏面搞好，然後直接用lua實現也挺好」. L0 alone may be all he wants for a while: an ordered program over today's agents needs no server.

About 90 min agent time for all three (inferred). He can stop after each.

What this order leaves unproven: that one interface can hide three backings (T1), and what a person's edit does (T2). Neither is lost, both can come later.

## L0. `llm()` and `agent()` in a plain Lua script

- **Files, new:** `client.lua` (request client, JSON, `llm`, `agent`, `open`; name open, `aos.lua` is taken by `tool/lualib`), `examples/ask.lua`, `test.lua`, `README.md`.
- **Size:** about 200 lines; a 40-line client and the JSON part exist in [try/](try/tinyjit.lua).
- **What:** `llm(text)` is the request `L llm call --model M` with JSON on stdin. `agent(path):ask(text)` is `X agent ask -t S`. Exit 3 means "taken, not answered yet": then it listens by the id, it does not ask again. Any other failure is a Lua error with the text. `aos.open(path)` sends any word to any object.
- **Tests:** against a fake llm and an fsm agent in a scratch aos: an answer, a refusal, exit 3, a reply cut short (125), a text with quotes, newlines and an emoji (the JSON at hand cannot do emoji yet), a socket path over 107 bytes. One test replaces `llm` by a plain function (his 495).
- **Risks:** LuaJIT may be missing on the company machine (not checked). Money: a loop over `llm()` spends for real, so the library has a cap on calls per run, on by default.
- **He sees and tries:** ten lines of Lua that ask an agent, branch on the answer, ask an llm; `luajit ask.lua`.
- **Stop here:** ordered programs over agents work. Nothing stays running.
- **Wrong if:** the ten lines need more care for the wire than for the thought; or a shell script does the same as well.
- **Time:** about 30 min.

## L1. The world

- **Files, new:** `world.lua` (serve, proc words, tree walk), `w/.exec`, `w/tree.lua` (his tree), `check`.
- **Size:** about 250 lines more; 190 of the live counter exist and are reused. Library and world together stay under 600.
- **What:** W is one proc under the kernel. Its tree is Lua tables. `aos req W counter inc` walks the tree. Values that must survive are files in W's folder, written by rename before the answer. Only W has a `.sock`; its objects are levels of W.
- **Tests:** the T1 check for `W counter` against the script folder; the `aos-spec/proc` fit check (the prototype failed 2 of 22, both small texts); `kill -9` and `kernel start` lose nothing answered; an error in one word fails only that call.
- **Risks:** hand-written socket and JSON code, where bugs hide. A crash takes the whole world. LuaJIT is Lua 5.1: 5.4 habits fail.
- **He sees and tries:** `kernel exec`, `aos req W help`, `aos req W counter inc`, `cat` of the file; from inside W he lists the kernel's procs with `aos.open`.
- **Stop here:** a running place in Lua that today's tools see as one more proc.
- **Wrong if:** the check fails on W; W holds over 2 MB idle (the counter held 1.3); library and world pass 600 lines; anything in aos had to change.
- **Time:** about 35 min.

## L2. Many waits at once

- **Files:** `client.lua` and `world.lua` change; `rules/` with one example.
- **Size:** about 120 lines more. The probe's loop is 93 lines: [try/co.lua](try/co.lua).
- **What:** each request is a coroutine. `llm()` and `ask()` give way while they wait. **[C]** Each object says which words only look. Changing words of one object queue, looking words answer at once (hole H2). Every wait has a time limit, so two agents that ask each other in a ring end with an error, not a hang (hole H4). `ctl stop` ends the waits with an error.
- **Tests:** 20 `llm()` calls waiting 5 s on a fake llm while others ask `get`; a looking word on the object that waits; a ring of two; stop during a wait.
- **Measured already:** with 20 pending, median 0.03 ms, worst 10 ms, 1.05 MB, all 20 answered.
- **Risks:** a value read before a wait may be old after it. The queue hides this between changing words, not from looking words. A rule that calls back into its own object must fail with a clear text.
- **He sees and tries:** writes a rule of ten lines (his 758), calls it from a shell, and calls `status` while it waits.
- **Stop here:** a running place for ordered programs. This is what the 12-12 order asked for.
- **Wrong if:** another request takes over 50 ms with 20 pending; a looking word waits for an `llm()`.
- **Time:** about 25 min.

## L3. One real rule moves in

- **Files:** one rule in `w/`, one hook that sends W a request. Changed in aos: that hook's setting only.
- **Size:** about 50 lines. Which rule: he says, after L2.
- **Tests:** the old and the new rule side by side on the same events for a day; then the old one off.
- **Risks:** W down means the rule does not run; the hook must say so and not hang the agent. The rule is on the live tree, so the window installs it, not a line.
- **He sees:** the rule's decisions in W's log, one line each, no conversation text.
- **Stop here:** W does one useful thing.
- **Wrong if:** it needs a way into W other than a request; or it was easier to read in its old place.
- **Time:** about 30 min and a day of running.

## L4. A light agent in W

- **Files, new:** `lightagent.lua`, `tools.lua`, tests.
- **Size:** about 800 lines, the most work by hand.
- **What:** the loop in Lua, history on disk, tools as processes.
- **Tests:** a list of words fixed beforehand (say, ask, clear, status, stop); a tool that hangs; a restart in the middle of a round.
- **Risks:** **[C]** two kinds of agents. The light one does not fit `aos-spec/agent` at first and must not claim to. One crash stops all of them. Its tools run model-made commands, so they need the same boxes as today, outside W.
- **He sees and tries:** talks to it with the same `aos req` words as to a normal agent.
- **Stop here:** compare one week of use with an fsm agent.
- **Wrong if:** an idle one holds over 1 MB (an fsm agent: 26, or about 18 after P1); it cannot answer the fixed words; it needs its own mail, timer and hooks to be of use.
- **Time:** about 60 to 90 min (inferred, the least sure of all). Decide only after L3.
