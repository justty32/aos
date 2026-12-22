Design brief for the three designers (fable, astra, argon) of line resource-framework-1221: a shared resource framework for aos kernels.

# Brief: resource framework for kernels

You are one of three designers: **fable**, **astra**, **argon**. Each of you first drafts alone, then you read each other's drafts and answer them point by point (2–3 rounds), then converge on one design or a short list of real forks for the user. opus moderates; it does not design.

## What the user said (verbatim, the source of truth)

12-20 late night, after looking at orca (an IDE that wraps many CLI agents):

> 我們aos很輕量，或者說，一大堆東西都是選用的，還是界面，所以可以自己重做實作或拿掉不需掉的，把它弄得很輕量。然後我發現了一個很重要的我們缺的東西：kernel管資源這塊的好用lib，也就是一個通用的資源管理框架，由多個界面組成，比如某個可exec物件自己另外宣稱cost界面，然後kernel就看這個cost去做，還有stat界面的add/sub等界面，也就是界面的界面，講述這個stat格式如何支援add/sub操作，讓kernel可以測量某個proc在兩個時間點之間的diff。

Translation: aos is light; most things are optional and are interfaces, so you can reimplement or drop parts. What we lack: a good lib for kernels that manage resources — a general resource-management framework made of several interfaces. E.g. an exec-able object additionally declares a **cost interface**, and the kernel acts on that cost; and a **stat interface** with add/sub etc. — the **interface of interfaces**, describing how a stat format supports add/sub, so a kernel can measure a proc's diff between two points in time.

Same night: 「cost太粗糙了，之後得重新設計。」 (the old cost was too crude; redesign later). The old declared-cost system (`aos cost`, `X/.cost`) was removed on 12-20 (commit db355c0fa). Its text is in `old-cost/`.

Intended users of the lib: the llm kernel, eca-kernel, attention, and a future trust kernel (trust in another module's decl as a cost/resource for routing external libs; the user called it 「以信任度作爲成本或資源」, later).

Other context from him (12-20): the user's attention is a resource like tokens; kernels can stack (an agent may front the user's attention and bounce requests); over time agent judgment hardens into code.

## The lesson from the last plan he threw away (read this twice)

On 12-20 a formal plan for "how a proc finds the kernel managing its resource" (thinking/2026-12/20/res-kernel-1220/) produced a large framework: lookup orders, inheritance rules, three outcomes, env-var precedence. He threw it all out: 「一整套計劃都太蠢了」 ("the whole plan is too stupid"). His own replacement for eca-kernel was tiny:

> eca-kernel 收到請求後想幹嘛就幹嘛，想怎麽做就怎麼做，一開始可以先做發名額。不用考慮那麼多，名額夠的話就返回退出碼0或OK，至於對方要不要遵守，是對方的事。

(The kernel does whatever it wants with a request; start with handing out slots; quota OK → exit 0; whether the caller obeys is the caller's business.) And the binding is just written in the agent's own llm line, no env vars, no tree walk.

So: **define formats and a small lib; do not define policy, discovery, enforcement, or a central registry.** Every part optional. A kernel that ignores the framework must still be a valid kernel. If your design needs a diagram with more than a few boxes, it is probably what he threw away.

## Design rules in aos

- Interfaces first designed for AI callers: explicit parameters, consistent names, small and orthogonal, no hidden magic. Data is free-form JSON; standards are declared, not enforced (`.decl` says "I follow X"; checking is optional — 12-21 he said decl is mainly description).
- Follow Unix / plan9 / cgroups / Prometheus precedent where it already answers a question; don't ask the user what precedent settles. Ask only real direction questions.
- Program output is English. Python, files ≤ 900 lines / 24 KB.
- Existing shared pieces: `proto9/spec/impl/std/limit/` + `proto9/lib/base/aoslimit.py` (the `limits.json` table used by three kernels). Say whether your design replaces, wraps, or keeps it.

## The survey (facts, read before drafting)

`survey/`: `llm-kernel.md`, `eca-kernel.md`, `attention.md`, `limit-and-old-cost.md`, `proc-and-agent-usage.md`. Each is ≤ 6 KB, written by sols from the code and specs. Open source files only if a survey fact is unclear to you; keep reading small.

## What your draft must answer

Write `drafts/<your name>.md`, English, at most 8 KB. Sections:

1. **One-paragraph summary.**
2. **Stat interface**: what a stat is (shape, a real JSON example), how a proc or kernel exposes it.
3. **Interface of interfaces**: how a stat format declares that it supports add/sub (and anything else you think needed, e.g. counter vs gauge, merge, compare-to-limit); where that declaration lives; one example format spelled out.
4. **Cost interface**: what an exec-able object declares, how a kernel reads it, how it differs from what the old cost did, estimate vs actual.
5. **Diff across time**: two snapshots → a diff; restarts, resets, day roll-over, missing fields.
6. **The shared lib**: module name(s), the 5–10 functions with signatures, what stays out of it.
7. **The four users**: for llm kernel, eca-kernel, attention, trust kernel — what each would declare and call, 2–4 lines each. Migration from today's ledgers and `limits.json`, briefly.
8. **What you deliberately leave out.**
9. **Forks for the user**: at most 4 questions only he can answer (direction or names), each with 2–3 options and consequences, your recommendation first.

Do not write spec pages or code. Do not edit anything except your own draft (and later your replies).
