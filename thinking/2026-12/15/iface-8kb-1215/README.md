這份是 proto9/iface 超過 8 KB 的檔的審查報告（唯讀審查，沒改 iface 任何檔、沒動 git）：結論、總表與建議的處理順序。

## 結論

1. iface 共 105 個檔，**33 個超過 8192 位元組**，合計 410,060 B，**共超出 139,724 B**（約 140 KB）。
2. 最大三個：`README.md`（索引，21,164 B）、`webchat/README.md`（19,636 B）、`wca/map.md`（19,478 B）；`eca/map.md` 19,067 B 緊跟在後。
3. 33 個裡條文檔 9 個、**出處表 map 18 個（超出 71 KB，占一半）**、凍結的 `map/history` 6 個（超出 21 KB）。
4. 變大的原因：條文檔是條文本身多（webchat、wca 各 12～17 條，另有 21～24 處「暫定，洞 NNN」夾在條文裡）；出處表是每一列塞了「某版怎麼改、誰哪天怎麼定」的過程敘述，違反 iface/README L12 的規矩。
5. 最要緊的內容毛病：58 個斷連結、11 處指向已刪的 `proto9/archive/`、28 處指向已不在的 `wf/ws/eca-aos/p9-…` 設計稿；kernel/map 同一句貼六次。細節在 07。
6. 條號沒有跳號或重複（speccheck numbering 0 問題），拆檔時條號都不用動。
7. 建議先動：**先做一行規矩（`map/history/` 免 8 KB，一次少掉 6 檔）**，再用 `kernel/02-再起-log-sock.md`（只超 706 B）試辦拆法，驗過 speccheck 與 install 再往下。

## 總表（現在大小；建議拆成幾檔；難度；要改的連結數）

連結數＝別處指到這個檔、拆了要改的連結（出處表改成 `map/` 夾時才有；條文檔保留入口所以 0）。

| 檔（iface 底下） | 現在 B | 拆成 | 難度 | 要改連結 |
|---|---:|---:|---|---:|
| README.md | 21164 | 4 | 大 | 2 錨點＋speccheck 1 處 |
| webchat/README.md | 19636 | 4 | 中 | 0 |
| wca/map.md | 19478 | 5 | 大 | 1 |
| eca/map.md | 19067 | 4 | 中 | 0 |
| wca/README.md | 17916 | 4 | 中 | 0 |
| map/history/eca.md | 17311 | 不拆 | 小 | 0 |
| kernel/map.md | 16713 | 4 | 中 | 1 |
| webchat/map.md | 16610 | 3 | 中 | 4 |
| other/ext-common/map.md | 15382 | 4 | 中 | 10 |
| eca/README.md | 13621 | 3 | 小 | 0 |
| map/history/agent-本體v0.1.18起.md | 12709 | 不拆 | 小 | 0 |
| map/history/hook.md | 12681 | 不拆 | 小 | 0 |
| eca/eca-a2a/map.md | 12402 | 2 | 小 | 1 |
| other/iface/iface-check/map.md | 12401 | 2 | 小 | 3 |
| other/aos-cmd/README.md | 11751 | 2 | 小 | 0 |
| other/iface/map.md | 11619 | 2 | 小 | 3 |
| agent/05-用量-被停-timer-mail.md | 11132 | 2 | 小 | 0（導航 2 行） |
| other/base/map.md | 10397 | 2 | 小 | 2 |
| agent/map/01-出處-第1到37條.md | 10050 | 2 | 小 | 0 |
| agent/agent-src/map.md | 10021 | 2 | 小 | 0 |
| agent/map/03-拿不準與需要.md | 9871 | 2 | 小 | 0（11 條連結要核內容在哪） |
| other/hook/map.md | 9644 | 2 | 小 | 4 |
| agent/map/02-出處-第38到67條.md | 9615 | 2 | 小 | 0 |
| other/req/README.md | 9420 | 2 | 小 | 0 |
| map/history/agent-src.md | 9222 | 不拆 | 小 | 0 |
| map/history/agent-本體v0.1.0到v0.1.17.md | 9119 | 不拆 | 小 | 0 |
| agent/mail/map.md | 8978 | 2 | 小 | 0 |
| other/req/map.md | 8926 | 2 | 小 | 3 |
| kernel/02-再起-log-sock.md | 8898 | 2 | 小 | 0 |
| map/history/llm.md | 8790 | 不拆 | 小 | 0 |
| llm/llm-kernel/map.md | 8550 | 1（刪重複）或 2 | 小 | 0 |
| llm/map.md | 8516 | 1（刪重複）或 2 | 小 | 2 |
| agent/01-對話-ctl-history.md | 8450 | 1（刪重複）或 2 | 小 | 0 |

合計：33 個檔拆完約 74 個（歷史 6 檔不拆）。難度「大」只有兩個：iface/README（牽連 speccheck）與 wca/map（五分件、內容最亂）。

## 建議的處理順序

1. **一行規矩**：在 iface/README L9 與 wf STRUCTURE「不動的」補「`map/history/` 不套 8 KB」（同 `archive/`）。理由：凍結、不裝、沒人在那裡找條文；拆它們要把凍結原文重排，效益最低。（使用者決定。）
2. **先修再拆**：先把 58 個斷連結、`proto9/archive`、`wf/ws/eca-aos/p9-…` 的死路徑改掉，並把出處表的過程敘述刪掉（07 一、二）。這樣 kernel/map 少約 2.5 KB、webchat/map 少約 3 KB，幾個檔可能不用拆也進 8 KB；而且不會把壞連結複製進分件。
3. **試辦**：`kernel/02`（只超 706 B，條號連續、沒有錨點）。拆完跑 `speccheck` 與 `install` 的測試，確認新分件第一行的條號範圍寫對、安裝結果不變。
4. **同一型的小檔一批做**：agent/01、llm/map、llm-kernel/map、req/map、mail/map、agent/05、aos-cmd、req/README（都超出不到 3 KB，或可濃縮）。
5. **條文大檔**：eca/README → wca/README 與 webchat/README（兩份互引緊密，同一個 commit 拆，入口表寫清楚各條在哪個分件）。
6. **出處表大檔**：eca/map、kernel/map、webchat/map、wca/map、ext-common/map（連結最多，最後改）。
7. **最後做 iface/README**：先改 speccheck `c_versions.py` 的 `TABLE_FILES`，再拆；`#檔案一覽` 錨點在入口留 `<a id>`。

## 分檔

- [01-清單與快到了](01-清單與快到了.md)：33 檔清單（位元組、行數、第一行）與 7500～8192 的 4 個。
- [02-條文檔逐檔上](02-條文檔逐檔上.md)：iface/README、webchat、wca、eca。
- [03-條文檔逐檔下](03-條文檔逐檔下.md)：aos-cmd、req、agent/05、agent/01、kernel/02。
- [04-出處表逐檔上](04-出處表逐檔上.md)：eca、wca、kernel、webchat、ext-common、eca-a2a、iface-check、iface 的 map。
- [05-出處表逐檔下](05-出處表逐檔下.md)：base、agent-src、agent/map 三份、hook、mail、llm-kernel、llm、req 的 map。
- [06-歷史檔與拆檔的牽連](06-歷史檔與拆檔的牽連.md)：六個凍結檔，與引用數、speccheck、install 的牽連。
- [07-共通毛病彙整](07-共通毛病彙整.md)：跨檔的內容毛病與沒做到的事。
