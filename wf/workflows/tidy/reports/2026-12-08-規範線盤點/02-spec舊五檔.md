# 第 2 處：proto9/spec/ 舊的五個檔的盤點（哪些被 aos/ 取代、哪些只有它有、誰還連著）

← [入口](../2026-12-08-規範線盤點.md)｜上一份 [01-thinking-1207](01-thinking-1207.md)｜下一份 [03-progress](03-progress.md)

## 現況數字

- 五檔共 153 KB：`iface.md` 98784、`README.md` 27527、`tool.md` 16530、`concept.md` 6567、`obey.md` 4185。旁邊是新的 `aos/` 夾與 `aos-原話.md`（不在範圍）。
- 最後一次 commit：README 12-08（`a3bb089c4`，加了一行指到 `aos/`）、iface 12-07、tool 12-07、obey 12-05、concept 12-01。
- 超標清單：`iface.md` 有 33 塊 ≥1 KB 的條列，最大 9276 B（§4.5 規則 5 細則）；其他四檔沒有超標的表。
- 入站（夾外提到或連到它的檔數）：iface **82**、README 39、obey 29、tool 23、concept 7。來源以 thinking 為大宗（12-04～12-08），其次是 `proto9/experiments/` 各夾 README、`proto9/py`／`proto9/iface`／`proto9/README.md`、`proto9/docs/pages/` 網頁；**凍結的 UA** 連 iface、tool 各 1 處；`spec/aos/` 裡 README、`base.md`、`map/iface.md` 連 iface（3 處）、README 連舊 README 1 處；`wf/progress.json` 連 tool 1 處。
- 使用者 12-08 定過（第 214 段第 3 題）：舊 `iface.md` 第 2 節以後的細則「不算規範、不搬」；`aos/README.md` 已寫「介面通用規範以本夾的 iface.md 為準」。

## 清單

| 檔 | 是什麼 | 大小 | 現役／只剩歷史／被誰取代 | 入站 | 建議 | 理由 |
|---|---|---|---|---|---|---|
| README.md | proto9 規範第 1～43 條（定 35、【擬】13），每條附原話與「照這條做的程式」；開頭幾段講 iface、obey、tool | 27.5 KB | **分三段看**：①第 1～2、13～25 條（`.aos` 那一層、`K/.aos/kernel/exec`、`decl`）被 12-07 呼叫格式取代（`base.md` 保留字只剩 `.aosm`、入口改 `.exec`）；②第 10～12 條（存取、八個基本操作、用名字）大意在 `base.md`「一、概念」；③**第 26～28、41～43 條（kernel pack、kernel＝機制＋namespace）與第 29～40 條（根基、daemon 與 init、PID namespace、天空與牆、`AOS_ROOT`）只有這裡有**，`aos/` 一字沒提 | 39 | 原地留；開頭幾段（iface／obey／tool 的長說明，內容已過時，例如還寫第一行 `ok`／`error:`）收成一段指路：現行在 `aos/`、本檔是 12-01～12-06 的版本、哪幾條沒搬（題 2 定了再寫法） | 連得多（含凍結的 thinking）；③那批沒搬，搬走或封存會掉東西 |
| concept.md | proto9 概念 8 條（沙箱、只剩 kernel、介面＝做得到就是、以檔案為主、風險自己承擔、根基是腳本、有限度借 Plan 9、kernel＝機制＋namespace） | 6.6 KB | 大部分**只有這裡有**；`base.md`「一、概念」只蓋到「面向檔案系統、物件、介面」 | 7 | 原地留，檔頭加一句指路 | 量小、沒被取代 |
| iface.md | 介面通用規範 v0.1 原文（§1）＋12-07 改前改後（§0、§1.2）＋細則（§2～§13：判斷順序、規則 1～5 細則、`.aosm`、`.aosmi`、`.exec`、iface-check／iface-ls／iface-test、schema-check 格式、跟程式不一致清單） | 98.8 KB | §1 被 `aos/iface.md`＋`base.md` 取代（`map/iface.md` 逐條對過）；§2～§13 使用者定「不算規範」，但**仍是 `proto9/py/iface-check`、`schema-check`、`iface-ls`、`iface-test` 這些程式唯一的說明**（`aos/home.md` 列了這些工具名） | **82**（UA 1、spec/aos 3） | 原地留，檔頭第一句改成「12-08 起規範以 `aos/iface.md` 為準；本檔 §1 是舊原文，§2 以後是說明不是規定」；不拆、不收斂 | 入站最多；細則還是程式的說明書，收斂會掉 |
| obey.md | 12-05 定的 obey（`stop／kill／tree／none`、`procs_ctl add … kill tree`、`K/exec --obey=`、退出碼） | 4.2 KB | **沒有被明說取代，也沒搬**：`aos/kernel.md` 的 kill（先請它停、5 秒後強制）沒有 obey 這個開關；寫法還是 12-05 的 `procs_ctl`、`K/exec`；`proto9/py/aos-kernel` 照它實作 | 29 | 原地留；檔頭寫法看題 3 | 算不算數是方向題，只能使用者定 |
| tool.md | tool 規範：tooldef v0.1.0 原文（§1）＋描述細則、呼叫細則、JSON Schema 怎麼驗、已知洞、12-06→12-07 改前改後、跟這份不一致的程式 | 16.5 KB | §1 被 `aos/tooldef.md`（710 B）取代；**§2～§4 的細則只有這裡有**（新的 tooldef 只有幾行）；§7 列的 `py/`、`iface/` 舊程式還沒改 | 23（UA 1） | 原地留，檔頭加一句指路 | 細則與「哪些程式沒跟上」還有人會查 |

## 動手的風險

- **建議全部原地留，只改檔頭與 README 開頭**：不搬就不用修連結（0 條）。
- 如果改成搬進子夾（例如 `proto9/spec/old-1206/`）：要跟著改的連結與路徑文字分在 **117 個檔**（五檔入站去重：thinking 74、`proto9/experiments` 14、`proto9/docs` 網頁 11、`proto9/py` 5、`proto9/spec` 4、其他 9），其中 UA（凍結）2 處、12-01～12-08 的 thinking 幾十份（照「舊紀錄不回頭改」不該改）、`proto9/py`、`proto9/iface` 的程式說明與 `proto9/py/aos-kernel` 這類程式檔裡的文字；改不乾淨就留一堆指不到的字。
- 封存（`archive/`）更重：照 tidy 原則 1 要把活文件裡指向它的連結全部拿掉，`aos/README.md`、`map/iface.md`、`base.md` 都連著 iface.md，而 `aos/` 夾今天才整理好、不在這次範圍。
- 舊 README 自己的規矩（「一條一句附原話」「定／【擬】」）跟 `aos/` 的規矩不同；`aos/README.md` 已寫「以那個夾為準」，不必再改舊檔規矩，只要在舊檔開頭寫清楚「本檔規矩只管本檔」。
- 程式檔（`proto9/py/aos-kernel`、`py/tests/run.sh` 等）裡提到 `spec/obey.md` 的字是程式的事，不在文件整理範圍。
