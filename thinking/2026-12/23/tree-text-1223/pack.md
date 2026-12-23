Fact pack for tree-text-1223: his words on turning the live tree into text, alt's readings (marked), what exists, the measured sizes and costs, and the seven questions for the three designers.

# Pack

← [README](README.md)｜facts: [tree-numbers](facts/tree-numbers.md) (sizes, costs), [mechanisms](facts/mechanisms.md) (what can be read, and how), [refusals](facts/refusals.md) (how calls are refused today)

## 1. His words (alt's screen, 2026-12-23), verbatim

W1. 「你這邊開兩條正規線，一個去幫我想想，目前~/aos/mnt底下這棵活樹，如何化做文字，包括這個化做文字的過程怎麼進行的，是否可以評估成本、進行優化(使用更便宜的模型或寫成程式)，還有能否更深入去看看各節點他們的用途(工具、cwd、過去歷程)，以更好的描述這個深入去看，或許也包括直接去詢問各agent，也就是說，這個化作程式的過程也是一個程式，也可以變成文字，變成文字後可以有ask_agent()這個函數的呼叫，所以他也可以計算成本，這是超乎想像的程式，不像以前只能死板的跑，或是直接仰賴agent，並想想看，這個過程一開始只是讓agent做，後來想要慢慢優化的話，可以是添加工具、或添加子task(臨時性的)，並看看他如何引入或創造介面。」

W2 (added while facts were being collected). 「剛剛那個我補一句，ask_agent()，他會向agent發出請求，或是臨時起一個agent，這個動作會需要llm kernel或eca kernel，要是被擋下來了的話？這有點類似系統呼叫被拒絕(因為你要求太多記憶體了)」

His second line, comparing without numbers, is compare-noq-1223. Where a design must compare two descriptions or two versions of the process, name the need and leave the method to it.

## 2. alt's readings (NOT his words; argue where they look wrong)

- R1. The real running tree becomes text: its shape, and what each node is for.
- R2. Turning it into text is itself a process whose cost can be estimated and cut: a cheaper model, or parts written as a plain program.
- R3. Going deeper per node: its tools, its working folder, its past (history, mail, ledger), and possibly asking the agent itself.
- R4. So the process is a program, and that program can be written as text too (aos-C), with calls like `ask_agent()`, so its cost can be computed before and after running. Neither rigid like old programs nor wholly an agent.
- R5. The growth path: at first one agent simply does it; optimising adds tools or temporary sub-tasks. He wants to see how interfaces get brought in or created.
- R6 (on W2). `ask_agent()` sends a request to an existing agent or starts a temporary one. Either needs an llm kernel or the eca kernel, which may refuse, as malloc may fail. Refusal is a normal, typed result of every step that spends, not a crash.

## 3. What binds

- `direction-1223/rulings.md`: mechanisms, not one fixed policy; anything can be a cost; a grown change spends user trust; his attention is time.
- `unfix-1223/agreed.md` and the four bins (`wf/workflows/dispatch/aos-teams/11-問他之前.md`): only formats and promises are fixed; the rest gets a default that can be changed and seen.
- aos-C plan (`aos-c-1223/plan.md`, `interfaces.md`), organised 「以介面為重點。」: five interfaces: what a text must make determinable; claim; call row; decide; back from a tree. The text may be prose. Rebuilding gives the same shape; what has no place in the text is listed as a gap.
- Its stage 2 (`aos-c2-1223`, being built now) does shape both ways on its own scratch tree of three nodes. It gives node to source lines, a rebuildable text, a gap list; not a live tree, purpose or past. This line is the next size up and does not redo it.
- The call row (`aos-c1-1223/record-format.md`) is the record each call leaves.

## 4. The tree, measured (45 nodes, depth 4, 43 running)

15 eca agents (work through a CLI), 15 fsm agents (aos keeps the conversation), 3 remote doors, 3 human desks, 5 plain kernels, 1 llm kernel, 3 services.

| Way | Tokens | Note |
|---|---|---|
| (a) shape, by program | 0 to make, about 340-460 to read | 1,373 bytes, 0.11 s |
| (b) one agent reads everything once | 3.9M-5.2M | 15.6 MB, 20-27 windows of 200k; fsm histories are 85% |
| (c) bounded digest per node | 100k-129k | config, system text, last 8 KB of history, last 2 KB of mail |
| (d) one question to each of 33 model agents | 2.2M-4.8M | the question is tiny; each asked agent re-reads its own context |

Assumed: 3 to 4 bytes per token, and the eca share of (d). No price source, so money is unknown. Cached tokens may cost less; not measured.

**What follows from the facts (host's reading):**

1. Asking everyone costs about 17 to 48 times the bounded digest, nearly all hidden in the asked agents.
2. The mount serves only listing, `@state` and `meta.json`. Everything deeper is behind `@real`, a link out of the read-only mount into the real, writable folder.
3. No node has a purpose field. The nearest are system text, and goals (set on 2 agents).
4. History, mail, system text, tools and llm line share one file per agent (`agent/save.json`): nobody can read a node's configuration without opening its past.
5. The 15 fsm agents share one working folder, so cwd says little about them.
6. An eca's real conversation lies outside its node.
7. The tree moves while it is read: history grew 0.1 MB in a minute.
8. `agent ask` always enters the asked agent's history. Avoided by a one-shot `llm call` on material the caller assembles, a fresh agent from the source (no past), or a fork (creates a proc).
9. One `ask` cannot be priced exactly: ledger rows carry no message id, and eca usage is booked elsewhere.
10. No refusal is structured. `agent ask` turns a refused model call into exit 3, "taken, do not resend". No dry run exists; only the eca kernel's `take` really reserves a slot.

## 5. The seven questions (organise by interface first)

1. **The live tree as text.** Which layers (shape, configuration, purpose, state at a moment, past)? Which round-trip and which only describe? Who reads it (him reviewing, an agent rebuilding, a new agent joining), and does one text serve all?
2. **The process as a program.** Write it as text in the aos-C manner: `list_nodes()`, `read_meta(n)`, `digest_history(n, limit)`, `ask_agent(n, question)`, `merge()`. For each step: who does it today, its cost (tokens, seconds, the asked agent's cost and interruption, his review), what it returns and reports about itself. How is the whole estimated before (a range) and booked after, and how does a caller cap it?
3. **`ask_agent()` as an interface.** What is asked; how the answer is bounded and checked (an agent may describe itself wrongly: tools used, files touched and ledger can correct it); what it costs the asked agent; when it is not allowed; the default.
4. **The growth path.** From one agent doing it all: where a tool replaces a step, a temporary sub-task splits off, a cheaper model suffices; what decides each move without fixing a policy; how an interface is brought in or created: what gets named, where written, when a promise. One worked example, from agent only to two tools and one sub-task.
5. **Impossible or unwise.** What must not go into the text, what is stale at once, the useful length, the risk that the text is trusted more than the tree.
6. **Objection and first step.** The strongest objection to the whole idea, and what would change your mind. The smallest step he could run this week: cheapest model, real tree, read-only.
7. **Refusal (W2).** (i) Which refusals are worth telling apart, as an errno-like list: who, why, worth retrying, when? (ii) What the text of the program does on a refusal: fail the whole, skip and say so, degrade to a cheaper step, wait and retry, ask whoever pays for more, ask him; the default; how a partial result is marked ("12 of 45 nodes not asked: refused by the eca kernel, no slot"). (iii) Asking beforehand or reserving: what does such an answer promise, and what not? (iv) What the format fixes: who refused, which limit, how much was asked, how much is left, whether waiting helps; and today's gaps. (v) What refusals and retries themselves cost, in the record. Say where the system-call comparison breaks.

## 6. Not read

Contents of histories, mail, system texts, working folders, ledgers (a local script parsed the agents' save files and printed only lengths and counts); CLI transcripts; anything under `secret`. aos-C stage 2 was read half-built.
