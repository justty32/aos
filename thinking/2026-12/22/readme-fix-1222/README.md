根 README 依新人第 1 站的發現改兩處（開頭直說三樣、概念先給英文連結），新人重跑全過。

# readme-fix-1222：根 README 補「三樣」與英文概念入口

← 發現 [newcomer-s1-1222](../newcomer-s1-1222/README.md)

依據：他的原話（12-22「去改」）；線 readme-fix-1222。

## 改了什麼

`README.md` 與 `README.zh-TW.md` 同步，只動兩處：

- What it is 第二句插入：「It has three parts: concepts, interfaces and specs, and a base implementation.」（中文：「它由三個部分組成：概念、介面與規範，以及一套基礎實作。」）Plan 9 那句原樣。
- Concepts 一條：英文的 [objects, domains, and interfaces](../../../../proto9/spec/base/main.md)（base spec）排第一，中文 `spec/concept.md` 改成「also available」。沒有英文的概念短文，沒新開文件。

改檔由 sol（fsm）做，`goal set` 後 `ask --queue`，做完 `goal clear`；diff 逐行看過，只有這四行，沒夾帶。

## 怎麼驗

照 newcomer-s1-1222 的做法：`git archive` HEAD（`e676304b2`）解到 `~/aos/scratch/readme-fix-1222/repo/`，蓋上新的兩份 README；一隻 haiku 子 agent，只准讀該夾，同題目、不給過關條件。約 9 秒、4 次讀檔、約 3.9 萬 token。

新人原話（第 1 題第二句）：

> It is made of three parts: concepts, interfaces and specs, and a base implementation (programs, a tool pack, source folders and an installer).

開的檔：`README.md`、`proto9/spec/base/main.md`（從 Concepts 點進）、`proto9/install/handbook/readme.md`、`proto9/spec/readme.md`。看到中文版與中文概述，沒開（英文夠用）。

## 打分：全過

| 三樣 | 上次（s1-1222） | 這次 |
|---|---|---|
| 概念 | 沒當組成講、沒點連結 | 講成三樣之一，點了 base/main.md |
| 界面與規範 | 只說 specs | 「interfaces and specs」原字 |
| 基礎實作 | 有 | 有 |

剩下的（沒改，記著）：完整安裝步驟只有中文，新人照樣跳過。
