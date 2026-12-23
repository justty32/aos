Argon's independent first draft (stage 2) on whether me and hu can merge: model, candidates, edge cases, naming, and questions for the user.

# draft-argon

## Q1. What each command really is

Both target one node (`$AOS_AGENT_SELF` or `-x <root>`), not all agents. `hu` (`proto9/lib/llm/hu`, 12-09) drives `human-llm` (`proto9/lib/llm/human-llm`, quotes 125, 303-307): a person as one agent's LLM -- answering/cancelling `X/human-desk/` rounds, toggling `ack|park`, listing unread mail, setting `user-state.json`. `me` (`proto9/lib/agent/attention/me`, `bin/aos-me`, 12-17) is the daily front on that node (`proto9/spec/agent/attention/impl.md:41-54`; quote 724): budgeted batches across `attention ask`, mail, parked rounds (`attention_fwd.py:164,193`), localized answer/drop/defer, `afk`/`back`, `leave`, confirm-wrapped `mail send`, `agent` passthrough. They are two layers of one human node, not unrelated models: `me`+`attention` covers `hu` except bare non-attention nodes and `--mode`.

Gaps missed in `pack.md` or broken in `proto9`:
- `attention_user.py:173-193` exits `0` when `deliver()` fails (rounds/letters); `pack.md` #1 blames only `AT/me:72-75`, missing that `meweb:279` also reports `ok: true`.
- `AT/me:78-81` skips `userstate.main`, dropping `--by` and `isdir(root)` (`hu:49` has them).
- `userstate.py` and `human-desk` lack `aos req` writes (Q3.6); `AT/me` has Windows path/exec bugs (Q3.5).

## Q2. Can they merge? Four candidates

| Case | (a) One model (`me`+`attention`) | (b) One front (`me`), 2 backends | (c) Two, aligned | (d) As is |
|---|---|---|---|---|
| 1. Wait | `me ls` | `me ls` (batch or desk+mail) | `me`/`hu ls` | `me ls`/`hu wait` |
| 2. Answer | `me answer u1 yes` | `me answer <u1\|m1> yes` | `me`/`hu answer` | `me`/`hu answer` |
| 3. Refuse | `me drop u1 [why]` | `me drop <u1\|m1> [why]` | `me`/`hu drop` | `me drop`/`hu cancel` |
| 4. Away/back | `me afk` / `me back` | `me afk` / `me back` | `me`/`hu afk\|back` | `me`/`hu afk\|back` |
| 5. Node `N` | `me -x N ...` (needs `attention`) | `me -x N ls\|answer\|drop\|mode` | `me`/`hu -x N` | `me`/`hu -x N` |

- **(a) One model (`me` absorbs `hu`; `attention` is sole desk):** `park` requires `attention`; bare `src/human` is `ack`-only. Loses zero-ext `park` and raw `wait` (`attention ls -j`). Breaks: `hu`, `p-human.sh`, bare parked nodes, zsh alias. Spec: drop `hu` (`spec/llm/impl.md:65`), note mode (`attention/impl.md`). Cost: ~220 lines, 5 files (-51 `hu`, ~90 fixes, ~130 tests).
- **(b) One front (`aos-me`), two backends:** Target `$AOS_AGENT_SELF` or `-x N` (no `X=`). Uses `attention` when carried; else parked rounds + unread mail (replaces `AT/me:54-56` butler-only fallback) and Python desk code for `m*` answer/drop. Adds `mode ack|park` (keeps `--desk`, fixes `hu:48`); retires `hu`. Breaks: `hu` callers (`p-human.sh`, zsh alias); non-attention `me ls` output. Spec: `spec/llm/impl.md:65` -> `aos-me`; `attention/impl.md:41-54` adds fallback + `mode`. Cost: ~320 lines, 7 files (-51 `hu`, ~100 desk+`me`, ~90 fixes, ~130 tests).
- **(c) Keep two, align & fix:** Port `hu` to Python, default `$AOS_AGENT_SELF`, align `ls`/`drop`/`afk`, fix pack bugs. Breaks: `hu wait`/`cancel` unless aliased. Spec: both `impl.md`. Cost: ~280 lines, 6 files -- nearly (b)'s cost with two writers left.
- **(d) Keep as is:** Fix silent failures only. Breaks: none now; keeps `hu ls` confusion (`pack.md:73`), Windows breakage, dual-writer races. Spec: none. Cost: ~60 lines, 3 files.

**Rec: (b).** He uses `me` 35x vs `hu` 8x (`pack.md:73`), `hu` is uninstalled POSIX sh, and (b) avoids forcing `attention` onto every `src/human` node.

## Q3. Edge cases

1. **Same round via `me` and `hu`:** Both write `human-desk/answer/<key>` + `ctl retry` (last wins; failed retry hidden by `attention_user.py:178`, `AT/me:72-75`). `hu cancel` sweeps as `answered` after 10 s (`attention_fwd.py:274-277`); `me drop` cancels only `ids[0]` (`attention_host.py:72-73`), stranding `m2+`; `hu cancel` drops `<key>.json` for one id (`hu:44-45`); re-answering ended `talk` (`attention_user.py:122`) silently fails; pre-attention rounds never queue (`attention_plug.py:26-40`). Fix: retire `hu`, non-zero exit on failed `deliver()`, cancel all `ids` + clean `pending/`, block retry-correction on ended `talk`, import parked rounds on `attention_open`.
2. **`afk` desync:** `me:79`, `hu:49`, `meweb:267` share `<node>/user-state.json` (`userstate.py`), keeping one node synced. Bugs: `me` drops `--by`/`isdir`; state is per-node so other human nodes stay unchanged.
3. **Multiple human nodes:** Today `user` (`park`+`attention`) + two `ack` nodes (`pack.md:72-74`). `-x <root>` reaches any node; if several `park`, poll each or forward into `user`'s `attention`.
4. **`meweb` and Telegram:** `meweb:183-282` calls `attention` (`--via web`, `--once`), `userstate.write`, `leave_set`; Telegram (`pack.md:75`) uses mailbox + butler. Neither calls `me`/`hu`; fixing `attention_user.py` exit codes fixes `meweb`.
5. **Windows:** `hu` is POSIX `/bin/sh` (`realpath`, `sed`, `tr`), dead natively. Python `aos-me` works after fixing `startswith('/')` (`AT/me:121`, `userstate.py:55`, `meweb:47`, `attention_fwd.py:23,207`) and replacing `spawnv`/`execv` (`AT/me:56,145`) with `subprocess.run`. Disk writes still fail across remote/WSL boundaries.
6. **AI-first underneath (quotes 125, 724, 755, 770; `user.md`):** `attention` already has `aos req` (`next/get/ls/answer/drop/later/status/listen`). Missing: `aos req` writes for `user-state.json` and `human-desk/`, blocking AI stand-ins and remote fronts. Keep core `agent` clean; put both in a small `user`/`human` ext (for `spec/user/`), with `aos-me`, `meweb`, Telegram, and AI stand-ins on top.

## Q4. Naming

Rulings (`pack.md:57-59`): `me` over `my`/changing `hu` (12-17), `aos-` in `bin/` (12-18).
- **Name:** (i) keep `bin/aos-me` (`me`) -- fits rulings, butler texts, habits; (ii) `bin/aos-user` -- fits `spec/user/` and multi-node use, breaks habits.
- **Old `hu`:** (i) delete `lib/llm/hu`, update `p-human.sh`/docs/zshrc; (ii) forwarding stub for one cycle.
- **Word:** `mode ack|park` on `me` needs approval.

## Q5. Questions only he can rule

1. **Merge choice:**
   - (a) One front `aos-me` over `attention` + bare `human-llm` fallback; retire `hu` (Q2b). **Rec:** one command, `attention` optional, unblocks Windows.
   - (b) One model: `park` needs `attention`, drop bare desk CLI (Q2a). Simpler; bare `src/human` loses `park`.
   - (c) Keep both, align and fix (Q2c). No migration; dual maintenance.
2. **Name, `mode`, and `hu` (if merged):**
   - (a) Keep `aos-me` (`me`), add `mode ack|park`, delete `lib/llm/hu`. **Rec:** matches rulings, removes dead sh.
   - (b) Keep `aos-me`, drop `mode` (`me llm set`), delete `hu`. No added word; clunkier toggle.
   - (c) Keep `aos-me` + `mode`, keep `hu` briefly as stub. Softer shift; later cleanup.
3. **`aos req` for `user-state` and `human-desk`:**
   - (a) Merge CLI over existing files now; defer verbs to `spec/user/` (quotes 724, 755). **Rec:** no throwaway verbs; remote/Windows writes wait.
   - (b) Add tiny `human` ext with `aos req` now so `me`, `meweb`, Windows, AI stand-ins avoid disk writes. Clean boundary now; new verb names.
   - (c) Fold `user-state` into `attention` only (with 1b). Smallest API; drops non-attention `user-state` (`main-user.md:65`).
4. **Confirm-text on parked-round answers (`attention_user.py:107-118`):**
   - (a) Keep unwrapped (drop-in LLM, quote 125). **Rec:** human/AI LLMs stay interchangeable.
   - (b) Wrap with `butlerwrap` like letters. Uniform guardrail; noisier for callers.
   - (c) Configurable. Flexible; extra knob.

*Unverified (`pack.md` only): quote files, `p-human.sh`, `aos-private/tg`, `17/user-attention-1217/09-舊路怎麼搬.md`, `17/newcomer-user-1217/11-小實驗結果.md`, live tree, zsh history.*
