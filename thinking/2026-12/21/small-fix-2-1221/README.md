新人第四輪卡點 K18～K21 修掉（K22 系統提示沒空間、留在手冊），llm 呼叫拒收沒有 "text" 的 history 訊息，spec-zh 的預設路徑兩台都能用。

# small-fix-2-1221：新人第四輪卡點與小修

← [12-21](../README.md)｜卡點出處 [newcomer-r4-1221](../newcomer-r4-1221/README.md)

依據：他 12-21 同意（alt 轉派：新人第四輪卡點與小修）；線 small-fix-2-1221。

## 做了什麼

| 項 | 改哪 | 怎麼改 |
|---|---|---|
| K18 | `proto9/install/docs/03-update-and-faq.md`「換版」 | 補 `tool_installed` 與跑 `wf/tools/waiting-reinstall` 兩句挪到段尾「開發者附註」；使用者那段只留換版本身。 |
| K19 | `proto9/lib/base/cmd/aoshelpobj.py` | `aos help X` 的 X 不在、又不含 `/` 時，那行錯誤接一句：agent、kernel、mail 這類字要放在根後面，`aos help <root> agent mail`。返回碼仍是 2；含 `/` 的照舊。 |
| K20 | `proto9/install/docs/01-tree-and-run.md`「起停」 | 加一行 `aos req ~/aos/run/root kernel ls -l`。 |
| K21 | `wf/workflows/testing/04-新人從零走一遍.md` 第 5 步 | 先 `capture-pane` 看在哪頁；配色、安全說明按 Enter，到「Trust this folder?」才 Down、Enter。 |
| K22 | 沒改 | `proto9/install/system.md` 已 199 words（sys-trim-1221 的上限 200），補不下 `DONE:` 那句，習慣留在手冊 `mail.md`。 |
| llm 沒 text | `proto9/lib/llm/oailib.py`、`oaicli.py`、`kernel/llmkpart.py`；規範 `proto9/spec/llm/main.md` | history 裡有訊息沒有字串 `"text"`（例如寫成 `"content"`）就整個不送、返回碼 2，stdout 說第幾則（從 1 數）。直接的 llm（openai-text、openai-image、openai-image-gen）在 `oaicli.start` 擋，llm kernel 在 `call` 擋（不進帳本）。空字串照收。規範「stdin」加一條。 |
| spec-zh 路徑 | `wf/tools/spec_zh_call.py`、`wf/tools/spec-zh` 說明行 | 不再寫死 `/home/lorkhan`：活樹根取 `~/aos/run/root`（有 `kernel/` 時）否則 `~/aos/run`；proxy 預設根下 `llm-proxy`；`--from` 先 `SPEC_ZH_FROM`、再 `AOS_AGENT_SELF`、再根下 `repo-aos` 的 `main`。兩個環境變數照舊優先。沒跑 sync。 |

測試：`proto9/test/base/stub-view.sh` 加 `help-missing-root`；`proto9/test/misc/p-llm.sh` 加 openai-text 與 kernel 各一格（`{"role": "user", "content": "hi"}` 退 2、說 `has no "text"`）。

## 怎麼驗

- scratch 兩套整套 `proto9/test/run`：base（HEAD）2880 過 18 不過；new（疊本線 9 檔）2880 過 21 不過。只在 new 不過的：imagegen 兩格（只帶圖、沒 text 的 assistant 訊息被擋，是真錯），其餘是 fit 的 2000 ms 逾時（重跑就過）。
- 修法：沒字串 `text`、又沒有非空 `media` 或 `calls` 的才擋（image-gen.md「With images, text may be empty」），規範那條跟著改。
- 修後第三套 new2：audit-misc 262 過 0 不過（imagegen 兩格、`llm/kernel-textless`、`llm/direct-good` 都過）；stub-view 11 過（`help-missing-root`）；fit 那次因登入逾時中斷、又在負載下，52 格不過，看過 llm-kernel 那格是 `timeout 2000ms`，沒再重跑。
- 收尾：三套都收了、夾手刪（scratch down 只因活樹短行程結束退 1）。活樹長駐行程比開工少了 `guanyu/control_sender/fsm-text` 的 agent-src 與 timerproc 兩支，不是本線碰的。

## 隊員

- sol5：K18～K21 文件與 K19 的提示與測試。任務書 [brief-sol5.md](brief-sol5.md)。沒多改；testing/04 改後超過 8 KB，帶隊的把第 5 步壓成一行（8192 bytes）。
- sol7：llm 擋沒 text、規範、測試、spec-zh 路徑。任務書 [brief-sol7.md](brief-sol7.md)。多改三處已改回：`llmkpart.py` 一行註解、`spec-zh` 兩行輸出（adopt 的 no such file、check 的 ok／FAILED 次序）。
- sonnet：只跑 scratch 與測試。

## 等換版

K19 與 llm 擋沒 text 要換版後活樹才有；文件與 spec-zh 不用。
