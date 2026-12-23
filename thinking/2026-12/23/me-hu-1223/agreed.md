What fable, astra and argon all agree on after one round of cross-reading on merging `me` and `hu`: the shape, the repairs that need no ruling, and what stays as it is.

# Agreed

← [README](README.md)｜[forks](forks.md)｜for him, in Chinese: [給他看](給他看.md)

Merged by the host from draft-*.md and reply-*.md. Paths under `proto9/`; AT = `lib/agent/attention`. Read from code, nothing run.

## The answer

1. **They can merge for the person, not underneath.** One command, `me`, in front; two mechanisms stay behind it. All three chose candidate (b).
2. **What they are.** Both act on one node, not on all agents. `me` works the queue of things waiting for the person. `hu` fills the seat of that node's model. The queue works without a human seat and the seat works without a queue; they meet only where a spoken round is parked and attention turns it into a queue item. There `me answer` already does what `hu answer` does.
3. **`hu` absorbing `me` is no candidate**: he chose the name `me` on 12-17, and the seat has no place for letters, `later` or `leave`. Installed name stays `aos-me`.
4. **Main argument against the merge**, said by all: one word then acts on two kinds of thing with two kinds of id, for a kind of node nobody uses today. It also does not change how most questions reach him (on a window's screen).

## The shape

| He wants to | Today | After |
|---|---|---|
| see what waits | `me ls`, or `hu wait` | `me ls` |
| answer | `me answer u2 ...`, or `hu answer m1 ...` | `me answer u2 ...`; `m1` works too |
| refuse | `me drop u2`, or `hu cancel m1` | `me drop u2`; `m1` works too |
| go away, come back | either one's `afk`, `back` | `me afk`, `me back` |
| look after another node | `me -x <root>`, or `X=<root> hu` | `me -x <root>` |

- `answer` and `drop` look at the printed id: `u<n>` is a queue item, `m<n>` a spoken message. The two cannot collide on one node (`AT/attention_store.py:67`, `lib/agent/agenttalk.py:40`). argon looks at whether the node has attention first and uses the id for the rest; the result is the same for him.
- On a node without attention, `me ls` shows parked rounds and all new mail, not only the butler's notes.
- No `X=`: the node is `$AOS_AGENT_SELF` or `-x`, never a guess.

## Repairs that need no ruling

All three want these first, merged or not.

1. **A failed delivery is reported as success.** attention stores "answered" (or "dropped") before it delivers and exits 0 whatever happens (`AT/attention_user.py:125-130`, `:178`, `drop` `:189-193`); `me` then hides the reason (`AT/me:72-75`, `drop` in `main`); meweb says ok too. This also covers answers to **letters**, the way he does use. He must see which id, that it did not arrive, why, and what to do.
2. **One owner of a parked round.** Today `human-llm`, `hu` and attention each write the desk files. One shared piece of code; the first answer wins, the second is told "already answered".
3. **Refusing a round of several messages** drops all of them and clears the desk; today `me drop` drops the first, `hu cancel` clears too much.
4. **Attention records what really happened**, instead of taking "no longer parked" for "answered by hu" (`AT/attention_fwd.py:274-277`). Today a cancel is stored as an answer, and a round parked again after a retry can vanish from the queue for good (`:201`).
5. **A finished round cannot be corrected by running it again**; say so. A correction goes as a letter.
6. Small: `hu` exits silently on a node with no desk; `human-llm --desk` elsewhere is refused aloud; `userstate.py:34` uses one temporary name for all writers.

Size, estimates only: repairs 150-200 (argon), 230 (fable), 350-550 lines (astra, who adds calls on the agent and recovery after a restart). The merge itself: 130-240 lines more.

## Stays as it is

- An answer to a spoken round goes bare, with no confirm text: a caller that expects `42` gets `42` (`spec/agent/attention/main-user.md:49` promises the text on letters only). fable would still let him know this is so.
- `afk` is per node. In one node it cannot disagree between the two commands: one file.
- A second node where he answers is looked at with `-x` until one really exists.
- meweb and Telegram use neither command, so the merge does not touch them; the repairs help meweb. On Windows the web page is the way in, not a ported command.

## For whoever builds it, not for him

- **Where the shared code is reached.** fable and argon: a plain module beside `human-llm`, no new call; when `spec/user/` is written, a small extension wraps it. astra: also calls `agent desk ls|get|answer|drop`, because only the agent, under its lock, can stop a cancel or a retry from cutting in between. fable grants that files cannot drop a whole round in one step and would add a general word to `ctl` if that is wanted. Settle this in the repair plan.
- **`parked` is announced before the round is parked** (`lib/agent/agentround.py:177-178`). argon: move it after. fable: harmless, the hook is queued. astra: a fast answer can come too early. Not tried.
