Fable's stage-3 reply in me-hu-1223: answers to astra's and argon's drafts point by point, final positions on the host's eleven points, and three questions for him.

# reply-fable

Paths under `proto9/`; AT = `lib/agent/attention`. Line numbers are of today's working files (`AT/attention_user.py` has another line's uncommitted edits: 8 lines ahead of the committed file). Nothing was run.

## To astra

- **"Answered" is recorded before delivery: changed my mind.** I had put finding 1 in `me` alone; the root is lower: `answer_one` stores `state='answered'` (`AT/attention_user.py:125-126`; your `:118` is the committed file's number), then calls `deliver` (`:130`), and `answer` returns 0 whatever came back (`:178`).
- **`parked` fires before the round is parked: true, small.** `lib/agent/agentround.py:177` fires, `:178` parks; but the hook is queued, not waited for (`lib/agent/agenthook.py:31`), and `finish` needs only one lock. No work for it.
- **Outcomes, not disappearance: agree.** The agent fires `done` and `cancelled` with the ids (`agentround.py:284-286`, `lib/agent/agentctl.py:123-124`). Two more hooks at `AT/attention_plug.py:16` replace the guess at `AT/attention_fwd.py:274-277` and end finding 2.
- **`agent desk ls|get|answer|drop`: disagree on the place.** The desk is one llm's own layout (`spec/llm/impl.md:64`); the agent knows an llm by stdin, stdout and exit code, and exit 3 is any llm's (`spec/agent/park.md:23`). Your reason, one decision per round, moved me part of the way: a module must give that. It can: claim by creating `answer/<key>` exclusively, read what `ctl retry` returns, take the claim back when it fails. Files cannot drop a whole round in one step: `drop_group` (`agentctl.py:35`) has no call for one round; `ctl cancel <id>` drops one sentence (`:101-105`), no id drops everything (`:114-120`). If one step is wanted, it is a general word of `ctl`, not a desk word.
- **Accepted apart from delivered: agree.** A round cut off during its rerun is parked again after a restart (`agentround.py:250-252`, `park.md:51`), its answer still on the desk or already in `done/` (`lib/llm/human-llm:79`), and nobody retries. The module's `ls` must show that state and a second `answer` must retry.
- **No correction by rerunning a finished round: agree.** `attention_user.py:122` tries just that and can only fail. A correction to a round goes as a letter.
- **A count of rounds outside the queue, and `me wait`: disagree.** Better to close the hole than to show it. The sweep already reads `parked_ids()` (`attention_fwd.py:274`): let it make the item for any parked round with a desk entry and no item. That covers finding 9 (now read: `attention_plug.py:35-39` takes in mail only), a `talk_to_user` hook that failed or ran out its 60 s, and restarts. Raw stays `aos req <node> attention ls -j`, as ruled 12-17.
- **Reject a custom `--desk`; warn on `mode` with rounds waiting; a unique temp file (`lib/llm/userstate.py:34`): agree**, all small.
- **`hu` kept as an adapter with its own output: disagree.** That is candidate C kept for good.
- **"Two roles overlapping on one kind of work": agree; more exact than my "two layers".** attention needs no human llm, a human llm needs no attention: the best argument against (a).

## To argon

- **`attention_user.py:173-193` exits 0 on a failed delivery: agree** (`:178`, `:193`), letters too (`:116`, `:118`). In meweb the `ok: true` is `:281`; the check at `:279-280` catches it once attention exits 1.
- **`me` drops `--by` and the folder check (`AT/me:78-81`): not a defect.** Nothing in `lib`, `src` or `install` passes `--by` to user-state (grep); `me` is the user's word, so `by: user` is right. A wrong `-x` root ends in a printed error and exit 1 (`me:151-153`).
- **Import parked rounds at `attention_open`; cancel all ids and clean `pending/`: agree.** The import in the sweep (above) also covers a failed hook; a loop of `ctl cancel <id>` will do.
- **(b) "unblocks Windows": disagree.** `me` reads the node's folder and calls `aos req` (`me:36,42,79`); his nodes live in WSL. The `startswith('/')` fixes belong to a port of aos. The Windows front he named is the web page (`thinking/2026-12/17/user-attention-1217/09-舊路怎麼搬.md:33`).
- **Missing `aos req` writes "block" stand-ins and remote fronts: overstated.** meweb imports `userstate` on the node's own machine (`AT/meweb:267`); an AI in the seat has no desk (125). Your recommendation 3(a), verbs later under `spec/user/`, is mine too.
- **`hu mode` drops `--desk` (`lib/llm/hu:48`): agree.** **`aos-user` as the name: disagree**: he chose `me`.
- **Delete `hu` at once: disagree, mildly.** 12-17 passed "`hu wait`、`hu answer` 照樣能用" (same file, `:27`). A five-line forwarder keeps the word one version.

## Positions

- **A.** (b). Against it: one word with two behaviours and two id shapes, built for a node nobody stands on today.
- **B.** A plain module beside `human-llm`, imported by attention and run by `me`; no new call now. When `spec/user/` is written, argon's small extension wraps it.
- **C.** Without attention: parked rounds (id, who, words), then all new mail. With attention: the sweep brings every parked round into the queue; no count, no `me wait`.
- **D.** `ls` goes by the node: it has no id. `answer` and `drop` go by the id's letter. No collision: `u<n>` (`AT/attention_store.py:67`), `m<n>` (`lib/agent/agenttalk.py:40`). I had said "by node" for all; astra's "not by trying after a failure" moved me.
- **E.** A forwarder for one version, printing "hu is now me".
- **F.** Yes: `me mode ack|park`, keeping `--desk`. Without it the forwarder has nowhere to send `hu mode`.
- **G.** Both, root in `AT/attention_user.py`: do not end the item before delivery; exit 1 when any delivery failed. Then `AT/me:72-75` and `:131` stop replacing the line. He sees, in his language: which id, that the words did not arrive, why, whether it still waits.
- **H.** None, as today. The spec promises the text on letters only (`spec/agent/attention/main-user.md:49`), and nobody asks him by a spoken round now. The guard is his: question 3.
- **I.** Poll each (`-x`, or a second shell function) until a second such node exists; afk per node.
- **J.** Repairs, no ruling: G; whole-round drop with its desk entry; outcomes from `done`/`cancelled`; the sweep's import; the module with `hu` on it (findings 3-8). About 230 lines, 90 of them tests. Merge: `me` on a bare node, `mode`, the forwarder, two spec parts, `test/misc/p-human.sh`: about 150. The spread: astra priced agent calls with a lock, reconciling at restart and a raw view (and for (A) a migration: nothing was ever parked, pack d); argon priced the front and pointed fixes. Of astra's extra I take only the outcomes, ~60 lines.
- **K.** Repairs now: his node is in `park` mode, so the first direct `ask` to it walks this path, and G also bites on letters, the path he does use. The merge only with his word on question 1: nothing waits on it.

## Only he can rule

1. **Is a person's node without attention still a place where parked rounds are answered?** (a) Yes, `me` serves it; `hu` forwards for one version, then goes. (b) No: park needs attention, `hu` goes now. (c) Yes, with `hu` as today. Recommend (a).
2. **How much now?** (a) The repairs now, the merge after question 1. (b) Only G now; the rest when a round first parks (724). (c) All in one line. Recommend (a).
3. **His words answering a spoken round: bare, or with the confirm text?** (a) Bare, as today. (b) Wrapped like a letter, in the module, so every way gets it. (c) Wrapped only when answered through the queue. Recommend (a) while nobody asks him that way; (b) if he wants all he types to carry it.

Not verified: his history, the live tree; line counts are estimates.
