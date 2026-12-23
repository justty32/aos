Astra's independent first draft (stage 2) on whether me and hu can merge: one command for the person, two ways an answer travels, one owner of each parked round.

# draft-astra

## Q1. What are they?

`me` means “I am this node”: take my next batch of decisions, use my mailbox, announce my absence, even steer my agent. It is **not** an inbox across all my nodes. `hu` means “I supply this agent's model replies”, plus mail and presence conveniences. In `ack` mode the model acknowledges immediately; nothing awaits a human reply through `hu`. In `park` mode one reply completes a round, possibly for several speakers. Attention can carry that round as one question, but also carries things that never ran a model. Conversely a human model needs no attention extension. Two overlapping roles, not two views of one collection. This fits quotes 125, 303–307 and 724 without inventing a new kind of user.

Paths under `proto9/`; AT = `lib/agent/attention`. See `AT/me`, `lib/llm/hu`, `spec/llm/impl.md:59`, `spec/agent/attention/as-attention.md`.

## Q2. What can merge?

Examples in order: see, answer, refuse, away/return, second node. `/B` is its absolute root. Rough changed lines including tests and docs, not measured. B and C include the same Q3 repair; estimates are alternatives.

**A. One model: attention absorbs the desk interface.**

`me ls`; `me answer u2 yes`; `me drop u2`; `me afk` / `me back`; `me -x /B ls`.

Require attention on every human node in park mode. Give every parked round a queue id, including old ones on attachment. Make the desk private transport; refuse removal while needed or provide migration. One queue and decision history. Loses independent operation without attention, raw inspection unless restored, and freedom to remove attention. The inverse, making every ask a model round, is worse: notices need no answer, mail has reply chains, recommendations and deadlines have no desk equivalent. Rebuilding those makes another attention.

Change `spec/agent/attention/as-attention.md`, `main-user.md`, `spec/llm/impl.md`, human source, extension lifecycle, forwarding, desk, commands and tests: 15–23 files, 850–1,500 lines.

**B. One front, two mechanisms. Recommended.**

`me ls`; `me answer u2 yes` or `me answer m1 yes`; `me drop u2` or `me drop m1`; `me afk` / `me back`; `me -x /B ls`.

Keep `me ls` taking a batch. Add a count of desk rounds **not represented** in attention, listing those when attention is absent; retain the butler fallback. `me wait` inspects rounds and new mail without taking a batch; `me mode park` selects the human model. Default to `AOS_AGENT_SELF`, explicit `-x` wins, otherwise explain and stop. Never guess the only human node. Resolve ids by kind, not by retrying another operation after failure. Recommendations, `--all` and `later` stay queue-only.

Raw inspection can bypass screening; label it and keep raw text out of normal batches. New words override agent passthrough; retain `aos req` as escape. Specify desk calls, id mapping and delivery in `spec/agent/park.md`, attention `main-user.md`, `impl.md` and llm `impl.md`. Change agent calls/control, desk, AT host/user/forwarding, both commands, standard words and tests: 13–20 files, 550–950 lines.

**C. Two fronts, common operations.**

`me ls` / `hu wait`; `me answer u2 yes` / `hu answer m1 yes`; `me drop u2` / `hu drop m1`; either `afk` / `back`; `hu -x /B wait` or `me -x /B ls`.

Keep `hu cancel` as alias. Share target defaults and presence options. Same desk calls and delivery rules as B, no combined listing or cross-kind dispatch. Less change, but the person must know which view missed something. Same core files/specs, simpler fronts: 11–17 files, 450–800 lines.

**D. Keep today.**

As C except `hu cancel m1`, and outside his alias use `hu -x /B wait` even for the first node if `X` is unset. Zero changes. Keeps false successes and competing writers; I would not keep D even if he seldom parks anything.

B saves a choice (585) without requiring a new service. Build C's common operations first. His reported history suggests little stored work to migrate, not that merging fixes his main route to questions.

## Q3. Where the distinction matters

**AI first.** Add `U agent desk ls|get|answer|drop` with JSON results, usable without attention. Return exact round ids, speakers, state and associated queue id if known. Keep `attention ls|get` for inspection, `next` for showing. Both answer paths call one in-process desk operation; neither shell writes answer files. Agents asking the user still use `AOS_USER_KERNEL` and `attention ask` or `agent ask`. Reachability is not proof the person typed a reply (`spec/agent/attention/main-user.md`).

**One round, one decision.** `hu` is not a waiting caller; the speaker's `listen m1` is. If `u2` names that round, answer either id once. Under the agent's control lock check the exact parked group, reserve it, persist the decision and schedule retry once. A competitor gets existing status, not permission to overwrite. Distinguish accepted from delivered; reconcile on completion and restart. Keep failures visible for recovery. No correction by rerunning a finished round; send a separate letter. Ordinary attention corrections remain.

The pack understates the failure. `AT/attention_user.py:118` records answered **before** delivery; fixing `me` output alone cannot help. `lib/agent/agentround.py:176` fires `parked` before `finish` parks it. A fast answer can arrive too early. Publish actionable work only after parking. `AT/attention_fwd.py:274` guesses answered from absence after ten seconds; retry and cancellation also remove parked ids. Use actual outcomes. `hu wait` should never move files on that evidence.

`lib/agent/agentctl.py` drops one message for `ctl cancel m1`, not a group. Show all recipients before answering or dropping; use `drop_group` for desk refusal, never bare `ctl cancel`. Recheck membership after individual cancellation; refresh the remaining question. Reject unsupported custom desks explicitly rather than write to the default (`lib/llm/human-llm`). Guard mode changes with outstanding work.

**Presence and nodes.** Same root already means the same `user-state.json`; different roots may disagree intentionally. Share `lib/llm/userstate.py`, including `--by`, with unique temporary files for concurrent writers. Show node identity with every batch; never combine bare `m1` or `u2` across nodes.

**Other fronts.** meweb should use those calls, preserve `--once` and report pending delivery. Telegram mail stays mail; queue actions need explicit node and item references. On Windows start with the browser reaching the existing owner, not a second desk or shell port. Native later needs a root resolver and the same calls, not Unix path tests.

Read-only. Shell history, live use, Telegram, Windows and quote wording from pack, not independently checked; no runtime tests. `test/misc/p-human.sh` covers one answer, not these races.

## Q4. Names

Prefer `aos-me` installed, `me` short, `hu` a compatibility adapter preserving `X`, `-x`, English/raw output and existing words. His choice is recorded in `thinking/2026-12/17/newcomer-user-1217/11-小實驗結果.md:75`. Alternatives: promote `hu` and retain `me` as alias (reverses that choice), or `me desk ...` for explicit separation (extra typing). No new installed name needed.

## Q5. Only he can rule

1. **What should the ordinary view expose?** (a) Only screened work, risk missing unbridged rounds; (b) also show their count and how to inspect them, one extra step; (c) show all raw questions, bypass language and batch rules. Recommend b.
2. **One working presence across nodes?** (a) Independent, repeat updates; (b) explicit named group, one update with per-node failures; (c) automatic global state, cannot quietly leave one role. Recommend a until he routinely tends several, then b if requested.
3. **What should he remember?** (a) `me` alone, old `hu` still works; (b) teach both roles, two vocabularies; (c) require one queue everywhere, give up bare park nodes. Recommend a, not removal of `hu`.
