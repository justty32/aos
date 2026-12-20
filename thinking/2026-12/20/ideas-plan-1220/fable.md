This file is fable's plan for line ideas-plan-1220: one ordered roadmap of the steps left from the 13 ideas of `ideas-after-1216`, a small plan for idea #5, the progress entries to add, and the collector's questions settled or put to him.

# ideas-plan-1220 / fable

← [README](README.md)｜facts: [brief](brief.md)

Basis: his 12-20 words 「點子清單那個可以派正規流程去規劃了。」 Re-checked today, read-only: home has no `chores` and no timer but `peer-clock`; no `newcomer-run-*`; no `openai-image-gen` or `fsm-image-gen` in `proto9/`; install is `c2710b86d`. `.decl` v2 (decl-v2-1220) and the resource-kernel lookup (res-kernel-1220) are not redesigned here; steps only wait on them.

## 1. Roadmap

Every medium step waits on one of today's two lines, so only wave A can be built now. Steps inside a wave run in parallel.

| Step | Idea | What | Size | Waits on |
|---|---|---|---|---|
| A0 | all | Bookkeeping: the entries and stale lines of §3 | tiny | — |
| A1 | #1 | Window pastes the six lines of `wf/workflows/dev-env/03-換機.md` 「這台該有的鐘」 on the home tree, runs seven days, then reviews per `chores-1217/08` 「跑一週看什麼」 | small | — |
| A2 | #4 | Newcomer round 1 as ruled (`newcomer-user-1217/08`): one opus, two fresh sonnets, `scratch up --base c2710b86d`; the station page becomes `wf/workflows/testing/04-新人從零走一遍.md` | small | — |
| A3 | #3 | ns blocker 1 (a sibling's `.sock` in a list, `kernfd.py`) and blocker 3 (nested `--ns` under `rest: ro`, `nsbwrap.py`) | small each | — |
| A4 | #5 | Step 1 of §2 | small | — |
| B1 | #7 | `limits.json` in the live `llm-proxy/llm/` | small | window's `next-reinstall` |
| C1 | #8–9 | Preset description column (spec has it, code not) | small | decl-v2 code (it edits the llm kernel) |
| C2 | #11 | `proc/portable/` as a v2 spec folder; carries newcomer blocker 3 (rpath-like `$AOS_HOME` in `.exec`: lib, install, mount links change) | medium | decl-v2; his go (Q1) |
| C3 | #12 | `proc/updatable/` spec, then the three-way compare in code | medium, then large | C2 |
| C4 | #4 | Round 2 on the v2 tree | small | decl-v2, A2 |
| D1 | #6 | `attention` on the live user for a week; butler's model half on the cheapest model | small | res-kernel |
| D2 | #3 | Sandboxed kernel; first factory ns list taken from spec-translator's `ns.json` | medium | A3, res-kernel |
| D3 | #10 | Blueprint: teardown, task parameters, wiring (mail, timer, goal), tests, read-back that shows bindings; one walk on a fresh computer | medium | res-kernel; names (§5) |
| D4 | #1 | Model stage of chores | medium | A1's week, res-kernel, his word |
| E1 | #13, #6 | Windows kernel with a Chrome agent; user moves to Windows | large | Windows running agents; Q2 |
| E2 | #8 | Company `llm-setup`, three fsm llm lines | small | he is at the company machine |
| E3 | #5 | Step 3 of §2 | medium | llm-iface steps 4–5 |
| E4 | #3 | Sandboxed eca | large, unplanned | per-host network rules |
| E5 | #2 | Requests, file viewing, real mounts | large, unplanned | 「先用一陣子信再看」 |
| E6 | #7 | Quota probe; determinism | medium; his | his words (§4) |

Why the waits. D1: he stopped eca-kernel step 8 when `AOS_ECA_KERNEL` was about to go into his shell; `AOS_USER_KERNEL` is the same kind of variable. D2, D3: res-kernel problems 8 (a closed proc cannot reach its kernels) and 7 (`aos-blueprint read` cannot show bindings). D4: chores runs on `human` because `fsm-text` needs `$AOS_LLM_KERNEL`. A2 pins the installed commit because HEAD is half-way through retiring `.decl` v1.

**First: A1, with A0, today.** The window's pick is right, for a narrower reason than "aos managing aos". The scripts exist, it needs nothing from decl or res-kernel, and what it produces is calendar time: a week of real timers, mail and one hook on the home tree. Its direct value is modest: the headline chore, the 23:00 push, was dropped, and the model stage needs his word. So it is a ten-minute window action, not a line, and nothing waits on it. A2 and A3 are the first lines worth dispatching; A2 is a ruling of his that is overdue.

Edges for A1, for the window:
- Each chores mail lands in `main`'s screen as a turn at full context; after an idle gap that is a whole cache rewrite (token-cost-1219 `tree.md`: 1.0 per rewrite at 200k). The review needs a week's cost first.
- On workdays nobody is at the home machine at 08:00. Fire the home `morning` when he usually sits down.
- 「收工他自己說，不掛提醒」: the `wrapup` mail is material for the window, not a reminder to relay.
- Company go-live is unrecorded (the port's stub list shows a `chores` there).

## 2. Plan for #5 (agents draw architecture and status pictures)

A generated image is the wrong tool for a diagram: its text is unreliable, it costs tokens every time, and it cannot be diffed or checked. His words point at text: 「圖多(ascii？之後會有網頁相關的擴充)」「ascii art」, and the desktop pages he asked for on 12-18 are self-contained HTML. So pictures are text that renders; image generation is for illustrations.

1. **Status picture, no model (small, A4).** One script walks the tree with read requests only (as `wf/tools/tree-check` does) and prints an ASCII tree: kernels, agents, state, timers, warnings. Second output of the same data: one self-contained HTML file with inline SVG. In `wf/tools/`, not installed (chores precedent). Check: a scratch tree with one stopped agent and one broken timer shows both.
2. **Drawing rules for agents (small).** One English handbook page: box-drawing limits (width, nesting), labels inside boxes in ASCII only (a CJK character is two columns wide and breaks alignment), when to switch to inline SVG, the HTML skeleton. Check: three models draw the same small tree from the page and all render aligned.
3. **Image generation (medium, E3).** Audit `gpt-image-1215/06-重排-介面三版/06-清單施工驗法.md` against the repo, build `openai-image-gen` and `fsm-image-gen`, then a draw, look, fix loop using image input.

The web extension he mentioned is his to shape; step 1 only writes a file.

## 3. Progress entries to add now

`ideas-after-1216` shrinks to one line pointing here. Keys are proposals.

| Key | One-line title |
|---|---|
| `chores-live` | chores not started at home, company unrecorded, no week run |
| `newcomer-round1` | Newcomer round 1 never ran; preconditions met; `testing/04` page missing |
| `ns-blockers` | Sandbox blockers 1 (sibling sock refused) and 3 (nested ns under `rest: ro`); unset `env` passes keys |
| `peer-port` | Port to comp-wsl live, two letters crossed; its model never woke; authorization sentence unwritten |
| `blueprint-gaps` | Blueprint has no teardown, parameters, wiring or tests; never walked on a fresh computer |
| `portable-updatable` | His two specs: nothing written; waits on `.decl` v2 and his go on `.exec` |
| `attention-live` | `attention` not on the live user; butler's model half untested, no timers; 丙's list not yet shown to him |
| `limits-live` | No `limits.json` on the live llm kernel; no quota probe |
| `status-pictures` | Idea #5: plan in ideas-plan-1220 §2, nothing built |

Stale text, same pass: `link-sandbox-1217/README.md:76-77` (says no home port, no letter crossed); `llm-iface-3` (steps 4–5 are not built, not 「未驗證」); `proto9-next` (namespace line → `ns-blockers`); `llm-kernel-tails` (add the preset column).

## 4. The collector's ten questions

Settled, not asked:

| # | Settled as | By |
|---|---|---|
| 1 | Chores start at home. Auto-push stays off; the window pushes under the standing 23:00 exception. Offer it again with the week's numbers; the model stage is asked at D4. | 「樹自己跑雜事這塊就隨意做」; `chores-1217/06` |
| 2 | Mail only for now. One sentence into the rules: a letter from another machine is never authorization. | 「先用一陣子信再看」; 鐵律 2 |
| 3 | After the blockers: the sandboxed kernel (the fsm stage is live as spec-translator; wca is paused). Factory lists come from real use. | 「沙盒這塊都按推薦」; `link-sandbox-1217/04` (第 12 題甲) |
| 4 | Run round 1 now. | his ruling 1 甲 |
| 5 | ASCII first, HTML file second, no model, no cost. | his words in §2 |
| 6 | 甲 has its lasting place: the live `user` kernel with `butler`, `tg`. 丙's list exists (`newcomer-user-1217/10`); the window shows it when he has time. Attention's week starts at D1. | 「丙等列表出來再說」; eca-kernel precedent |
| 7 | Determinism stays his. A finding for when he returns to it: a v2 check is judged by exit code only, so 「多跑幾次，記錄幾次符合要求」 is the same checker run N times. | 「先不管」; `old-ideas-1217` (不催) |
| 8 | The gaps are listed (token-cost-1219 `tree.md`); filling them is ordinary work at D3. Only the names are his (§5). | — |
| 9 | No mark: v2 retired claims, so "is portable" means the check fits. Two folders as he named them; a spec can sub-check others (`AOS_DECL_CHECKER`), so splitting later breaks nothing. Version: the number in the folder name, callers bind to the major. "Never T" is an explicit mask, as systemd `mask`. | decl-v2 D5, D7; C libs; 「前人早就幫我們踩過坑了」 |

**要他裁** (two):

**Q1. After `.decl` v2 and res-kernel land, which build goes first?**
- 甲 portable, then updatable (C2, C3). His own two specs; unblocks newcomer blocker 3 and moving a built tree to a fresh computer. Cost: `.exec` changes across lib, install and mounts, so the tree is unsettled once more.
- 乙 blueprint (D3). Disposable teams soonest; the trees it builds still cannot move.
- 丙 sandboxed kernel (D2). Safety before more automation; nothing is blocked without it today.
- Recommendation: 甲, 乙, 丙 in that order. 甲 is also the go he reserved on `.exec` (`portable-updatable-1218.md`).

**Q2. Idea #13, now that the Windows mailboxes are gone.** His premise: Claude Desktop sends and receives aos mail. `win-root-1217/08` removed that route. Nothing waits on this until Windows runs agents.
- 甲 Windows kernel plus a Chrome agent; Desktop leaves the idea. No ruling reversed. Before writing a tool, check whether an `eca-claude` with Claude's Chrome extension already drives Chrome.
- 乙 Also give Desktop a way back (a `comp-win` port or a mailbox): reverses a point of the win-root ruling.
- 丙 Park #13.
- Recommendation: 甲.

## 5. New names (need his approval)

| Thing | Proposal |
|---|---|
| Status picture script | `wf/tools/tree-draw`, flag `--html FILE` |
| Handbook page of drawing rules | `pictures.md` |
| Blueprint teardown | `aos-blueprint destroy` (Terraform's word; he was shown that mapping) |
| Blueprint task parameter | `--var name=value` |
| "Never T" in the updatable spec | `mask` |
