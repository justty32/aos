# 2026-10-24 `_metainfo`：函數的特性（跑多久、吃多少資源）

> **11-06 註（文件核對，H 隊）**：以下保留當時規劃；現行 aos-tools 的資料夾工具只讀 `_metainfo.json`，不讀 `_metainfo`（只有舊名就當沒寫；JSON 內的 `_metainfo` key 照舊）。出處：`proto8/cmd/aos-tools/bin/aos-tools` 的 `inspect()`；11-04 已裁定資料檔加 `.json`。

← [thinking](../../../README.md)｜月份表 [2026-10](../../README.md)｜前情：[10-13 `_metainfo`](../../13/json-path/02-metainfo.md)、[10-13 kernel／agent](../../13/kernel-agent/README.md)、[10-15 kernel 截流](../../15/kernel-intercept.md)、[10-15 LLM kernel](../../15/llm-kernel.md)、[10-15 通用 kernel](../../15/general-kernel.md)｜待定：[NORMS 待定【基礎設施／inst＋kernel】`_metainfo`](../../../../proto8/docs/NORMS/08-待定.md)

規矩見 [thinking/README](../../../README.md)：只留使用者原文、決定、結論。**本份只記錄，CONCEPTS／NORMS 正文沒改**（待頂層統一落條文）（11-12 已落 N-69）。相關條文：[C-13、C-09～C-11、C-47](../../../../proto8/docs/CONCEPTS/04-kernel.md)、[C-42b](../../../../proto8/docs/CONCEPTS/03-基礎設施.md)、[C-48、C-52、C-55、C-56、C-68～C-73](../../../../proto8/docs/CONCEPTS/01-設計理念.md)、[C-20](../../../../proto8/docs/CONCEPTS/05-agent.md)、[N-04](../../../../proto8/docs/NORMS/03-基礎設施-inst.md)、[N-45](../../../../proto8/docs/NORMS/06-基礎設施-命令列與指示詞.md)、[N-57～N-62](../../../../proto8/docs/NORMS/10-基礎設施-定義與工作區.md)、[N-42](../../../../proto8/docs/NORMS/09-kernel.md)。

<!-- wf-nav -->
| 分檔 | 涵蓋 |
|---|---|
| [01-位置與格式](01-位置與格式.md) | 放哪、怎麼找、通用 key、三個完整範例、指示詞、版本 |
| [02-誰讀與kernel接法](02-誰讀與kernel接法.md) | 誰讀、宣告與實測、邊緣狀況、給 LLM kernel 實作者的接法 |

## 使用者原文（10-24，逐字）

> proto8概念層這邊也有一個很重要的東西，也就是一個函數的特性。現在我們一個函數是用_entry去跑。其特性我想要將其寫到_metainfo，裏面可以存放該函數要跑多久，要喫多少資源這種東西。相關的.json格式也要規劃。然後kernel也可以透過這個，來做參考

頂層把規劃結果要給他拍板時，他說（經頂層轉述）：

> 我現在沒空管這些小事，都按建議做

## 前提（已定、仍有效）

- **10-13 D4**：`_metainfo`＝「這個 inst 跑下去會是什麼樣子」——九軸（C-13）、資源特性、其他特性；檔案有 `ls -l` 那排屬性、函數沒有，`_metainfo` 就是函數的那排屬性。**aos inst 與所有標準實作一律當它不存在**，給 kernel 規劃參考（[10-13 § 3](../../13/json-path/02-metainfo.md)）。
- **10-13 D5**：裡面**格式自由**，通用規範規定一些常用的；資源寫法也自由；跟 inst 既有欄位（`timeout_ms`）重疊「管他呢」；是 inst 格式的可選 key、地位同 `argv`；包別人的、沒寫的軸、版本號「都是自由的，後續再說」。
- **10-13 § 3.1**：`_metainfo` 是**作者自報的契約**，不是量出來的（「同一個 posix 呼叫，在不同環境下進行，其行為也會不同」）；自報給規劃、實測給驗證。
- **10-13 kernel／agent**：規範只定義屬性；要不要跑、怎麼決定是 kernel 內部的演算法（「怎麼決定是它內部的演算法，隨便」，[01 § 0d](../../13/kernel-agent/01-使用者原文.md)）。
- **10-15 kernel 截流**：kernel 看呼叫樹的特性，由子葉彙總，寫在 `_metainfo`；先只用一個 `resource`（例 `"llm"`）、當閘門私約不進規範；先自報、沒寫的 kernel 把子葉加總。
- **10-15 LLM kernel**：`_metainfo`＝被叫者靜態自報、`priority`＝呼叫者這一次多急；先看 `level`，同級再看 `_metainfo`，**`_metainfo` 從不蓋過 `level`**。
- **10-15 通用 kernel**：`_metainfo.resource` 一個字（`llm`／`gpu`／`cpu`／`disk`／`net`／`human`），kernel 的 `slots` 每種幾格；判官要摘要就讀作者寫的 `_metainfo.summary` 一句；`resource` 沒寫＝`ResourceUnknown`。
- **10-23**：`_metainfo` 是普通 key（[縮寫表](../../../../proto8/docs/CONCEPTS/abbr.json) M8）；不認得的 key 一律忽略（C-48）。aos-exec 的 `run_inst` 只驗 10 個 key、其他忽略（N-04），寫了 `_metainfo` 不影響執行。
- **N-45**：aos 讀的 JSON 都解指示詞，**每支程式只解自己讀的那幾格**。
- **10-24**：對象是**函數**＝用 `_entry` 跑的東西（資料夾程式、JSON 物件、單子）；放「跑多久、吃多少資源」，要規劃 JSON 格式；kernel 拿來參考。

## 決定（使用者 10-24「都按建議做」，照推薦定、可翻案；待落條文）

每題一句；細節與範例在分檔。

- **M1 放哪**：三處都收、同一個名字 `_metainfo`——資料夾裡跟 `_entry` 並列的檔、JSON 物件裡跟 `_entry` 並列的 key、單子裡的 key（10-13 D5 原本那處）。→ [01 § 1](01-位置與格式.md#1-放哪三處同一個名字)
- **M2 怎麼找**：走找入口（N-61）同一條路，**沿路第一份**就是這個函數的；資料夾裡先找 `_metainfo`、沒有再找 `_metainfo.json`。名字固定，不開新環境變數。→ [01 § 2](01-位置與格式.md#2-怎麼找跟找入口同一條路)
- **M3 內容**：沒有必填；規定一組通用 key（全選填，沒寫＝沒說），其餘自由（D5）。數量類寫成「數字＝典型值，物件 `{"val", "max"}`」（C-48 值的雙形、C-55）。→ [01 § 3](01-位置與格式.md#3-內容通用-key全選填)
- **M4 `time_ms` 與 `timeout_ms`**：`time_ms` 是宣告、`timeout_ms` 是強制；aos-exec 不讀 `_metainfo`、kernel 不照宣告殺人；`time_ms.max` 沒寫時 kernel 可以拿 `timeout_ms` 當上限參考。→ [02 § 2](02-誰讀與kernel接法.md#2-宣告與強制time_ms-與-timeout_ms)
- **M5 `priority` 不進 `_metainfo`**：守 10-15 的分工（呼叫者這次多急 vs 被叫者固定特性）。→ [01 § 3](01-位置與格式.md#3-內容通用-key全選填)
- **M6 巢狀**：外層作者自報優先；kernel 第一版不往下彙總，「沒寫的由子葉加總」（10-15 照建議）留給通用 kernel，而且只在子葉看得到（JSON 裡寫明）時做。→ [02 § 4](02-誰讀與kernel接法.md#4-邊緣狀況)
- **M7 實測**：寫在 kernel 自己的 `$AOS_STACK`，**絕不回寫**使用者的 `_metainfo`。→ [02 § 3](02-誰讀與kernel接法.md#3-宣告與實測)
- **M8 寫壞、寫錯**：讀的人（kernel）把寫壞的那個 key 當沒寫、記一筆，不擋跑；宣告跟實測差很多只記錄不處罰（N-18 入口默認正常）。→ [02 § 4](02-誰讀與kernel接法.md#4-邊緣狀況)
- **M9 版本**：不加版本 key；只加 key、要改意思就換新名字（C-48）。→ [01 § 5](01-位置與格式.md#5-版本演進)
- **M10 跟 `tool.json` 分開**：`tool.json` 給模型看（P-41），`_metainfo` 給 kernel 與人看，模型看不到（C-20、10-15「小模型注意力有限」）。→ [02 § 1](02-誰讀與kernel接法.md#1-誰讀)
