線 fix-mismatch-1220 把 decl 各線查到的實作不合規範的地方改成合規範（bin 別名、X/state、-b、stat、mail show、--from 空白、深 stdin、scratch down），llm 介面加唯讀的 help、tooldef 搬進自己的夾；hold/go 的 `-` 與 eca kernel 兩個怪處照規範本來就對，沒改。

# fix-mismatch-1220：實作對齊規範

← [12-20](../README.md)｜來源：decl-base、decl-proc、decl-cmd、decl-agent、decl-llm、llm-edge、eca-slot 各線 README 的「實作不合」

opus 帶隊，四隻 sonnet 寫碼，opus 審、測、交。

## 改了什麼

| # | 來源 | 改了什麼 | 測試 |
|---|---|---|---|
| 1 | decl-base | `install-bin` 不再裝八個沒 `aos-` 的舊名字（活樹唯讀查過只用 `bin/aos`、`aos-*`）；安裝說明兩頁跟上 | `base-fixes` bin-names |
| 2 | decl-proc | `proclib.run()`：`up()` 後若子類沒設，寫 `X/state` 為 `running`（webchat 等自己在 `up()` 裡設的不動） | `base-fixes` state-* |
| 3 | decl-proc | `prochook`：`-b` 只准 `before_` 事件，別的退 1，字樣照 agent 的 | `base-fixes` after-b-*、before-b-* |
| 4 | decl-cmd | `aos stat` 不給路徑＝cwd（`aosops._plan` 把 `.` 也交給 stat） | `base-fixes` stat-nopath-* |
| 5 | decl-agent | `mail show` 先印信的鍵（id、from…），`n:`、`dir:` 放在信的鍵之後、本文之前 | `mail` show-letter-keys-first |
| 6 | decl-llm | `llm call --from "a b"` 退 2、不記帳（`llmkconf.parse`）；hold 等按鈕本來就擋 | `llm-from` from-blank-*、hold-blank-from |
| 7 | decl-llm | hold/go 沒 `--from`：`hold.json` 本來就記 `-`；畫面上的 `unknown (no --from)` 是 llm/kernel/impl/main.md「Who pressed」定的，沒改，只加測試釘住 | `llm-from` hold-who-dash、go-who-dash |
| 8 | llm-edge | `llmkpart` 呼叫者 stdin 太深的 `RecursionError` 改成壞呼叫（退 2、不記帳）；帳本讀行兩處同樣接住 | `llm-from` deep-stdin-* |
| 9 | eca-slot | 沒改：`--nowait` 被拒留帳本一行（impl/main.md「The ledger」：沒給名額的離開也一行，`sec` null）、`used 2, max 1`（main-detail.md 的例子 `used 6, max 5` 就是把新來的算進去）都照規範 | 原有 `eca-kernel-line` |
| 10 | 兩條線回報 | `wf/tools/scratch_env.py`：`down` 只算真的在 env 裡跑的行程（cwd／exe／argv[0] 或腳本在 env 下、bwrap/tmux 任一參數、或 `AOS_HOME` 在 env 下），不算自己與祖先殼，候選再等 1.5 s 還在才算 | 手動重現與反證（見下） |
| 11 | decl-llm 問題 1 | llm 介面加 `help` 字（llm/main.md `## help`），出貨的 llm 都實作；tooldef.md 搬成 `llm/tooldef/readme.md`，連結跟上 | 新 harness `llm-help` |
| 12 | end-check | `proto9/test/fit/README.md` 檔表列出各線的 `tree-*.sh`、`kinds-*.tsv` | end-check |

## 怎麼驗的

- 只疊本線檔的暫存 home（HEAD＋`--overlay` 本線檔，從複本裡的 `proto9/test/run` 跑，不吃兩條平行線未交的 fit 檔）：929 過 0 不過；新案例在沒改的碼上會不過（base-fixes 9、llm-from 6、mail 1）。
- scratch：舊碼重現兩種被拒（自己的殼帶 env 路徑、env 裡一閃即逝的行程），新碼都 ok；env 裡真的長跑的行程仍會擋下、不刪。
- end-check：本線檔沒問題。proto9/tool 三份 README 因改了 tooldef 連結被量到原本就超過 4 KB，照規矩拆成 README＋docs/，逐行比對沒掉內容。

## Commit

c76441d33（base、proc、cmd）、0a625e064（mail、llm kernel）、a82e32913（scratch）、51378f7cf（llm help、tooldef 搬夾、harness 登記）、本 commit（fit/README 檔表、本頁、next-reinstall）。

## 留著的

- 換版時：活樹沒有用舊 `bin/` 名字的實例（唯讀查過，只有對話紀錄裡提過）；換完不必另看。
- `llm/impl.md` 列了 `openai-image-gen`，但 `lib/llm/` 沒有這支（原本就這樣，沒動）。
- `fit/README.md` 的檔表列到 12-20 這時存在的檔（含 decl-agentext-1220、decl-eca-1220 未交的）；之後的線加 builder 時要不要同時加一列，看窗口怎麼派。
- 中文規範頁（llm/main、llm/readme、llm/impl、llm/tooldef）沒產，照規矩等要時 `spec-zh sync`。
