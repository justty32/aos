這份是 decl-require-1220 的審查：fable、astra 的事實對過規範與程式，兩份合成一套，給第一步、v1 的去向與留給他的兩題。

# decl-require-1220 / review

← [README](README.md)｜[words](words.md)｜[fable](fable.md)、[astra](astra.md)

路徑從 `proto9/` 算，另註的除外；每條都 grep 過。

## 結論

1. 兩份都照他的 `{envs, requires, use}` 補，沒拿別套取代。共識：spec 出題、拿任一物件來跑、只有人下指令才跑、沒在跑＝不符合、include／`at`／`--claims` 退場。
2. 錯的少：fable 用 `$AOS_x` 頂 directive，撐不起他的 `envs`；astra 的 `use` 走 PATH，自相矛盾。astra 說「v1 寫入端會清 `.decl/`」是真的。
3. 九處分歧都照前例定掉（§3）。
4. 第一步：scratch 裡兩支小腳本＋幾個題目夾，不動 v1（§4）。
5. 留給他兩題：v1 的 `calls` 去哪；會動東西的檢查放哪（§6）。

## 1. 事實

**對的**
- `clear()`（`lib/base/aosdeclfile.py:83-100`）刪 `.decl/` 裡不以 `.` 開頭的 `*.json`；`aosdeclw.write_all`（`aosdeclw.py:127`）啟動時叫它，叫的有三處：`lib/proc/procown.py:85`、`lib/proc/kernel/kerntop.py:77`、`lib/agent/agentdecl.py:63`；規範同（`decl.md:103-120`）。活物件的 `X/.decl/` 裡人放的檔，重啟就沒了。（brief 寫的 `proclib.py:138-146` 已搬到 `procown.py`。）
- v1 的 `at` 把字插在鍵的第一個字後（`decl-include.md:51`），astra「at 是呼叫前綴」對；fable 改成換物件，要面向夾開 `.sock`（`ext/aspect.md:58-60`），它自己有寫。
- proto8 `aos-exec` 認入口、stdin 原樣給入口（`proto8/cpp/aos-exec/docs/01-用法.md`）；proto8 沒有 `aos-inst` 命令列（`proto8/docs/NORMS/06-…md:7`）；`install/install-bin:6-7` 兩個都沒裝。
- 其餘查過都對：later.md 的整字替換與「檔裡相對路徑從檔所在夾算」（`spec/base/req/later.md:28,53`）；`AOS_IFACE_DEFS` 先於 `$AOS_HOME/iface/`（`decl-include.md:31`）；`.cost` 先於宣告（`aoscost.py:1-5`）；`aos call` 先看宣告（`aoscall.py:1-3`）；`aos help` 在 X 不收請求時從宣告印（`aoshelpobj.py:1-5`）；timer 啟動時從 decl.json 讀 usage（`timerdecl.py:1-4`）、2107 byte；`aos req` 連不上 126、沒入口 127（`spec/base/cmd/req.md:35-36`）；help／cost 各等 2 秒（`spec/base/impl.md:11,18`）；astra 引的 N-45 無誤。

**錯或不全**
- fable §1「照 `$AOS_x` 整字替換」：later.md 只換 `AOS_` 開頭的名字（`later.md:28-29`），他 `envs` 裡自取的名字（astra 例的 `WORD`）在 argv 裡用不到。later.md 那套也不叫 directive；「指示詞」是 proto8 N-45 的名字。
- fable §2 `--check O [S]`：v1 第二個位置參數是 `[words…]`（`spec/base/cmd/decl-check.md:11`），舊呼叫會被默默讀成 spec。
- fable「127／126 看得出連不上」：runner 起不了程式也退 127／126，分不出是誰的。小。
- astra 的 `use` 照 `execvp` 找 PATH，下一句又說「不從 PATH 碰運氣」；例子 argv 的 `"aos"` 也靠 PATH。
- astra「點檔也算」：v1 讀者跳過點檔（`decl.md:25`），寫一半的暫存檔也是點檔（`decl-detail.md:79`）。

## 2. 對他的原話

沒有一份換掉他的設計。要標的三處：
- fable 第一步不做 directive、拿 later.md 頂上（§3 表 §7-7），等於先換一套。它標了「要他說一聲」，不必問：他的詞指 N-45。
- fable「第一條不過就停」：結果一樣，但字面不合他「每個.json都要比對」。
- fable 加 `S/test/`、astra 留一張呼叫表：都在「應該也只需要這個」之外，雖不在 decl.json 裡，仍要他點頭（§6）。

## 3. 合

**一樣的**：只認三個 key，`requires` 必填可空，不認得的忽略；四處 `decl/`→`decl.json`→`.decl/`→`.decl.json`，都算、不覆蓋；夾只看直下一層；一份都沒有＝不符合；壞檔＝那份不符合，其他照查；環境 呼叫者 < `AOS_OBJ`／`AOS_SPEC` < 檔的 `envs` < 那條的 `envs`（make 的層次）；`AOS_SPEC`＝題目夾；stdin 接空；明下才跑、不關籠、出題者自負（`make check`）；X 沒在跑＝不符合、不替它起、保留原碼（`systemctl is-active`）；不要名冊，include 變一條跑子檢查的 require；退出碼 0／1／2；報表一行一條、TAB 分。

**分歧，定了**

| 題 | fable | astra | 定 | 為什麼 |
|---|---|---|---|---|
| directive | 先 `$AOS_x` | N-45 | astra | 他的詞；只一套，免換兩次 |
| 誰解 | runner 全解 | 檢查器解好再送 | 檢查器解 `$ref`，其餘交 `use` | N-45「每支只解自己讀的格」：`$ref` 要知道檔在哪，只有檢查器知道；字串陣列接不接看格，只有 runner 懂 inst |
| 繞圈 | 同一對再遇到算過 | 算不過 | fable | `AOS_MT_BUSY` 重入就用預設、不報錯（`spec/base/main-detail.md:111`）；C 的 include guard。算不過會讓互相要求的兩份永遠沒人過 |
| 不過就停 | 停，`-k` 全跑 | 全跑 | astra | 他「每個都要比對」；編譯器報全部錯 |
| 命令 | `--check O [S]` | `--check X --spec Y` | astra | 不改舊位置參數的意思 |
| 點檔 | 不算 | 算 | fable | shell glob、`/etc/*.d`、v1 讀者都跳 |
| 預設時限 | 無 | 每條 2 秒 | astra | aos 自己的 2 秒、Unix `timeout`；巢狀子檢查要寫大 |
| `use` 怎麼找 | 相對檔所在夾 | PATH | fable | `later.md:53` |
| runner 名 | `aos-inst` | 新 `aos-exec` | `aos-inst` | 他自己問了；proto8 的 aos-inst 就是「跑一張單」，`aos-exec`／`aos exec` 已有兩個意思 |

「無.的優先，資料夾優先」也能讀成兩個夾先；全跑時只影響報表順序，不問。

## 4. 第一步

`wf/tools/scratch up --line decl-require-1220` 的暫存樹，不進 `proto9/lib`、不改規範：
1. 兩支小 Python：`decl-check X --spec Y`（收四處、驗格式、解 `$ref`、疊環境、每條起一次 `use`、時限、報表）；`aos-inst`（讀 stdin 一行 JSON，陣列＝argv，物件認 `argv`、`envs`、`cwd`、`timeout_ms`；解 `$env`、接字串陣列；原碼回傳）。
2. 題目夾：astra 的 help＋state；timer 3～5 條，含一條子檢查；一對互相要求的 Y、Z 試繞圈；四處各一份、末夾一份壞檔，核順序與總碼。
3. 對四個跑：帶 timer 的 agent（過）、kernel（不過）、停掉的 agent（126／127）、普通夾。
4. 記：題目幾 byte、timer 8 條形狀規則蓋到幾條、一次多久；`use` 換成只把單寫進檔的假 runner，看送進去的長什麼樣。

他可以在 scratch 自己改題目、換 X 玩。

## 5. v1

第一步全不動。之後：

| v1 | 去向 |
|---|---|
| `calls`；`aos call` 選側、`aos help` 離線、timer 讀 usage | 看第 1 題 |
| `cost` | `.cost`，已有且已優先；兩份同意 |
| timer 70 條 | 形狀 8 條變幾條 require；散文 49 條照留；「最多晚 1 秒」看第 2 題 |
| include／`at` | 一條跑子檢查的 require／把字寫進 argv |
| `--claims`、clash、unresolved、鍵首字規則 | 退場 |
| `.decl` 寫入端三處 | `.decl/` 當題目位置之前要先停或改名：否則重啟清掉人放的題，留下的 v1 檔沒有 `requires`、一律不符合 |

## 6. 留給他

1. **v1 的 `calls`（usage、help、args、cost）去哪？**
   - A 整個退（fable）：`aos call` 只看檔，兩側都答就請人明選；`aos help` 不再替沒在跑的印；timer 的 usage 另放一檔；寫入端三處拆掉；decl 規範約剩 1 頁，1313 行換成兩支小程式。
   - B 另存一張展開好的呼叫表，換名字、不叫 decl（astra）：離線 help、選側都留；表的讀寫與一半 v1 規範要繼續養；「不需要這麼麻煩」只做一半。
2. **要改東西、等時間才驗得了的（timer「最多晚 1 秒」「名字不回收」）放哪？**
   - A spec 夾裡另一個 `S/test/`，同格式，明下才跑（fable）：別人的實作也能拿來驗；但 spec 夾裡開始有會寫東西的指令。
   - B 留在 `proto9/test/`（astra）：spec 只放只讀的題；行為測試只驗官方實作。
