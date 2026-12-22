Design brief for fable, astra and argon, line resource-framework-1222: revise the 12-21 resource framework with the user's 12-21 evening words (cost types as specs with compare, compress and convert).

# Brief: resource framework, round 2026-12-22

You are one of three designers: **fable**, **astra**, **argon**. You each draft alone, then read the other two drafts and answer them point by point, then converge on one design plus at most a few real forks for the user. opus moderates and does not design. Write in English.

## What to read (only these; do not roam the repo)

All paths are relative to the repo root `~/repo/aos`.

1. `thinking/2026-12/22/resource-framework-1222/work/quotes.md`: his words, verbatim Chinese. **They win over everything below.**
2. `thinking/2026-12/21/resource-framework-1221/design.md` (14 KB): yesterday's joint design by the three of you, after four rounds and a review. It is the starting point, not a fixed text.
3. `thinking/2026-12/22/resource-framework-1222/work/facts-proto9.md` and `facts-spec.md`: verified facts on today's code and specs (limits, ledgers, readings, the spec format, units). Open source files only if a fact there is unclear to you, and keep it small.

## Yesterday's design in eight lines

- Three questions, each usable alone: a **resource format** (what can be done with a measurement), a **stat/snapshot** (what is measured about a proc), an **assessment** (what is said about an exec, by itself or by anyone else).
- A format is a name (`eca.scope/1`) plus fields, each with a kind (`counter`, `gauge`, `peak`, `last`, `floor`, `label`) that fixes `sub`, `add`, `merge`. A format needing other arithmetic is a **resource object** carrying its own `.add`/`.sub` programs.
- A snapshot adds `series`, `epoch`, `at`; `diff` refuses pairs across a reset. Procs may answer `readings [<format>]`.
- An assessment has `subject`, `source` (`by`, `method`: self, source, run, human), `needs`, `traits` (the six function axes as suggested names), and `cost` keyed by timing: `start`, `rate`, `run`, `event`, `overall`. A self-claim is a file `X/cost.json`.
- A **measurer** is any callable returning an assessment, a human through attention included.
- **Match**: the object names interfaces it offers, the kernel names interfaces it manages, the overlap is the match. Not inheritance, no discovery.
- One lib `aosstat.py` beside `aoslimit.py`; `limits.json` unchanged. Explicitly left out: **a shared currency**, conversion, compare-beyond-numbers.
- Open forks A–D: A name of the self-claim file; B where `.add`/`.sub` live (format folder vs on the value); C the request word (`readings` vs `stat`); D may claims and stats carry object-backed values.

## What his evening words add or change (opus's reading; check it against quotes.md)

1. **A cost type is a spec** (第 755 段). Cost formats get their own spec folders (his example `spec/llm/costs/` for tokens and money, `spec/user/` for attention). A cost-type spec provides: **how to compare** (`.bigger`), **how to compress to a number** (濃縮成數值), **how to merge with, or convert into, another cost format**. Then a kernel runs simple generic algorithms (compare, pick, sum) by running those operations, knowing nothing of the type. This widens yesterday's op set (add/sub/merge) and says where the ops live: with the type's spec, which bears on fork B.
2. **Converge on a few hubs** (第 756 段). N formats must not need N(N+1)/2 converters. General units, **money** and **time**, are hubs; every other format converges there before comparing or computing. Exchange rates are free: anyone who disagrees brings their own. Speed is not our problem (rewrite in C++, or let a kernel load the module).
3. **When is not ours** (第 756 段). A kernel may judge before running, diff two snapshots while running, or book afterwards. The spec defines formats and operations, not when they are used.
4. **The hard part** (第 757 段): a conversion can change with time and situation ("I'm in a hurry, so an hour is expensive"), and its input may be missing something. In the conversation the window proposed, and he did not object: (a) operations are **pure**; what varies (time, how busy the user is, remaining quota) is passed in as input, and the type's spec says which inputs it takes; a kernel records which inputs it used; (b) **an exchange rate is itself a reading** (attention could report what the user's hour is worth now); books keep raw units, conversion happens at compare time; (c) an operation that cannot answer says what is missing; compare may answer "incomparable".
5. **Stricter spec formats, layered** (第 756 段): today a spec only has free-form `requires`; he wants optional stricter layers (string prefixes, JSON schema, or plain Python), in `spec/spec` or `spec/kernel`; he said "think about it tomorrow". The window leaned to layers requires → typed → Python, each layer itself a spec. A cost type needs at least a typed layer to be usable by a kernel. **Do not design the whole layering**; say the minimum a cost type needs from it.
6. **decl as executable** (第 751, 752 段; done in cf583838b): a spec's decl may now be an executable file or a folder of them. He said once cost is settled, "decl作爲可以exec的目標，也可以設定這個": an executable decl, as an exec target, can carry a cost claim too. Yesterday's fork A said a bare executable file has no folder to hold `cost.json`; that gap now matters.
7. **aos-C** (第 758–761 段) gives a concrete use: `if agent-alice-def.cost<be_money>() > 100 USD then …`, where the AI then reports that alice's cost has no conversion to money. So: an object's cost, converted to a hub, compared to a literal with a unit, with a clear error when no conversion exists. Quantities are one of aos-C's base structures.
8. **Why it matters** (第 763 段): managing the token use of the whole agent network is one of three headline outcomes of aos; managing the user's attention is another. The window noted that money/time are the common currency that ties them together.
9. **Spec versions** (第 758 段 ps): spec references and inheritance (v1.1, v1.2-yy) are the basis of interface upgrades and variants, "later". A cost type's name already carries `/1`; say whether that is enough for now.

Yesterday's §10 left out "a shared currency" and §2 forbade combining; the evening words bring a **declared, optional** common unit back in. Today's `limit/main.md` says "Each cost keeps its own unit; do not combine costs into one number" (see facts). Say what that sentence becomes.

## The lesson that still holds

On 12-20 he threw away a large plan (lookup orders, inheritance, env-var precedence): 「一整套計劃都太蠢了」. His own eca-kernel was: take the request, hand out slots, exit 0 if OK, the caller obeys or not. So: **formats, operation contracts and a small lib; no policy, no discovery, no central registry, no enforcement.** Every part optional; a kernel that ignores all of it is still valid. Follow Unix / plan9 / cgroups / Prometheus / units-of-measure precedent where it answers a question; ask the user only what precedent does not settle. Interfaces are designed for AI callers first: explicit parameters, consistent names, small and orthogonal. `limits.json` and `aoslimit.py` stay compatible. The old `aos cost` / `X/.cost` (removed 12-20, db355c0fa) does not come back.

## What your draft must answer

Write about 8 KB at most, sections numbered:

1. **Summary** in one paragraph: what changes from yesterday's design.
2. **Cost type as a spec**: what the folder holds (text, decl, operation programs, fields); the full operation set with exact calling convention (args or stdin, output, exit codes), for at least: `add`, `sub`, `merge`, `compare` (bigger/equal/smaller/incomparable), `scalar` (compress to a number: of what unit?), `convert` (to which formats). One real example type spelled out (e.g. LLM tokens, or attention).
3. **How it relates to yesterday's formats**: is the kind table a built-in cost type, a shorthand, or replaced? Does a resource object (yesterday's) become the same thing as a cost type?
4. **Hubs and conversion**: money and time; how a conversion and its inputs (exchange rates, urgency) are declared and passed; how a kernel compares a cost in format X with a limit in format Y; one hop only or a search; what happens when a conversion is missing; what is recorded.
5. **Purity and inputs**: exactly how varying inputs reach an operation, and how "missing input" is reported.
6. **Claims on executables**: how a bare executable (and an executable decl) declares cost, given fork A.
7. **The aos-C walkthrough**: the calls that `agent-alice-def.cost<be_money>() > 100 USD` makes under your design, and the error when no conversion exists.
8. **Spec format minimum**: the least a cost-type spec needs from a stricter spec layer, and where that layer would live. Leave the rest to him.
9. **Changes to yesterday's design**, section by section (keep / change / drop), and **A–D**: keep, update, or drop each, with reason.
10. **limits.json and migration**: what stays, what the sentence in `limit/main.md` becomes, first steps that are each useful alone.
11. **Forks for the user**: at most 4, only real direction or naming questions, each 2–3 options with plain consequences, your recommendation first.

Do not write spec pages or code. Do not edit any file except your own output.
