安裝說明剩的兩頁（proto9/install/docs/04、05）改成英文首頁、中文移到 `*.zh-TW.md`，入口與 01 拿掉「(in Chinese)」。

# install-en2-1222：安裝說明英文化（第二段）

← 接 [install-en-1222](../install-en-1222/README.md)（01～03 已做）

依據：他的原話（12-22 選「翻安裝說明剩的兩頁」）；線 install-en2-1222。

## 做了什麼

做法同 install-en-1222：

- 中文原文原樣搬到 `docs/04-files-and-texts.zh-TW.md`、`docs/05-eca-kernel.zh-TW.md`；只加語言連結一行，導覽連結改指中文版。
- 原路徑換成英文翻譯（sol6 寫，opus 逐行審）：段落、表格、清單、連結一一對應；指令、路徑、旗標、JSON 原樣，只翻 `#` 後註解與 `<…>` 佔位名（`<第幾條>`→`<rule-number>`、`<對象>-<字>.md`→`<object>-<word>.md`、`頁`→`<page>`）。審後改了四處：佔位名 `頁`、彎引號改直引號、「轉正」譯 promotion、05 開頭補「The spec is at」。
- 英文入口表格與 `docs/01` 拿掉「(in Chinese)」；中文入口、`01`、`03` 的中文版改指 `.zh-TW.md`。
- `proto9/README.md`（中文）指 `install/docs/05-eca-kernel.md` 沒改，照上午的做法留指英文正本。

## 怎麼驗

- 中文版對原檔只差語言連結一行與導覽改指 `.zh-TW.md`。
- 英文版連結目標與原檔一樣（多語言連結一條）；程式碼區塊去掉 `#` 註解後兩語言完全相同。
- 15 份檔（install 入口、docs 十份、兩份根 README、proto9/README）135 條相對連結都找得到檔；中文頁指英文的只剩語言列與沒有中文版的 lib 文件。
- 大小：04 英文 5.5 KB、05 英文 2.8 KB。`wf/tools/end-check --files …` ok。
