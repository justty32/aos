This folder is the planning line ideas-plan-1220 for the 13 ideas in `ideas-after-1216`: the collector's brief, fable's roadmap and opus's review; he ruled on 12-20 (section 他的裁決), nothing is built yet.

← [12-20](../README.md)

Basis: his 12-20 words 「點子清單那個可以派正規流程去規劃了。」 Collected by opus with four sonnets reading in parallel; sampled line refs re-checked by opus. Only the repo and the live tree were read; nothing was changed.

| File | What |
|---|---|
| [brief.md](brief.md) | For each idea: his words, what was planned, decided and built (paths, commits), what is missing, dependencies, size; ten questions only he can decide |
| [fable.md](fable.md) | fable's roadmap: waves A–E of leftover steps, a text-first plan for #5, nine progress entries, two questions for him |
| [review.md](review.md) | opus's review: sound shape, but three wrong waits, decl-all missing, live-tree steps need his word, #9 not settled; what to dispatch now, six questions, names |

Main finding: 12 of the 13 ideas went through planning folders on 12-17/18, and most of their questions are decided. Only #5 (agents drawing pictures) was never planned, and #13 (Chrome on Windows) has no design. So what is left is ordering the leftover steps, not planning from scratch.

Related, overlaps only: `old-ideas-1217` (determinism, aos htop), `proto9-next` (namespace kernel), `idle-agent` (timer hosting).

## 他的裁決（12-20）

His words (12-20, about 13:45), item 2: 「點子清單能派就派，剩下都按推薦，portable就用檢查。」 (Item 1 of the same message parks res-kernel-1220, see [res-kernel-1220](../res-kernel-1220/README.md); item 3 rules decl-all-1220, see [decl-all-1220](../decl-all-1220/README.md).)

What it settles, per review.md §(b):

- Q1 chores on the home tree: 乙. The scripts mail only when they find something (as `end-check` prints only failures); the morning page goes to a file the window reads when he opens the session. A small `repo-check` change comes first; then the window sets it up on the home tree.
- Q2 `attention` on the live `user`: 甲, now; the window does it. `limits.json` on llm-proxy: still ask him what limit he wants (and who writes it).
- Q3 portable: 甲, a check. "Portable" means the object passes `proc/portable/`'s requires; there is no mark. This replaces his 12-19 「portable就只標記一下就行」.
- Q4 #5 status pictures: 甲, `tree-draw` (ASCII and an HTML file, no model) plus the drawing-rules page.
- Q5 order, once decl-v2-1220 has landed: portable, then updatable, then blueprint, then the sandboxed kernel. The blueprint read-back of bindings and the sandboxed kernel also wait on res-kernel, which he parked.
- Q6 #13 (Windows kernel with Chrome): ask him next week, once Windows runs agents.
- Dispatch now (review §(a)): newcomer round 1 with `wf/tools/scratch up --commit c2710b86d` (not `--base`); ns blockers 1 and 3. By 14:00 the window had dispatched `chores-quiet-1220`, `tree-draw-1220` and `ns-blockers-1220`.

Names approved by 「按推薦」: `wf/tools/tree-draw` with `--html FILE`; `pictures.md` in the handbook (`proto9/install/handbook/`); `aos-blueprint destroy`; `--var name=value`. `mask` is dropped: the Debian conffile rule he approved already keeps a deleted default from coming back.

Progress entries made from review §(c): `chores-live`, `newcomer-round1`, `ns-blockers`, `peer-port`, `blueprint-gaps`, `portable-updatable`, `attention-live`, `status-pictures` (work), `limits-live` (user-decide: what limit). `ideas-after-1216` now points here. The peer pointer to the authorization rule is in `link-sandbox-1217/README.md`, not in `proto9/tool/peer/README.md` (already over the size limit).
