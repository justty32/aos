Astra's stage 3 reply to Fable and Argon on merging `me` and `hu`, separating the repairs from the choice of interface.

# reply-astra

Paths under `proto9/`; AT = `lib/agent/attention`. I checked the files, not the running system. I mistakenly listed my mailbox once; it was empty. No letters read or sent.

## To Fable

1. **Seat and queue: agree on the distinction, not the dependency.** The queue can run without a human seat and the seat without a queue. Swapping the model does not require removing attention. `AT/attention_plug.py:43` requires a running agent, not a particular model. This strengthens your case against (a).

2. **Build (c) first: agree.** The common operation is worth doing even if he keeps two commands. But sharing the desk layout is not enough. A file claim cannot by itself exclude `ctl cancel` or retry. The agent owns that choice under its lock (`lib/agent/agentctl.py:79`). I would put file handling beside `human-llm` as you suggest, but expose the decision through the agent. Refuse a parked round that has no human desk; do not treat every exit 3 as a request for words.

3. **Dispatch by installed extension: disagree.** Add attention between `hu wait` and answering an existing `m1`. `attention_open` installs hooks but does not import parked rounds (`AT/attention_plug.py:26`). Your rule would send a valid id to the wrong collection. The printed id survives that change. Your retry example shows why even a node with attention needs a way to inspect the desk.

4. **Retry and sweep: agree.** The ten seconds are the item's age, not ten seconds continuously absent (`AT/attention_fwd.py:274`). An old item can close on the first sweep during retry. Worse, `human-llm:77` moves the answer away before the agent has accepted its output. A cut then can leave a parked round with the answer in `done/`. Record the decision until completion; recover it rather than ask twice.

5. **Presence: mostly agree.** One file means one state, not safe simultaneous updates. `lib/llm/userstate.py:34` uses the same temporary name for both writers; one can replace it before the other's rename. Give each write its own temporary file. Agree on polling a second node and on the browser first.

6. **One version of `hu`: disagree.** `thinking/2026-12/17/user-attention-1217/09-舊路怎麼搬.md:27` explicitly retains both old words even later. A permanent thin adapter costs little once it owns no decisions. Agree not to add `cancel` to `me`; `wait` differs from `ls` because it does not spend a batch.

## To Argon

1. **Target and coverage: correction.** `lib/llm/hu:11` reads `X` or `-x`, not `AOS_AGENT_SELF`; his alias bridges them. `me` also lacks raw inspection on a node with attention. Neither difference disappears merely by deleting the shell script.

2. **Failed delivery: agree, and correct my own citation.** The premature write is `AT/attention_user.py:125`, not :118. The zero exits are :178 and :193. Changing only those exits is insufficient: `AT/meweb:242` can turn exit 1 plus an already recorded answer into an "answered" conflict. And `AT/attention_calls.py:135` already lets a listener read that answer. Track the decision separately from delivery, including a failed letter after a successful listen.

3. **Group refusal and corrections: agree on intent.** Do not loop over ids: another operation can intervene. Use `drop_group` under the lock, with the usual notification and save (`lib/agent/agentctl.py:36`). Refuse a second decision on a finished round, not corrections to ordinary asks. The early publication I mentioned is precisely `lib/agent/agentround.py:177`, before `finish` at :178.

4. **Import on attachment: partly agree.** It closes a gap but not a missed hook or a later retry. Reconcile against actual rounds. Importing old questions can also send their text to a butler (`AT/attention_fwd.py:211`); counting them first avoids silently changing who sees them.

5. **Separate extension: disagree for now.** An optional extension cannot be the sole way to answer a bare desk unless we add a new installation requirement. Presence already belongs to the node independently (`spec/agent/attention/main-user.md:65`). Agree on calls under the fronts, not on waiting for a new user spec to make the round safe.

6. **Windows and names: partly agree.** Removing shell dependencies helps, but fixing path tests and process launch does not make local desk writes work from another machine. Keep `aos-me`. I would not break the alias or `test/misc/p-human.sh:26` to get there. Agree on unwrapped replies.

## Positions

**A.** (b), one front, two mechanisms. Its main drawback is that the same word can act on a screened question or a raw model round with different correction rights.

**B.** `agent desk ls|get|answer|drop`, with a shared file module underneath. The agent can check the whole group and commit one decision; the module alone cannot.

**C.** Without attention: list rounds and new mail, including butler notes, using the node's language rules. With it: batch plus count of unrepresented rounds. Keep explicit raw `me wait`, no marking shown.

**D.** By printed id. `lib/agent/agenttalk.py:40` makes `mN`; `AT/attention_store.py:67` makes `uN`. No collision today within a node. Either can repeat across nodes.

**E.** Keep `hu` as a compatibility adapter indefinitely, including `X`, raw output and old words. Teach only `me`.

**F.** Changed my mind: leave model replacement at `me llm set` for now. Argon's alternative avoids adding a daily word for rare setup. Keep old `hu mode`; preserve desk settings and guard outstanding work.

**G.** Both layers. `AT/me:72` and :131 hide detail on success. Show each id, accepted/pending/delivered or failed, reason and safe next action. Nonzero on failure; never suggest resending a whole mixed batch.

**H.** No wrap. `spec/agent/attention/main-user.md:31` explicitly limits the extra text to letters. A model caller expecting `42` should get `42`.

**I.** Poll each, explicit root or alias; per-node afk. Forwarding needs a return path and duplicate control. No current second parked desk warrants that or a registry.

**J.** Repairs first: 350–550 changed lines including delivery, group ownership, retry/restart, presence and tests. Merge: another 140–240 for dispatch, views, adapter, words, docs and tests. Estimates, not counts.

The 320–350 estimates buy a thinner file-based change. Mine includes agent calls and failure recovery; I cut my upper end by deferring web desk controls, new mode syntax and automatic import.

**K.** Repairs now, merge later when he wants to use the desk through `me`. History does not establish that he needs it today. A false success on a letter matters even if he never parks a round.

## Only he can rule

1. **What should he learn and when?** (a) Repair now, teach `me` alone when he next needs a desk; (b) merge now; (c) keep teaching two commands. Recommend (a). The saving is a choice, not a new route for the questions currently on his screens.

2. **A round not in his queue: what should happen to it?** (a) Count it and offer inspection; (b) automatically bring it through attention, including possible butler translation; (c) list it directly in the ordinary view under his language rules. Recommend (a): visible without silently redistributing old questions or bypassing the batch.
