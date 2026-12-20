This file is opus's review of fable's roadmap (fable.md) for line ideas-plan-1220: verdict, ranked issues with fixes, and what can be dispatched now, what to ask him, and which names need his approval.

# ideas-plan-1220 / review

← [README](README.md)｜[fable](fable.md)｜[brief](brief.md)

Basis: 「點子清單那個可以派正規流程去規劃了。」 A sonnet re-checked fable's 21 refs (13 true, 7 partly, 1 unsourced); opus checked progress files, name clashes, the working tree and the install, read-only.

## Verdict

Sound in shape: the waves are right, the #5 plan (text pictures, no model) is right, the nine entries are real and none duplicates an open one. It should not go out as written: three of its "waits" are wrong, it leaves out decl-all-1220, it treats three live-tree changes as plain steps, and two of its "settled" items go against his own words.

## Issues, ranked

1. **Live-tree steps written as ordinary steps.** A1 (chores agent + 3 timers + hook on home), B1 (`limits.json` in `llm-proxy/llm/`) and D1 (`attention` on the live `user`) all write into `~/aos/run`. Each needs his word, then the window does it. Fix: mark them "window, his word".
2. **Wrong waits.** B1 does not wait on `next-reinstall`: the installed llm kernel already reads `limits.json` (`~/aos/home/lib/llm/kernel/llmklimit.py`). D1 does not need res-kernel: attention already finds `user` by walking up the path when `AOS_USER_KERNEL` is unset (`proto9/tool/lib/aostool/userask.py:20-29`, `spec/agent/attention/as-attention.md:56`). D3 only half waits: teardown, `--var` and tests need only the names; the read-back of bindings waits on res-kernel.
3. **decl-all-1220 left out.** C2/C3 write new specs, and C4 and D3 add checks. Their form depends on decl-all's first question (decl beside the prose, or require as the rule). Fix: C2, C3 wait on decl-v2 *and* decl-all's answer.
4. **#9 is not settled.** His 12-19 words: 「portable就只標記一下就行，但可以做另一版標記」 (`19/think-1219/README.md:25`). Fable's "no mark" goes against them. His later v2 ruling retired `--claims`, so his own words now conflict. That is his question (b3). "Never T" is the window's reading (`he-1219.md:32`), not his words. The Debian conffile rule he approved already covers it: a conffile the admin deleted is not put back on upgrade. So `mask` is not needed.
5. **A2 command is wrong.** `scratch up --base C` builds a second install for comparison. To pin the commit use `--commit c2710b86d` (`wf/tools/scratch:3,72-74`).
6. **A4 is new work.** #5 is main's idea and he never spoke to it. 「圖多(ascii？…)」 was said about attention output. It needs his go and two names. So §4 #5 is not "settled".
7. **Ref fixes.** Sandbox order is `link-sandbox-1217/05` 第 7 題甲, not 04 第 12 題. 「先用一陣子信再看」 is alt's paraphrase. Push exception: home 23:00, company 17:00. The chores reservation (`06:47`) is about hosting `llm_proxy`, not a model stage. The Terraform mapping he saw (`portable-updatable-1218.md:77`) is drift/import, not `destroy`. Only the `-gen` pair of llm-iface is missing. Blocker 2 is fixed (`e1c1e3ec0`, in `next-reinstall`).
8. **§4 #2's sentence exists**: user.md 什麼要先問他 already says no agent's letter authorizes. Peer docs need only a pointer.

## A1 edges (real?)

- **Full-context turn per letter: real.** Home's window `main` is an eca; since notify-miss-1220 each letter is a turn, a cache rewrite after idle (token-cost-1219 `tree.md:56`), 2–3 a day.
- **08:00 with nobody home: plausible, unsourced.**
- **Cheaper:** the scripts mail only when they find something, as `end-check` prints only failures. The morning page goes to a file the window reads when he opens the session. On a clean day: zero turns. This needs a small `repo-check` change, which may add a flag name.

## Final lists

**(a) Dispatch now, without his word**
- A2 newcomer round 1 (his ruling 1 甲), with `--commit c2710b86d`. Tag any stall that touches decl or install docs as "may change with v2".
- A3 ns blockers 1 (`kernfd.py` `_step`) and 3 (`nsbwrap.py` `command`), under 「沙盒這塊都按推薦」. These files are not in decl-v2's dirty set. The worker claims them and overlays only its own files.
- Doc fixes in `wf/` and thinking: `link-sandbox-1217/README.md:76-77`, the `llm-iface-3` text, a peer-doc pointer to the authorization rule.

**(b) Questions for him**
1. *Chores on the home tree* (window does it).
   - 甲: as planned. Three timers mail `main` daily. Cost: about 2–3 extra turns a day.
   - 乙: cheaper. Mail only on findings, and the morning page goes to a file the window reads when he opens. Cost: a small script change first.
   - 丙: not now.
   - Recommend 乙.
2. *Two more live-tree go-lives*: `attention` on `user` for a week, and a `limits.json` on llm-proxy. For each:
   - 甲: now.
   - 乙: after the next reinstall.
   - 丙: no.
   - Also: who writes the limits, the window or the llm-proxy agent?
   - Recommend attention 甲. For the limits, ask what limit he wants first.
3. *portable: a mark or a check?*
   - 甲: a check. "Portable" means the object passes `proc/portable/`'s requires. This fits v2, but goes against his 12-19 words.
   - 乙: a mark. The object carries a line saying it is portable, and nothing checks it. This needs a mark mechanism that v2 dropped.
   - 丙: both. A mark, plus a check that verifies it.
   - Recommend 甲.
4. *#5 status picture*:
   - 甲: `tree-draw` (ASCII and an HTML file, no model) plus the drawing-rules page.
   - 乙: only the rules page.
   - 丙: park it until image generation is built.
   - Recommend 甲.
5. *Order after v2 and res-kernel* (fable Q1):
   - 甲: portable, then updatable.
   - 乙: blueprint.
   - 丙: sandboxed kernel.
   - Recommend 甲, then 乙, then 丙, as fable says, but after (b3).
6. *#13 Desktop route* (fable Q2, fine as written): ask only once Windows runs agents (next week); not urgent.

**(c) Names needing his approval** (none clash in the repo)
- `wf/tools/tree-draw` and `--html FILE`
- `pictures.md`: fable gives no folder; propose the handbook.
- `aos-blueprint destroy`: fits beside `show`/`build`/`read`.
- `--var name=value`: Terraform's `-var`. The only other `--vars` in the repo is in `tabledb fmt`, unrelated.
- `mask`: recommend dropping it (issue 4).
- Progress keys: `chores-live`, `newcomer-round1`, `ns-blockers`, `peer-port`, `blueprint-gaps`, `portable-updatable`, `attention-live`, `limits-live`, `status-pictures`. Titles drop the wrong waits (issue 2); his-word ones go in `user-decide`, `status-pictures` in `later` until (b4).
