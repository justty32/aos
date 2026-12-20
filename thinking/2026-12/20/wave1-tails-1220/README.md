線 wave1-tails-1220 收 decl 第 1 波留下的五個尾巴：timer fixture 的競態、重複的 kinds 表、aos-eca-usage 的兩行錯誤、eca 散文兩處都修了；fit 全表的時間量過，沒有便宜的改法，設計提案留在本檔。

# wave1-tails-1220

← [12-20](../README.md)｜來源 [decl-agentext-1220](../decl-agentext-1220/README.md)、[decl-eca-1220](../decl-eca-1220/README.md)

opus 帶隊，sonnet 四隻做，opus 看過、改了幾處、跑測試。

## 做了什麼

1. **`tree-agent-timer.sh` 競態**：真正的原因是 restart。agent 一開始停就先拿掉 `.sock`，kernel 要等收回行程才把狀態改成 stopped（kernlib.py `watch`）；在那之前 `kernel start` 被拒（kerncalls.py `c_start`），舊寫法丟掉輸出和碼，新 agent 沒起來，後面 4 條 need 一起不過。改成 `waitfor 10 … kernel start`（被拒就再試），起來後再等 `agent timer ls` 答 0（timer proc 說 ready 才答；它的警告在 ready 前送，所以 `at_warn` 也到了）；第一次起也等 `timer ls`。need 一條沒動。
2. **`kinds-agentext-eca.tsv`**：20 列和 kinds-eca.tsv 的相同（只差檔頭），從沒交過，刪了；fit/README 的那列也拿掉。fit 仍是 1363 過。
3. **`aos-eca-usage` 的錯誤**：argparse 換成共用的 `L.AP`（拋 UsageError，不自己印），用法錯一律一行 `error: `、stdout 空、碼 2；`-h`、`--help` 照印說明、碼 0。測試加在 base-fixes（不用起 eca）：沒 X、`-t abc`、`-t 0`、`-t -1`、不認得的旗標、多一個字，各驗碼、一行、`error: ` 開頭、stdout 空。
4. **散文**：readme.md:7、as-eca.md:21 改成「第一個字是 `eca`」（`eca-kernel`、`eca-usage` 不是 eca 的字）；kernel/main.md 同樣改成 `K eca-kernel <word>`（那頁也回到 8 KB 內）。eca-usage.md:26 與 eca-a2a/events.md 其實不矛盾：26 行是「沒在跑一輪」的前提，寫得像陳述。碼：`X/eca/busy` 只有 eca-a2a 的 hook 寫（ecaa2a.py `mark_busy`，UserPromptSubmit 放、Stop/StopFailure/Interrupt/SessionStart 拿），eca-usage 只在 peek 的 `a2a: on` 時讀它（eca-usage:58-60），沒 eca-a2a 靠畫面上的 "esc to interrupt"。26 行改成照這樣說。碼本身一致（散文說「帶」、碼看 `a2a: on`，關掉時 hook 也不寫，結果一樣）。

## fit 全表的時間（第 5 項）

量法：暫存複本、`-P 8`、每格加計時（1204 格）。

| 項 | 值 |
|---|---|
| 牆鐘 | 57 s（boot+build 8 s，格子約 49 s） |
| 格子 CPU 合計 | 447 s，平均 0.37 s，最長 5.9 s |
| 整次 CPU | 約 590 s（user＋sys），16 核的下限約 37 s |
| 最貴的 spec | agent 每格 2.66 s、共 114 s（26%）；agent/mail 48 s、llm/kernel 37 s、proc 31 s、attention 29 s |
| eca 四隻 | 每隻 15.5–16.1 s，跟 agent-kernel、agent-goal 一樣，不特別慢 |

- 不是尾巴拖住，是 CPU 吃滿（每格都是 python 的 `aos req`、`aos-decl-check`）；最長優先排序沒得省。
- `-P 16` 安靜時約 41–45 s（`-P 8` 55–57 s），但機器一直被別線壓在 load 8–28，量不出可信的差；CPU 總量不隨 -P 變，忙時沒用，還可能讓有時限的 require 變脆。所以沒改 fit.sh。三份 fit 同時跑各 128 s，也說明是 CPU 綁住。
- **提案（要改設計）**：省的只能是起行程的次數。agent 這族 40 條 require 在 43 個物件上各跑一遍，每條一支 python。做法候選：`aos-decl-check` 一個行程一次查同一物件的好幾個 spec，或在它裡面批次跑 require；沒做原型，估省 12 s。探針跨格快取不安全（物件會變）。

## 驗了什麼

- 暫存複本（HEAD b665956bb＋本線 9 檔）`proto9/test/run`：1732 過 0 不過（base-fixes 41、fit 1363、fit-test 176）。
- 壓力：同一複本三份 fit 同時跑（load 25），agent-timer 15 條三份都過。
- end-check：本線的檔沒有不過的。

## 留給窗口

- 第 5 項的設計提案要不要做，要他說。

## 檔

| 檔 | 是什麼 |
|---|---|
| [README.md](README.md) | 本檔 |
