程式本身長什麼樣：proto9 各區的大小、超出大小規矩的檔、中英規範兩份、最近 40 個 commit 改了什麼、程式彼此怎麼引用、重複的小工具（線 token-cost-1219）。

# 03 程式庫的樣子

← [README](README.md)

數字取 HEAD 630c4fd0b 上有進 git 的檔（`git ls-files`），別條線正在改、還沒交的不算。腳本：`scratchpad/token-cost/c3/s1_inventory.py`～`s5_imports.py`，逐 commit 表 `c3/commits.csv`；重複小工具是 `c5/an.py` 與 grep。

## 各區大小

proto9 共 1,046 檔、7.6 萬行、4.19 MB。

| 區 | 檔 | 行 | 大小 |
|---|---|---|---|
| lib/agent | 173 | 19,729 | 1.03 MB |
| spec（英文規範） | 214 | 13,274 | 0.85 MB |
| spec-zh（中文規範） | 206 | 12,869 | 0.76 MB |
| tool | 167 | 13,906 | 0.71 MB |
| lib/base | 45 | 5,118 | 0.23 MB |
| lib/llm | 31 | 3,939 | 0.22 MB |
| lib/proc | 21 | 3,255 | 0.17 MB |
| install/handbook | 17 | 1,930 | 0.08 MB |

- 文件（.md）1.90 MB 比程式（.py）1.80 MB 還多。
- proto9 沒有測試夾。這兩天驗收用的 decl-same、cmds-same、s2／s4-fixtures 只在 `~/aos/scratch/decl-v1-1219/` 的複本裡，沒進 repo，下一條線得自己再做。
- repo 其他：thinking 3,052 檔 30 MB，wf 226 檔 0.83 MB，proto8 13 MB。

## 大小規矩卡在 8 KB

規矩（`proto9/spec/impl/main.md`）：每個改到的程式檔收尾時要在 300 行、8 KB 內；本來就超過的，要在同一次改動裡拆開。

| 範圍 | 檔數 |
|---|---|
| .py 全部 | 265 |
| 超過 8 KB | 81 |
| 超過 6 KB | 118 |
| 超過 300 行 | 0 |
| 超過 250 行 | 37 |

- py 平均一行約 50 位元組（1.80 MB ÷ 36,428 行），8 KB 約 160 行，所以真正卡人的是 8 KB，300 行從沒碰到。
- 最大的十幾個檔都在 15～17.6 KB（agentmail.py 17.6 KB、prochook.py、extdom.py、kernlib.py、llmkline.py……），是上限的兩倍。
- 意思是：81 個檔任何一個被碰到，那次改動就得順便拆檔、改引用、改 README。這是藏在每件工作裡的固定加價。
- .md 超過 8 KB 的只有 3 個（tool 底下的 README）。

## 中英兩份規範

- 兩邊都有的 206 對；只在英文那邊的 8 個（decl.json 與 spec 檢查工具）；中文對英文的大小比 0.89。
- 每改一頁規範就要改兩頁，再用檢查器比對兩棵樹。

## 最近 40 個 commit 改了什麼

| 類 | 檔次 | 佔檔次 | 新增行 | 佔新增 |
|---|---|---|---|---|
| spec | 81 | 19% | 1,300 | 10% |
| spec-zh | 71 | 17% | 982 | 7% |
| handbook | 9 | 2% | 30 | 0% |
| thinking | 29 | 7% | 1,412 | 11% |
| wf | 20 | 5% | 161 | 1% |
| lib 程式 | 88 | 21% | 4,045 | 30% |
| tool | 67 | 16% | 4,751 | 36% |
| 其他 | 58 | 14% | 649 | 5% |

- 文件類（spec＋spec-zh＋handbook＋thinking＋wf）佔改動檔次的 50%、新增行的 29%；程式佔 37%、66%。
- 40 個裡 27 個完全沒碰程式。
- commit 訊息平均 1,540 位元組，中位 669，最長 4,376。.decl v1 七個 commit 的訊息合計 20.7 KB。

## 程式彼此怎麼引用

- lib 198 個 py 檔，每檔平均引用 2.7 個 repo 內的模組；最多人引用的是 aoslib（48 檔）、agentbase（28）、ecalib（23）、aospath（20）。
- 改 sys.path 的只有 2 檔，沒有第三方套件。
- 看起來不是糾纏成一團的架構：引用淺、分層清楚。

## 重複的小工具

| 種類 | 份數 | 例子 | 有沒有共用的 |
|---|---|---|---|
| 先寫暫存檔再 `os.replace` 的原子寫入 | 23 檔、31 處 | kernreg.py、proclib.py、agentbase.py、ecaclaude.py、extdom.py…… | 沒有 |
| 同名 `write_json`／`read_json` | 各 4 | butlerleave.py、ecaclaude.py、attention_store.py、extdom.py | 沒有 |
| 整個 limit 模組 | 3 份 | eca/kernel/ecaklimit.py、llm/kernel/llmklimit.py（把 eca／llm 換掉後還差 305 行 diff）、attention_limit.py | 沒有 |
| 取時間字串 now()／iso() | 7 份以上 | butler、ecaclaude、attention、ecakbase、llmkhold…… | aoslog 只有一個 |
| 寫 log 的 log() | 8 份以上 | proclib、kernlib、agentbase、llmknote…… | aoslog 一部分 |
| 印用法、解析參數 | 8 檔自己寫 | timercmds.py、oaicli.py、agentcalls.py | 有 base/aosargs.py，這幾檔沒用它 |
| 假 API 測試架子 | 2 | tool/tg/fake/fakeapi.py、lib/llm/fake-llm | 各寫各的 |

這些是小技術債：每份不大，但新寫一個模組時 agent 會照抄一份，讀的時候也得讀好幾份。
