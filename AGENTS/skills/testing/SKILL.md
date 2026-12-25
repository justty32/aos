---
name: testing
description: 改完怎麼驗證沒壞
walked: 2026-12-25 git log 2e531250c
---

# testing — 驗證（單檔工作流）

← [WORKFLOWS](../index.md)

改完怎麼確認沒壞。proto9 12-14 刪光測試（使用者第 679 段「測試通通刪掉。」），12-19 晚他選「測試搬進 repo」：現在的測試在 [proto9/test/](../../../proto9/test/README.md)，`proto9/test/run <home>` 跑全部，配 `AGENTS/tools/scratch up` 起的暫存家；`AGENTS/tools` 沒有測試。見下面「[proto9](check-table.md#proto9)」。proto8 **沒有統一的自動測試**：使用者「感覺proto8/test已經成為我們的負擔了，能夠精簡嗎？我希望能大刪特刪」「激進版，不用說，甚至我希望整個刪掉也OK。」「ctest也可以刪掉吧」「這個鐵律刪掉，不用ctest」——不設 ctest、沒有整批的 `proto8/tests`（[thinking 11-04 tests-trim](../../../thinking/2026-11/04/tests-trim.md)）。統一必跑的只有「**build 得過**」；各處有一些定向測試，改到哪就挑那處既有的定向測試跑；其餘行為對不對靠手跑。

**何時用**：改完程式要確認沒壞、重構前要記基準。
**何時不用**：環境還沒裝好、不知道指令哪來 → [dev-env](../../notes/deploy/index.md)；build 紅了要查成因 → 只讀直接查、筆記寫進當天的 thinking。

## 分檔目錄

> 超過 8 KB，按 `##` 標題拆開；本檔留前言，各段逐字在下列分檔。

<!-- wf-nav -->
| 分檔 | 涵蓋的段 |
|---|---|
| [01-驗證表與proto9及proto8](check-table.md) | Done when ／ 驗證表 ／ proto9 ／ proto8 |
| [02-不碰跑著的樹](isolation.md) | 不碰跑著的樹 ／ 綠燈不等於有檢查 ／ 交接 |
| [03-整套驗法](full-compare.md) | proto9 換版、搬夾前後的 65 個呼叫清單（腳本不進 repo） |
| [04-新人從零走一遍](../newcomer-walkthrough/walkthrough.md) | 新人從零裝起：站表、第一輪的做法 |

<a id="proto9"></a>
<a id="proto8"></a>
<a id="proto8不在-ctest-裡"></a>
<a id="不碰跑著的樹"></a>
