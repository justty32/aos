Part 2 of 2: History shows the hard-wired rules people actually ran into; the strongest still in the repo are the 300 s tool limit, the closed limit-table vocabulary, the failed message that stays in history, two send/queue orders "not settable yet", and env/log/namespace being fixed once a proc exists.

| id | date | who hit what (plain) | source file:line | user's words (verbatim) | still there today? (file:line) | how they got around it |
|---|---|---|---|---|---|---|
| H15 | 12-23 | tree-tidy: `aos-peer-setup` could not put a port under another kernel or give it another name (written in two places). | T/23/tree-tidy-1223/cases/01-peer-plan.md:71 | 「以後都不要寫死，就用預設」 | **Gone.** `--under`, `--name` (c4e6bedf4; P/tool/peer/peer-setup:17-19) | Built by hand, then the program was changed. |
| H16 | 12-23 | Moving the eca kernel: `aos-top` had its location written in, with no option. | T/23/review-1223/README.md:28 (R18); T/23/tree-tidy-1223/cases/03-llms-plan-b.md:33 | 「以後都不要寫死，就用預設」 | **Gone.** `--eca-kernel` / `AOS_TOP_ECA_KERNEL` and fixed link `kernel/srv/eca-kernel` (473130020, ca36d0f6f) | Program changed. The new role names are themselves a closed list: `ROLES` in P/lib/base/aos_srv.py (P/spec/proc/kernel/impl.md:42). |
| H17 | 12-23 | Putting words into an open screen failed after a fixed 30 s while the CLI was compacting (ops's round stopped). | T/23/eca-bg-1223/README.md:27,63 | 「三題都甲」 | **Gone.** Only idle time counts now (94476fa01). `--a2a-wait` already existed | Send again; then program changed. |
| H18 | 12-23/24 | In the morning the user could not open a screen on a busy agent: refused, and cancel started the next queued round within 0.2 s. | T/24/open-yield-1224/README.md:13-17 | 「人一開畫面agent就讓位」 | **Gone for Claude** (built 12-24, not yet in the live tree per T/24/open-yield-build-1224) | `agent ctl pause & agent ctl cancel; aos call X eca open -a` (loses the round). |
| H19 | 12-20 | Namespace lists: another proc's `.sock` was refused although the spec allowed it; under `rest: "ro"` no inner `--ns` could start. | T/20/ns-blockers-1220/README.md:9,15-16 | 「沙盒這塊都按推薦」(12-17) | **Gone** (ada71a8f8). Still refused: listing another proc's whole instance, and FIFOs (same page :11) [U: not re-checked against today's ns diff] | Program changed. |
| H20 | 12-19 | eca refused agy's own tools (run_command, write_file); agy then cancelled the whole round with an empty answer, and argon's report had to be dug out of agy's database. | T/19/think-1219/README.md:14 | none | **Gone.** Every tool is allowed once, P/lib/agent/eca/ecaagy.py:133-139 (d90f4b85c). Now the opposite is fixed: allow only, no setting | Recovered the text by hand; program changed. |
| H21 | 12-22 | Shut-in proc with no `env` in its list got the kernel's whole environment, keys included (fixed choice, not a refusal). | T/22/ns-env-1222 (day README row) | none | **Gone** (00637d34d): small default set, list `env` decides | Program changed. |

## Waiting for the user (progress files), of this kind

- `wf/progress/user-decide.json` `direction-1223`: questions 1, 2, 5, 6 (may an estimate block; may something measurable but unblockable run; what happens when the allowance runs out; attention as a cost). 「我必須多想想」. Code still has the fixed forms (H2).
- `wf/progress/later.json` `cost-types`, and `doing-spec.json` `resource-framework`: cost types and A–D wait for them, nothing implemented; bears on the closed readings (H2).
- `wf/progress/user-talk.json` `grow-prog-1223`: whether a grown agent may apply its own change (ruled "costs trust" in direction-1223, not built).
- `wf/progress/doing-code.json` `watchdog`: which services the watchdog minds waits for their word (a policy file, so not hard-wired).

## Not read

- `thinking/2026-11/**`: only a count of grep hits (691 for 寫死|訂死|改不了); it is the earlier prototype line, none opened.
- `thinking/2026-12/01`–`13`: only stray grep hits; line READMEs not read.
- Most 12-14 to 12-22 line READMEs: grep hits only. `work/` and `facts/` folders mostly skipped, except those cited.
- `thinking/quotes/**`: keyword grep only (寫死 訂死 拿掉 被擋 拒絕 不准 爛 and a few phrases); 「只能」「不能」 were not read hit by hit.
- `git log`: subject lines filtered by keywords; diffs not read except as cited.
- `wf/inbox/done/`: one grep, not read. `wf/progress/frozen.json`, `paused.json`: titles or grep only.
- `thinking/2026-12/23/aos-c1-1223/`: excluded.
