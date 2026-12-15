這份是 aos 指令（舊 `proto9/iface/other/aos-cmd/`）搬進 `proto9/spec-new/base/`、成為 base 一條支線的施工紀錄：逐條對照、刪改、留著的後提、新名字（12-15 晚，沒 git add、沒 commit）。

# spec-new 的 base/cmd.md（12-15 晚）

← [2026-12-15](README.md)

依據（使用者 12-15 晚，家機；窗口轉來的原文）：「aos-cmd放入base。然後tooldef留到之後agent那塊。」施工中改口：「aos-cmd直接寫cmd.md這樣。」→ 不開子領域夾，寫成 base 的支線 `cmd.md`。檔名 `cmd` 是他給的。

## 做了什麼

```
proto9/spec-new/base/
├── cmd.md          7083  支線本體：子指令～aos which
├── cmd-shell.md    2344  從 cmd.md 按概念切出來的特殊模式
└── cmd-detail.md   4086  cmd.md 與 cmd-shell.md 的細項
```

- `cmd.md` 全寫完是 9.0 KB，超過 8 KB。照 structure.md：細項搬 `cmd-detail.md`，再按概念切出 `cmd-shell.md`（特殊模式，約 2.2 KB）。只切這一塊就回到 7 KB，req、which 留在 cmd.md。`cmd-*` 共兩個，不到變夾的門檻。
- `base/readme.md`「夾裡有什麼」在 domain.md 後面加三列（支線 cmd.md、支線 cmd-shell.md、細項 cmd-detail.md），現在 2053 bytes。
- 舊 `proto9/iface/other/aos-cmd/README.md` 第一行前面補「已搬到 proto9/spec-new/base/cmd.md，這裡凍結。」
- 沒動：程式、其他舊夾、`spec-new/readme.md`、base 的 main、main-detail、domain 與五個子領域。

## 逐條對照

| 舊 | 新標題（檔） | 搬進 cmd-detail.md 的 |
|---|---|---|
| 檔頭一句話、說明行 | cmd.md 一句話與簡介 | |
| 第1條 子指令 | 子指令（改成表） | |
| 第2條 | 自己印的字與返回碼（返回碼改成表） | AOS_MTPP 被拒那行、沒料到的錯 |
| 第3條 | 參數怎麼分 | 選項帶的值也當路徑 |
| 第4條 | 找與跑 | 換不過去 126、meta 寫錯的警告 |
| 第5條 | metatable 拿到的 argv | |
| 第6條 | 沒有 metatable 時（改成表） | write 三種不寫的英文（表） |
| 第7條 | 一次給好幾個路徑 | 拒絕那行 |
| 第8條 | aos mv | 跨夾被拒那行 |
| 第9條 | aos exec | 跑不了的四種（表） |
| 第10條 | aos req（子標題：找收請求的地方、送與收、aos req 失敗時、不改成跑） | 三種失敗的英文；stdin 是終端機、對方先關、sock 路徑太長 |
| 第11條 | aos which（子標題：照操作字解釋、-a：列出找過的位置、--any：這一夾有沒有） | 印的那一行、-a 的行 |
| 第12條 | 進出特殊模式（cmd-shell.md） | 找不到 zsh 127、起不來 126 |
| 第13條 | 特殊模式讀的設定（cmd-shell.md） | ZDOTDIR、暫時檔與環境變數 |
| 第14條 | 目標與提示字（cmd-shell.md） | 主題重畫時照樣在 |
| 第15條 | 蓋掉的字（cmd-shell.md） | 只蓋指令列、`exec >檔` |
| 第16條 | 不轉送、不補 sock 的字（cmd-shell.md） | |

沒併條、沒拿掉條。舊的四個小節（操作的轉派、req、which、特殊模式）不當標題層，條從 `##` 起。第12、13條的舊標題「進出」「設定」放在 base 整份裡太泛，加上「特殊模式」分開（base 主線也有好幾條，標題要整份不重名）。

## 刪的（3 處，規則都沒少）

| 舊 | 刪掉的 | 是什麼 |
|---|---|---|
| 檔頭 | 版號 0.2.0、「需要 基礎通用規範 ≥ 0.6.0、請求規範 ≥ 0.2.0」 | 各份不寫版號與「需要」 |
| 第11條 | 「（特殊模式的提示字用它，第14條）」 | 旁註；排前面的 which 提排後面的特殊模式。cmd-shell.md 那邊本來就寫了它用 `aos which --any .`，規則不少 |
| 第16條 | `req . agent say hi` 的 `agent say hi` | 舉例提到 agent；改成 `req . …` |

## 改寫的（意思不變）

- 條號換標題名，共約二十處：base 操作第3條→主線「預設的做法」，第4、5條→「metatable」「檔名與找法」，第6條→「metatable 程式誰跑」，第7條→「防遞迴」，第10條→「exec」；請求規範第3條a→aos規範/base/req 的「發請求的兩種方式」，第6條→「返回碼與框」「回覆不完整」，第10條→「不替人挑邊」；cmd 自己的第3～9條→各自的標題。
- 「基礎通用規範定的是模型」→「主線定的是模型」：cmd 現在是 base 自己的支線。
- 「其他字（不認得的子指令）」→「不認得的子指令」；「＝aos req」→「就是 `aos req`」；「本規範的東西」→「這份的東西」；「用法錯誤」→「用法錯」。
- 第6條 write「下面三種不寫，返回碼2」：主要的那句（三種情況、返回碼 2）留在 cmd.md 的表，三行英文搬細項。原本寫成「見細項」，那是支線提細項，改掉了。
- 第10條的失敗：情況與返回碼做成表留在 cmd.md，英文搬細項。

## 留著的後提（記一筆）

cmd 是 base 的支線，排在 base 的子領域之前；請求是子領域 base/req 的概念。照「盡量」，帶規則的留著。

| 在哪 | 提到 | 為什麼留 |
|---|---|---|
| cmd.md「aos req」整條（四個子標題，四處 aos規範/base/req） | 請求、根基的找法、框、回覆不完整、不替人挑邊 | 整條就是代發請求 |
| cmd.md「子指令」那列 `aos req` | 發請求 | 子指令清單少一列就不對 |
| cmd.md「自己印的字與返回碼」 | 請求的回覆走 stdout；返回碼表「125、126、127 見 aos req」「請求的返回碼」 | 帶規則 |
| cmd.md「aos which」 | 也不發請求 | 劃界 |
| cmd-shell.md「蓋掉的字」「不轉送、不補 sock 的字」 | 多蓋一個字 `req`、發請求、不對 sock 送東西 | 規則 |
| cmd-detail.md write 是 sock 那行、aos req 失敗時 | `use: aos req <X>`；請人去看對方的 log | log 是 proc 的詞，經過 req「回覆不完整」轉來；英文原樣 |
| cmd.md 一句話與簡介 | 「出廠的」 | 出廠是 home 的意思（裝進 `$AOS_HOME/bin`），一般用詞，照留 |

試過抽共通的：req 這一條可以整條搬成 base/req 的支線（例如 req 夾裡的 `cmd.md`），base 這邊只剩子指令表一列與幾處劃界。沒搬：他說 aos-cmd 放 base、寫成 cmd.md，搬走等於把一份拆兩處。要搬由他定。

一份裡的順序：cmd.md 提 cmd-shell.md 一處（子指令表 `aos` 那列指過去），兩個都是同一條支線的檔，不算提細項。cmd.md、cmd-shell.md 都不提 cmd-detail.md。base 主線、domain.md 沒有提到 cmd。

## 新名字

| 名字 | 是什麼 | 怎麼來的 |
|---|---|---|
| `cmd.md` | aos 指令這條支線 | 使用者給的，不用審 |
| `cmd-shell.md` | 從 cmd.md 切出來的特殊模式 | 我取的，請審。structure.md「英文小寫單字，越短越好」；特殊模式就是起一個互動的子 zsh。備選 `cmd-zsh.md` |
| 標題「進出特殊模式」「特殊模式讀的設定」 | 舊第12、13條 | 舊標題「進出」「設定」加上「特殊模式」，避開 base 裡太泛的標題 |
| 子標題「照操作字解釋」「-a：列出找過的位置」「--any：這一夾有沒有」 | 舊第11條的三種用法 | 照舊句子取，不是新概念 |

## 沒做的

- 沒實跑 `proto9/aos/aos` 對照行為；只照舊條文重寫。
- install、speccheck 仍讀舊夾。
- 日索引 `thinking/2026-12/15/README.md` 那一列沒加（窗口加）。
