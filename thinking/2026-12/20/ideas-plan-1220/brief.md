Collector's brief for fable on the 13 ideas of `ideas-after-1216`: per idea his words, what exists, what is missing, and what only he can decide; facts only, no design.

← [README](README.md)

## 0. Frame

- Ask (12-20): 「點子清單那個可以派正規流程去規劃了。」 Entry `ideas-after-1216`, `wf/progress/later.json:31-53`.
- 「都挺好的，記下來吧」 (12-16 night) is only in commit `778262af6` and the entry title. Ideas 1–5 are main's proposals; 6–13 are his words.
- **Most of it is already planned.** 「十三條當天幾乎都規劃、裁完，沒動的只剩生圖那條」 (`thinking/2026-12/17/old-ideas-1217/README.md:7`). Six 12-17/18 folders cover 12 of 13 ideas. The work now: what is left, how leftovers depend on each other, in what order — not planning from scratch.
- His 12-16/17 words are not in the quotes archive (`quotes find` finds none); they live in the entry and the planning folders.

## 1. Daily chores by the tree (main's top pick)

- Words: no words of his on the idea itself. His 12-17 (company) words on how to do it: 「樹自己跑雜事這塊就隨意做，想做啥就做啥，你可以看看自己過去的行動軌跡，找到重複的東西，讓他去解決。」 (commit `8931cee6c`).
- Planned: `thinking/2026-12/17/chores-1217/` (01–08).
  - Alt decided, not him (`06-待裁題.md:13-18`): five model-free scripts, a `chores` agent (`human` template), timers `morning` 08:00, `wrapup` 16:30 (home 22:30), `scratch` 7 d.
  - **Auto-push was dropped**: 「不自動 push」 (`06:15`).
- Built: `8931cee6c`.
  - `wf/tools/{hand-in,tree-check,repo-check,push-main,scratch-sweep,aos-clean}`.
  - The timer commands are in `wf/workflows/dev-env/03-換機.md:17-29`.
- Live: home has no `chores`; all timer lists empty except the port's `peer-clock`. Company: the port's stub list shows a `chores` under `repo-aos` (`~/aos/run/kernel/procs/peer-comp-wsl/root/repo-aos/`); timers unknown. Go-live (`08-施工步驟.md:17`) not recorded anywhere.
- Push rule today: 「家機每晚 23:00、公司 17:00 下班前推一次」 (`wf/workflows/common/user.md:17`). Wrap-up rule: 「收工他自己說，不掛提醒」 (`user.md:80`).
- Related: butler `leave_set` (sail 5 min before he leaves) built `e4efa81f2`, live butler has no timers (`user-butler-1217/19-下班前出港.md:1`). Overlap: paused `idle-agent` (`18/idle-agent-1218/README.md:11-29`): one ~14 MB `timerproc` per agent; a kernel timer changes where chores' timers live, not what they do.
- Missing: home go-live; a model stage (needs his word, `06:38`); any real multi-day run. Size: small; model stage medium.

## 2. Two trees mailing each other

- Planned: `thinking/2026-12/17/link-sandbox-1217/`. All questions are decided (README:1).
  - Mail only, over the private git hub `aos-hub`.
  - The whole tree takes part: 「整棵樹吧，等以後樹多了再去限制」 (`08-裁決.md:9`).
  - The port node is `~/aos/peer/<machine>`; the `peer-clock` timer syncs every 30 min.
- Built:
  - `8cbdbda22` (spec `proto9/spec/other/peer/`, `proto9/tool/peer`), `82e4a10f4`, `49567c99d`, `07263aebf`.
  - Installed at `~/aos/home/lib/peer/`.
- **Docs stale**: README:76 「家機還沒架；真的兩台之間還沒過過一封信」, but `~/aos/peer/comp-wsl` exists here, its log has `received 1`/`sent 1` on 12-17 and a clean sync 12-20. No progress entry tracks the port.
- Not chosen: real file-level mounts ("掛載" in the idea), requests (tier 2) and file viewing (tier 3) (`08-裁決.md:64`).
- Open: cross-machine authorization rule text (`08-裁決.md:70`); the live port's model never really woke (README:77); shell wall depends on the CLI version (`15-上線.md:48`).
- Size: the docs catch-up is tiny; tiers 2 and 3 are large and unplanned.

## 3. Sandbox

- Words: 「只是未來還是要找時間做沙盒。」 (11-07, `thinking/2026-11/08/codex-sandbox/README.md:7`).
- Planned: `link-sandbox-1217/04,05`; 「沙盒這塊都按推薦」 (`08-裁決.md:39`). Order: fix 3 blockers → tool-only wca/fsm → a sandboxed kernel → eca last.
- Built: spec `proto9/spec/proc/ns/`, lib `proto9/lib/proc/ns/`; blocker 2 fixed `e1c1e3ec0` (12-20). **One sandboxed agent is live**: fsm `spec-translator` under bwrap + systemd-run, 128M, net off (`pgrep`; `ns.json` in `~/repo/aos-private/spec-translator/`).
- Open: blocker 1 (another proc's sock refused, `proto9/lib/proc/kernel/kernfd.py:16`, `04-沙盒-現況.md:48-54`) and blocker 3 (nested `--ns` under `rest: ro`, `04:66-70`); no progress entry tracks them. No factory-default lists (his 12-11 「再提供一些常用的namespace」, `04:76`).
- Edge: `env` unset passes the whole environment incl. keys (`04:72-81`); only fully hidden `fs` is a hard boundary (`05:20-29`). Overlap: `proto9-next` "namespace kernel". Size: medium.

## 4. A newcomer installs from zero

- Planned: `thinking/2026-12/17/newcomer-user-1217/`; 11 questions decided (`08-待裁題.md:7-35`): round 1 after promotion + reinstall, two fresh sonnets, records in `newcomer-run-<月日>/卡點.json`.
- Built: `c302526a5` (aos-boot mkdir), `d6d8d5694` (docs say factory llm is fake), handbook `2f5dbf1a5`.
- **Round 1 never ran**: no `newcomer-run-*`, no `wf/workflows/testing/04-新人從零走一遍.md`; preconditions look met (`c0df6195e`, reinstall `c2710b86d`).
- Blocker 3 unfixed: copying a factory source folder leaves a dangling `.exec` (`04-走哪幾站.md:35-47`) — the same question as #11. The 12-16 newcomer artifact is not linked in the repo. Size: small to run.

## 5. Agents draw architecture and status pictures

- Words: none of his (main's line, `later.json:39`). Near it: 「圖多(ascii？之後會有網頁相關的擴充)」 (`user-attention-1217/README.md:11`).
- **The only idea never planned** (`old-ideas-1217/README.md:7`).
- Exists: image gen works via the proxy, Responses path only, `size`/`quality` ignored (`thinking/2026-12/15/gpt-image-1215/README.md`); spec `llm/image-gen.md`, `agent/image/image-gen.md` (`7e254cac3`); image input built (`e6f4c0850`, `fd355c5a8`).
- Missing: `openai-image-gen` is in the spec (`proto9/spec/llm/impl.md:19`) but not in `proto9/lib/llm/`; no `fsm-image-gen`; steps 4–5 「未驗證」 (`doing-llm.json:22`); nothing draws a diagram or status page.
- Edge: low quality hurts text in diagrams; images lost on `ext rm image`. Size: medium.

## 6. User-related things

- Words: 「添加關於使用者相關的東西。」 (12-16, `later.json:40`). He picked 甲 (user node) and 丙 (long-lived place): 「丙等列表出來再說，甲先做小實驗」 (`newcomer-user-1217/08-待裁題.md:46`).
- Built/live: user is a kernel with `butler`, `tg`; `proto9/lib/agent/attention/`, `butler/` installed (`65ca9fbef`, `e4efa81f2`); the `me` wrapper.
- Open: `attention` not on the live user; "go live, run a week" waits (`user-attention-1217/13-步驟與驗法.md:25-26`); butler's model half untested (`user-butler-1217/README.md:17`); 丙's place and name undecided (`11-小實驗結果.md:97`); move to Windows waits on Windows agents (`user-decide.json:19-22`).

## 7. Special costs and special kernels

- Words: 「…一些特殊成本，包括token額度，人類可理解性/專注力，確定性等，然後去做一些特殊的kernel。」 (`later.json:40`).
- Decided: `cost-kernel-1216/04`, `cost-decl-1216/README.md:88-93`, `cost-llm-1217/09,12,19`; attention/comprehensibility go to #6 (`09-裁決.md:24`); 「確定性先放著，這塊我要多想想...這可能是個更加遠大的計畫，先不管。」 (`09-裁決.md:9`).
- Built: `aos cost` (`39bb97906`); limit table and buttons (`aa4844be6`…`25acec573`); `lib/base/aoslimit.py` (`99b7a4300`) not installed yet (`next-reinstall`, `doing-code.json:57`).
- Missing: no `limits.json` in live `llm-proxy/llm/`; no subscription-quota probe; determinism unplanned (12-17 he restarted it: 「確定性的測算就是多跑幾次，記錄幾次符合要求」, `user-talk.json` `old-ideas-1217`). Overlap: old "aos htop" (`old-ideas-1217/02-十一月.md:19`).

## 8–9. Different LLMs; LLM presets

- Words: 「然後還有使用不同的llm。還有弄一些llm preset。」 (`later.json:40`).
- Live at home: `llm-proxy` is agent + llm kernel (`~/aos/run/kernel/procs/llm-proxy/meta.json`), models sol/astra/luna, presets `chore`/`work`/`review`/`see`; preset lists `5e6a16dcb`.
- Open: company `llm-setup` and three fsm llm lines (`user-do.json` `llm-proxy-shape`); preset description column 「規範有，程式還沒有」 (`llm-carry-1218/01-做了什麼.md:64`); `llm-kernel-tails` waits for reinstall. Size: small; mostly done.

## 10. Quick tree templates (now "blueprint")

- Words: 「弄一些能快速建樹的範本，並且是用腳本配lib的方式。」 (`later.json:44`).
- Decided (`template-portable-1217/07-待裁.md:11-36`): builds running trees, python, not installed, named `blueprint`. Built `6543ca9b4`, `314a5e4e9`, `ca92d7341` (`proto9/tool/blueprint/`, `proto9/blueprints/example/`).
- Missing: no teardown, no task parameters (`thinking/2026-12/19/token-cost-1219/tree.md:60-65`, names proposed); no read-back of the company tree, never walked on a fresh computer (`06-形式位置先後.md:50-60`); no progress entry.

## 11–12. Portable and updatable specs

- Words: 「添加portable這個規範。」 (12-16); 「要做updatable規範，跟portable類似。」 (12-17, `template-portable-1217/05-updatable.md:11`).
- Decided: claim-type, `proc/portable/`, `proc/updatable/` (`07-待裁.md:14-17`); 12-18 rpath-like `$AOS_HOME` and Debian conffile three-way: 「這的確是很正確的方式，前人早就幫我們踩過坑了。」 (`18/portable-updatable-1218.md:58`); 12-19 「portable就只標記一下就行，但可以做另一版標記」 (`19/think-1219/README.md:25`), 「過期這塊不管」 (`he-1219.md:9`).
- Built: nothing; no spec text.
- Open: the portable mark under the new `.decl` (`decl-require-1220/brief-2.md:14`; that prototype waits for him); one interface or several (`portable-updatable-1218.md:85`); zlib-style handshake (`:54,60`); where the "original copy" lives (`:66`); "removed default" (T deleted, new version re-adds it, he means never T, `he-1219.md:32`). Size: medium, gated on `.decl`.

## 13. Windows kernel with a Chrome-driving agent

- Words: 「我在windows開一個aos kernel，然後讓他幫忙操控chrome？我還有claude desktop可以用(他有接aos mcp，可以收信寄信)」 (12-17, `later.json:47`); order 「等experiment轉正後，再來把aos-comp-wsl內的東西弄好」 (`:48`).
- Decided (`win-root-1217/08-裁決.md`): Windows root is a kernel he starts/stops; **Windows mailboxes deleted**, so Desktop has no route into aos (`03-接上港口.md:26`) — conflicts with his premise; no port for `comp-win`.
- Blocked: Windows runs no agents — 「好吧，那只能等下週了。」 (`user-decide.json` `user-to-win`). No Chrome tool or design anywhere. Size: large, unplanned.

## Dependencies (as the files state them)

- #4 depends on #11: newcomer blocker 3 is the portability of source folders.
- #11/#12 depend on `decl-require-1220` and on blueprint use (#10): 「藍圖用過之後」 (`template-portable-1217/06`).
- #13 and #6 (user to Windows) depend on Windows running agents.
- #3's eca stage depends on per-host network rules. Today net is all-off only, so eca cannot be sandboxed yet.
- #5 depends on llm-iface steps 4–5 (`doing-llm.json:22`).
- #7's live limits, #1's timers on the next reinstall, and #8's tails depend on the window doing `next-reinstall`.
- #1 overlaps with `idle-agent` (timer hosting) and with the butler's `leave_set`.

## Questions only he can decide (listed, not decided)

1. #1: Is auto-push really dropped, which alt decided and he never did? Set chores up on the home live tree (22:30)? A model stage?
2. #2: Are real file mounts still wanted, or is mail enough? Tiers 2 and 3 (requests, file viewing)?
3. #3: What comes after the blockers, wca or a sandboxed kernel? Default lists?
4. #4: Run round 1 now that its preconditions are met?
5. #5: Images, ASCII or a web page for status? Which model, at what cost?
6. #6: Where 丙 lives and its name. When attention's week starts.
7. #7: Determinism: still parked, or is his 12-17 thread the start?
8. #10: Teardown and task parameters for blueprints (the proposed names).
9. #11/12: The portable mark's fate under the new `.decl`; one interface or several; the version handshake.
10. #13: Still wanted, now that the Windows mailboxes are gone? Is Desktop meant to get a route back?
