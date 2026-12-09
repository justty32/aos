proto9/spec 整理（tidy＋拆檔）做完的報告：總綱、各批 commit、現在的樣子、之後寫規範要照的、還留著的（線 tidy-close-1209）。

← [2026-12-09](README.md)｜交接書：[規範夾tidy-盤點與交接書](規範夾tidy-盤點與交接書.md)｜規矩：[aos/README「規矩」](../../../proto9/spec/aos/README.md#規矩)

# 規範夾 tidy：報告

## 結論

- 規範夾每個檔只留最後結果；經過、改字紀錄、版號沿革、已裁的拿不準都刪了，要看沿革用 git 與 tag `spec-1209`（拆檔與精簡之前打的）。
- 條文一字沒動，只有基礎通用規範 0.4.0 → 0.4.1（使用者第 275 段，`a6af47acc`）。
- `proto9/spec/` 從 51 檔 838,454 B 減到 80 檔 462,575 B；`map/` 從 20 檔 392,146 B 減到 22 檔 122,997 B。檔數變多是因為拆了分件。連結 331 條，壞連結 0。

## 總綱（使用者第 264、265、270～275 段）

1. 每個檔只留最後結果，經過通通刪；沿革靠 git 與 tag `spec-1209`。
2. 先精簡，精簡完還超過大小才拆。
3. 使用者的原話只放原話檔（`aos-原話.md` 與 `aos-原話/`）；別的檔只寫段號。

## 各批

| 批 | commit | 做了什麼 |
|---|---|---|
| 批 1 | `31dc4e467`、`f67a5f03b` | 原話檔拆成入口＋`aos-原話/` 分件，段號與原文不動；補一刀免得導航寫法被當成壞連結 |
| 批 2 | `95cce18ee`、`1526ca119` | base.md 刪已結案的改字紀錄；aos/ 七份全文拆成入口＋同名分件夾，base.md 的出處搬去 `map/base.md` |
| 交接書 | `6f1a6aa80` | 照第 270～274 段定稿：經過通通刪、先精簡再拆、原話只放一處；06～09 照單刪的清單 |
| S1 | `c85cb5a09`、`a6af47acc` | aos/ 入口、分件與 ext 第一行、README 刪經過，README 換新規矩；base/01 三則 AI 註刪、使用者寫的「一、概念」整理字句（0.4.1） |
| S2 | `74e57c34a` | `map/` 18 份刪經過，只留出處、檔頭的需要、還開著的拿不準；`map/refs.md`、`map/user.md` 整檔刪 |
| S3 | `0728c0362` | 根層 iface.md 99,026 → 62,553 B、obey.md 精簡；別處沒有全文的兩段原話搬進 `aos-原話/舊檔裡的原話.md`；iface.md 不拆 |
| T | `553e64661`、`59c3b5e0d` | `map/agent.md` 拆成入口＋`map/agent/` 三份；map 幾處過時字改成現況、補回出處 |
| 收尾 | `d9d446da5`、本報告這筆 | map 拿掉已拿掉的 compact 第10條與使用者專區、嵌著的第 207 段原話；根層 iface.md 拿掉 18 處講經過的半句、測試路徑換到 `proto9/archive/py/tests/`；install README、`index_gen_desc.json` 過時路徑跟上 |

交接書原本要刪的根層舊檔 `concept.md`、`tool.md`、`obey.md`，後來跟 proto9 整夾整理一起搬進 `proto9/archive/spec/`（`def4317ed`），見 [proto9整夾整理-結果](proto9整夾整理-結果.md)。

## 現在的樣子

```
proto9/spec/
├── README.md        短入口
├── aos-原話.md      原話入口＋ aos-原話/ 12 份分件（只有這裡放原話）
├── iface.md         py 檢查程式照著做、aos/ 還沒寫到的細則（不算規定），61,368 B
└── aos/             65 檔 291,813 B
    ├── README.md    規矩、檔案一覽、誰需要誰、tag
    ├── *.md         各系列現行全文；大的是入口＋同名分件夾
    ├── ext/         7 個擴充
    └── map/         只記出處、檔頭的需要、還開著的拿不準（agent 的拆成 map/agent/）
```

## 之後寫規範的人

照 [aos/README「規矩」](../../../proto9/spec/aos/README.md#規矩) 那節做，這裡不重抄。

## 還留著沒做的

- 超過 8 KB 的 md 還有 18 份：原話分件 10 份（原文不動）、根層 iface.md 61 KB（S3 定不拆）、`aos/README.md`、`base/02-呼叫.md`、`agent/05`、`map/` 的 base、hook、ext-eca-a2a、llm。8 KB 是檢視的訊號，不是上限。
- 根層 iface.md 還有幾處：§7 那句「proto9 自己有一個固定的 home：`proto9/home/`」（home 已進 archive）；§13 的 `py/alice/…`、`py/tests/…` 舊相對路徑；「12-07 起…」這類帶日期開頭的現行規定沒動。
- `aos/README.md` 第 23 行還說「根層的 iface.md、obey.md」，obey.md 已在 `proto9/archive/spec/`。
- `map/llm.md` 拿不準第 6 項（返回碼3要不要留）還開著，等使用者。
