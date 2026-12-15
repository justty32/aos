這份是「proto9/spec/aos 合併整理＋改名成 proto9/iface＋裝成 $AOS_HOME/iface/」的施工計畫入口：結論、範圍、三筆交件、新名字、要問的（12-15 擬，審查後照 06 改過，同日照它施工）。

# spec/aos 合併整理（12-15 上午）

← 2026-12-15（日索引那一列窗口加）｜線 spec-tidy-1215｜opus 擬的，06 審查過；施工紀錄在 [07](07-施工紀錄.md)

依據（逐字）：使用者 12-15 上午「然後proto9/spec/aos底下，我是覺得啦，xxx/和xxx.md應該要合併。然後一些散亂的小的，也都盡量整合成other/或啥的」；同一早「只留iface/。將命名統一為iface。」，選項框選「repo 也改：proto9/spec/aos → proto9/iface」；更早「AOS_HOME裡面不要塞太多東西，塞之前要給我確認。」。看過整理前的 16 夾後說「對，盡量整合」；窗口用選項框問第一層 7 夾加 `other/` 的內容，他選「可以，照這樣」。

## 窗口的讀法我核過：對

頂層現在沒有同名的 `xxx/`＋`xxx.md` 成對（12-14 `f83b7544a`、今天 `0b9e68399` 併完了）。他看到的是兩種東西混著：頂層 9 個夾、9 個單檔，外加一棵平行的 `map/`（`kernel/` 的出處在 `map/kernel.md`，這也是一種「`xxx/` 和 `xxx.md`」）。兩種讀法做出來一樣：單檔的介面要放得下自己的出處表，就得升成夾。

## 結論

1. **第一層只留節點介面，其餘全進 `other/`**（06 裁定一）。repo `proto9/iface/` 第一層：`README.md` 加 8 夾——agent、eca、kernel、llm、wca、webchat（節點真的會符合的介面，`--view` 用的名字）、`map/`（入口加凍結的 `history/`，不裝）、`other/`。`other/` 收 base、iface（含 iface-check）、req、ext-common、hook、tooldef、proc、aos-cmd、home 與兩份已拿掉的 user、tool-shell。前後對照與每一筆搬移在 [01](01-整理後的樹.md)。
2. **單檔升成夾、出處表進各自的夾**：有自己出處表的介面一律是夾，出處表叫 `map.md`（agent 的大了是 `agent/map/`）；頂層 `map/` 只剩凍結的 `history/` 與一頁入口。條文一字不改，代號（夾名）不變。
3. **整棵改名 `proto9/spec/aos/` → `proto9/iface/`**，`proto9/spec/` 只剩原話兩夾與它的 README。
4. **`iface/iface/` 撞名跟著消失**（06 裁定二）：介面通用規範住 `iface/other/iface/`，代號照舊叫 `iface`。
5. **安裝：整棵裝成 `$AOS_HOME/iface/`，`doc/spec/` 不再有**；`doc/` 剩 `agent.md`、`installed-from`。去掉出處表要連 `agent/map/` 這種夾一起去掉（只刪 `map.md` 會漏）。裝出來的第一層正好是 `README.md agent eca kernel llm other wca webchat`。
6. **條文只改一處，放在獨立的第三筆**：安裝佈局第6條改成現況，0.4.0 → 0.5.0（草稿在 [03](03-規矩與用詞.md)）。超過 8 KB 的 webchat、wca、aos-cmd、req 與 20 KB 的入口這次都**不拆**，只搬位置。
7. **speccheck 改兩個模組約 15 行＋預設路徑＋兩個設定檔的路徑**；試搬過：搬前搬後輸出只差路徑、代號清單（29 份）一樣。install 裝一次：返回 0、`iface/` 裡沒有任何 map、`aos exec ./iface/other/tooldef ./iface/other/tooldef` 答 `ok`。詳 [05](05-驗法與試搬結果.md)。
8. **動到的檔**：搬 104（56 個換了夾，其餘只是前綴改名）、新增 1（`other/README.md`）、併掉 1（`map/tool-shell.md` 併進 `other/README.md`）；樹外改 20 多個。不改：`thinking/`、凍結的 UA、`map/history/`、`wf/ws/cmain/p9-wca-1214/`、`wf/HANDOFF.md`、別的線有未提交改動的檔。清單與先後在 [04](04-會變的與先後.md)。

## 三筆交件

| 筆 | 內容 | 前提 |
|---|---|---|
| 1 | speccheck 認「沒有檔頭的夾＝收納夾」與「`<夾>/map/` 是那夾的出處表」（新舊兩種樹都對） | 無；交前在 HEAD 跑一次，輸出要逐行一樣 |
| 2 | 改名＋搬＋改連結＋入口與兩頁新入口＋speccheck 預設路徑與 `names.tsv`、`allow-dup.tsv`＋install＋出廠系統提示 | 第 1 筆已交；整個 `proto9/spec/aos` 沒有別的線在改 |
| 3 | 安裝佈局第6條（條文），0.4.0 → 0.5.0，入口版號表與 `other/home/map.md` 各加一列 | 第 2 筆已交 |

install 必須跟改名同一筆：改名之後舊的 `cp proto9/spec/aos` 就抄不到東西。重裝公司這台不在這三筆裡：要等 wca 線的真頁面驗證收工、三筆都交完，照 [08](08-重裝這台要多做的.md) 做。

## 新名字

| 名字 | 他會在哪看到 | 來源 |
|---|---|---|
| `proto9/iface/`、`$AOS_HOME/iface/` | repo、裝好的樹 | ★ 他親口（「只留iface/。將命名統一為iface。」） |
| `other/` | `iface/other/` | ★ 他親口（「other/或啥的」），他也確認了收什麼 |
| `req/`、`aos-cmd/`、`ext-common/`、`hook/`、`wca/`、`webchat/`、`agent/agent-src/`、`agent/timer/`、`agent/aos-mcp/`、`agent/llm-self/`、`eca/eca-a2a/`、`other/home/` | 夾名 | 現成：就是原本的檔名（代號） |
| `map.md`、`agent/map/` | 各夾裡 | 現成：12-14 第 5 題的字；`map/` 是 `map.md` 照 STRUCTURE 變大的樣子 |

**我擬的新名字：0 個。** speccheck 不加新的檢查代號、不加新的設定字。第一層 7 個名字逐一對過節點底下現成的夾（表在 [01](01-整理後的樹.md)）：只有該合的六個節點介面同名，沒有 `ext`、`log`、`state`。

## 要問使用者的

**沒有。** 往 `$AOS_HOME` 加 `iface/` 這件照 user.md「一定先問」，窗口已用選項框問過，他選「可以，照這樣」（第一層 7 夾加 README）。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-整理後的樹](01-整理後的樹.md) | 頂層前後、換夾的對照、`$AOS_HOME/iface/` 第一層一覽、`--view` 會收的名字、給介面定義來源線的路徑 |
| [02-怎麼併](02-怎麼併.md) | 單檔升夾、出處表併法（含 `map/agent/`）、`other/` 收什麼與它的入口、撞名、入口與大檔拆不拆 |
| [03-規矩與用詞](03-規矩與用詞.md) | 被改掉的舊規矩與出處、入口要改的句子、用詞判準、安裝佈局第6條草稿與版號 |
| [04-會變的與先後](04-會變的與先後.md) | speccheck、install、樹外的檔與 grep 清單、開工前確認、先後 |
| [05-驗法與試搬結果](05-驗法與試搬結果.md) | 施工步驟、驗法、試搬量到的數字、最容易出錯的地方、這次沒做的 |
| [06-審查](06-審查.md) | 審查 agent 寫的：裁定一、二，必修 1～6，漏改清單 |
| [07-施工紀錄](07-施工紀錄.md) | 三筆的 commit、驗的結果、跳過的檔與要換的字 |
| [08-重裝這台要多做的](08-重裝這台要多做的.md) | 重裝公司這台時多做的：系統提示換字、核對 |

12-15 照 06-審查與使用者確認改了哪些：結論 1、4 換成「第一層只留節點介面、其餘全進 `other/`」（換夾 37 筆 → 56 筆，拿掉「小於 4 KB」判準）；01 的頂層表、換夾表、`iface/` 一覽、`--view` 名單，刪掉「proc：每個節點都是，等於全列」；02 的 `other/` 判準與撞名節；03 入口草稿第 7、8 條換成審查那段、補「已拿掉的不算介面，不開夾」；04 的 `names.tsv`、`allow-dup.tsv` 放第二筆、原話兩夾導航的「規範夾」、介面定義來源線的路徑；05 驗法加代號清單與 `iface/(base|…)` 的 grep；必修 3（跑著的 agent 存的系統提示）與必修 6（重裝時機）寫進 08；「要問的」改成已確認。
