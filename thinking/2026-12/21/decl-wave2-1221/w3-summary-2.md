This file is part 2 of w3-summary.md: sections 4–5 of opus's wave 3 summary (questions only the user can answer, wrong citations found).

← [w3-summary.md](w3-summary.md)

## 4. Questions only the user can answer

Already settled, not to ask again: haiku/luna/cheapest-flash real-CLI tests are allowed without asking, as many as wanted, never on the live tree, no copying login data (user.md:68); webchat/wca send side stays prose (plan §1). He rules direction and new work; unanswered edge cases are not chased (user.md 大方向是他的, 什麼要先問他).

1. **Build wave 3, and which parts?** (new work needs his word; fable §6 "own short plan")
   a. All groups of §1 (w3-summary.md). About 6 min more default test time plus opt-in modes.
   b. Stub-only parts (stop/restart, peer, webchat limits); real CLI later. No account question needed now.
   c. Only stop/restart; peer and real CLI stay prose for now.
2. **Which Claude account for real-CLI runs on the company machine?** (B Q3 in w3-collect-b-2.md; the home exception `~/.claude-alt` for eca, user.md "他不在" bullet, covers home only)
   a. His own `~/.claude` as is: zero setup; the claude/session test deletes a transcript there, `/usage` reads his quota.
   b. A throwaway `CLAUDE_CONFIG_DIR` he logs in by hand once: isolated, one manual step for him.
   c. Run real-CLI cells only at home on `~/.claude-alt`.
3. **Should the default test run get longer?** (A §2.4 in w3-collect-a-2.md, B Q7 in w3-collect-b-2.md; it changes what every line waits for in `test/run`)
   a. Wave 3 in default fit-test: one command, ~11 min total.
   b. Default keeps ≤5 min; restart cells and long waits behind an opt-in flag: fast, but opt-in cells rot unless someone runs them.
   c. Long waits (>10 s) stay prose: no cost, those ~6 rules unchecked.
4. **Real small-model peer port agent** (peer impl.md:19-27, the six-line shell wall, B Q4 in w3-collect-b-2.md): test it on haiku (cheap; tests Claude Code's permission check, not only aos), or the fake-llm port is enough (the wall stays prose).
5. **Images out** (B Q5 in w3-collect-b-2.md): add a fake word (touches `lib/llm`, installed code), a local HTTP stub (test-only, checks our client not the upstream), or prose until `openai-image-gen` exists (~5 rules unchecked).
6. **tmux on the work machine** (B Q6 in w3-collect-b-2.md): own server per screen (`tmux -L <name>`), never his default server: ok, or real-screen rules only at home? Possibly fable's call if user.md's "不在活樹" is read as enough.

Dropped from the list as fable's (design) calls: call cap per `--real` run (his rule allows any number on haiku; quota short → stop and tell him, user.md), owner helper shape, D-object layout, butler via small `butler_wait`, peer 501-letter test.

## 5. Wrong citations found (~25 checked)

- A §2.2 (w3-collect-a-2.md) "over the plan's two per sub-line": plan §4 says up to 4.
- A §2.4 (w3-collect-a-2.md) "Plan §4 caps fit-test at 4 min": plan §4 says ≤5 min (4 min was the pre-review figure, review #11).
- A §1 end (w3-collect-a-2.md): "Explicit small forms (`butler_wait`, …) are wave 2": plan §1 puts butler out of wave 2; `butler_wait` is an impl conf key (attention/impl.md:19).
- A names `p-timer`, `p-eca`, `p-webchat` as harnesses: they are parts of harness `audit-misc` (misc/misc.sh).
- A's proc/kernel "detail:" mixes two files: 9-16, 17-30, 19-26, 32-51 are main-detail-restart.md; 57-58 is main-detail.md (both correct once resolved).
- B §4 (w3-collect-b-2.md) "llm line like `tree-eca.sh:15`": :15 is a `need` line; the llm line is :14.
- B §2.1 (w3-collect-b-2.md) "`claude -p` (`ecaargv.py:38`)": :38 is `def turn_argv`; the `claude -p` argv is :46.
- B §0 "`openai-image-gen` (`S/llm/impl.md:16`)": :16 is a table separator; the row is :19.
- B §1 "detail:44 … rebase, 3 tries": detail:44 says "a set number of times"; three is peer impl.md:11.

Checked and right: kernel main-restart.md:51-68, main-detail-restart.md:19-26, main.md:68-72, log.md:17-31, agent/main/restart.md:64-90, mail/main/main.md:34-37 (2000/32 MiB at :36), llm/kernel/main.md:140-145, webchat/main-queue.md:36-48 and :84-86, eca/kernel/main.md:103-111, timer/main.md:108-112, peer main.md:66 and impl.md:53-56, claude/compact.md:38,43, fitlib.sh:37, tree-eca.sh:4, inventory agent-core.md:90, user.md:68.
