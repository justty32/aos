安裝說明（proto9/install 的入口與 docs/01～03）改成英文首頁、中文移到 `*.zh-TW.md`，英文新人照著 README 點得到完整安裝步驟。

# install-en-1222：安裝說明英文化

← 起因 [readme-fix-1222](../readme-fix-1222/README.md)（新人第 1 站重跑過了，但完整安裝步驟只有中文，英文新人跳過）

依據：他的原話（12-22「都派出去」）；線 install-en-1222。

## 做了什麼

照 12-14 的慣例（首頁英文、上方語言連結），跟根 `README.md`／`README.zh-TW.md` 同一種做法：

- 中文原文原樣搬到 `proto9/install/README.zh-TW.md`、`docs/01-tree-and-run.zh-TW.md`、`docs/02-model.zh-TW.md`、`docs/03-update-and-faq.zh-TW.md`；只加語言連結一行，並把彼此之間的導覽連結改指中文版（中文讀者留在中文）。
- 原路徑換成英文翻譯（sol5 寫）：段落、表格、連結目標、程式碼區塊一一對應；指令一字不差，只翻了 `#` 後的註解與 `<…>` 佔位名（如 `<金鑰檔>`→`<key-file>`）。程式輸出（`warning:`、`attach:` 等）、路徑、`等換版：` 這種程式要比對的字原樣。
- 入口的 `<a id="先接一個模型出廠的-llm-是假的">` 原樣保留，`proto9/README.md` 指過來的錨點照樣有效，不用改。
- 根 `README.md` 的「Full installation steps (in Chinese)」拿掉「(in Chinese)」；根 `README.zh-TW.md` 的「完整安裝步驟」改指 `proto9/install/README.zh-TW.md`。

範圍：只做新人裝起來要走的三份（裝出什麼與起停、接模型、換版與常見問題）。`docs/04-files-and-texts`（這夾的檔與改字規矩，給維護的人）與 `docs/05-eca-kernel`（進階）還是中文，英文入口表格與 01 的連結後面標「(in Chinese)」。

## 怎麼驗

- 程式碼區塊：英文與中文版逐塊比，去掉 `#` 註解、佔位名對照換掉後完全相同（4 份檔、5 個區塊）；行內程式碼只差佔位名。
- 連結：8 份檔與兩份根 README 的相對連結都找得到檔；英文版的連結目標清單與 HEAD 原檔一致。
- 中文版對 HEAD 原檔只差語言連結一行與改指 `.zh-TW.md` 的連結。
- `wf/tools/end-check --files …` 沒印失敗。
