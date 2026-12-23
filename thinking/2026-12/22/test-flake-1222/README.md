test-flake-1222：fit 在機器忙時誤報 2000 ms 逾時，改成逾時的格在整批跑完後單獨重跑一次，單跑合了就算過、另列 SLOW，單跑還是不合才報 FAIL；規範的 2000 ms 不動

# test-flake-1222：測試在忙時不誤報

← [12-22](../README.md)

他 12-22 在 alt 畫面選「測試在忙時不誤報」，「都走正規調查與實作流程」。

## 調查（量到的）

- 今天各線的整套測試，`fit` 每次 21～65 格不過，全部是 `timeout 2000ms`（cost-step3 的 base、base2、new 與 fulltest 的 B、H 五份 log，不過的每一格都有逾時行）。
- 不是機器上別人的事：在幾乎沒人用的時候（開跑前 load 0.56）單跑 `fit`，2279 格裡 22 格逾時；跑的過程 load 自己升到 12，CPU 592%，user 1856 s、system 710 s（約 28%）。
- 慢的是 agent 規範的幾條 require：`source.json` 第 1 條、`hook.json` 第 0 條（裡面再跑一次整份 proc/hook 的 decl-check）、`ctl.json` 第 4 條、`detail.json` 第 1 條。單格單跑時 0.85～1.2 s；同時跑 8 格 agent 的時候超過 2 s。
- Python 起動不是主因：10 次 `aos req … agent status` 共 0.3 s。時間花在一條 require 裡串的 7～10 個 aos 請求（每個要經 kernel、agent 回話）與巢狀的 decl-check。
- `fit` 照規範夾排格子，同一個規範的 53 格連著，`xargs -P 8` 一次就把 8 格 agent 的重格同時丟出去。

## 選項

| 做法 | 好處 | 壞處 |
|---|---|---|
| 逾時的格整批跑完後單獨重跑一次，另列 SLOW（Chromium test launcher、Bazel flaky attempts 的做法） | 2000 ms 照字面量；`exit N` 的失敗不重跑，真的壞的照報；單跑還逾時就是真的太慢 | 多花重跑的時間；機器被別人壓滿時單跑仍可能逾時 |
| 降低 `-P` | 一行 | 安靜時也變慢；別人的負載照樣誤報 |
| 測試專用的時間倍數環境變數 | 不重跑 | 單跑要 3 s 的檢查也會被放過，等於換了規範的意思 |
| 讓檢查變便宜 | 根治 | 改的是 spec 的 decl 檔，不是測試框架，歸寫規範的線 |

選第一個：規範的 2000 ms 不動，改在 `fitlib.sh` 的 `fit_cells`。

量的時候多找到一件事：逾時也會讓該報的錯被藏起來。某些「不該合」的格（如 `cost/concept/comparable` 對 `cost-money`：不忙時它是合的，表上卻寫不該合，是 HEAD 真的不一致）在忙時 `type.json` 第 0 條逾時，變成「不合」而被算過。所以重跑也涵蓋這個方向。

## 做了什麼

- `proto9/test/fit/fitlib.sh` 的 `fit_cells`：整批（`-P 8`）跑完後，結果靠逾時決定的格單獨再跑一次，用單跑的結果判：
  - 該合的格：沒合、報告裡有 `timeout` 行。
  - 不該合的格：沒合，而且每一條 `fail` 行都是 `timeout`（不合只因逾時）。
  - `exit N` 的失敗不重跑；判對印 `PASS` 加縮排的 `slow:` 行，判錯印 `FAIL` 並附兩份報告與重跑開始時的 1 分鐘 load；最後一行 `SLOW fit: N of M cells …`。
  - 只在 `-P` 大於 1 時做（`fit-test` 本來就一格一格跑，不動）。
- `proto9/test/run`：除了 `FAIL` 行也印 `SLOW ` 開頭的行（一行改動）。
- `proto9/test/fit/README.md`、`fit.sh` 檔頭、`proto9/test/README.md` 的輸出約定跟著寫。
- 規範 `base/decl.md` 的 2000 ms、`decl-check` 都沒動。
- sol 寫（兩輪），opus 審；第一輪 sol 順手改了 test/README 另一列的字，已改回。

## 量測

都在 `~/aos/scratch/test-flake-1222/`，每次都包在 `flock ~/aos/scratch/fulltest.lock` 裡；base2 是 HEAD 3286c4b15，new 是同一個 commit 加本線的檔。

| 跑什麼 | fit 不過 | 其中逾時 | 其中 cost 的真錯 | SLOW | 牆鐘 |
|---|---|---|---|---|---|
| 只跑 fit，HEAD 140bae837（開跑 load 0.56） | 51 | 22 | 29 | - | 433 s |
| 只跑 fit，base2 | 76 | 52 | 24 | - | 794 s |
| 只跑 fit，new（第一輪的碼） | 32 | 3（單跑仍逾時） | 29 | 33 | 1013 s |
| 整套，base2 | 61（整套就這些） | 32 | 29 | - | 988 s |
| 整套，new（第二輪的碼） | 35（整套就這些） | 6（單跑仍逾時） | 29 | 18 | 1227 s |

- cost 的 29 格是 HEAD 真的不過（rf-s123/rf-s4 新加的 `cost/concept/*`、`cost/type/value` 沒有物件或表不對），兩邊一樣，不是本線的事。base2 只跑 fit 那次只報 24 格，少的 5 格就是被逾時藏起來的「不該合」格。
- 其他 harness 兩邊都 0 不過。
- 代價：重跑每格單跑約 10～20 s，整套多 4～6 分鐘；換來的是不必再整套跑一次 HEAD 來分辨。
- 單跑仍逾時的 6 格（agent 規範在 agent-att、agent-image、agent-mcp、agent-wca、eca-noa2a、eca-codex 上）集中在 15:54～15:57 的三分鐘，那段單格要 18～24 s（平常 9～10 s）；
  事後在安靜的機器上把這 6 格加上 agent、llm-kernel-hook、root 各單跑 3 次，27 次全合、沒有一條 require 超過 1.01 s。所以它們不是規範太重，是那三分鐘機器慢（1 分鐘 load 卻只有 2 左右，可能是 Windows 那端或 WSL 外的負載，看不到）。

## 他裁的

12-23「六題都甲」，[leftovers-1223](../../23/leftovers-1223/README.md) 第 6 題甲：先這樣，不再動。2000 ms 的時限照舊，單跑還逾時的不再跑第二次；偶爾的誤報由人看一眼。下面前兩點就此定案。

## 沒做、留給他

- 剩下的誤報只會出在重跑那幾分鐘機器剛好又慢的時候。要再壓，可以讓單跑還逾時的格再試第二次，但那就是「試到過為止」，本線不做。
- 時間倍數（放寬 2000 ms）不建議：要改規範的意思。
- agent 規範最重的兩條（`hook.json` 第 0 條在 2000 ms 內再跑一整份 proc/hook 的檢查，`source.json` 第 1 條串 7 個 aos 請求）單跑約 1 s，只有兩倍餘裕；要更穩得讓它們變便宜，那是寫規範的線的事。
