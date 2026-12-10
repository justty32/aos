線 p9-iface-redo-1210 交給頂層的盤點：iface 夾與 iface-check 照現行規範重做，有三種做法、四題要使用者裁、能先做的清單（細節在同夾 盤點細節.md）。

← [細節](盤點細節.md)

## 結論

- **現況一句話**：`proto9/py` 的 6 個檔與 `proto9/iface` 的 `tool`、`tools`、`tools-cases` 全照 12-06／12-07 的舊細則做；只有 `iface/tooldef` 是照現行規範（tooldef 0.3.0）。agent-1207 執行期沒有叫它們，用的人只有 `install`、`install/test.sh`、`tool/test.sh`。
- **最大的三個缺口**：
  1. 叫法：規範是 `C iface check -t 3 /絕對/介面 /絕對/target`，還有 `timeout`、`rules`、`readonly`、`kind`；現在是 `iface-check --wait=3 A T`，其餘都沒有。
  2. 規則 5 的 iface 領域 meta（`optional`、`required`、`others`、`callable`…）完全沒做，壞的 `.aosm` 只提醒、不答 2。
  3. 等待：規範是一次 check 合計 3 秒、超過算「判不了」（2）；現在每支各等 3 秒、超過算「不合」（1）；另外還會往 stderr 印東西、照收相對路徑、不拿掉 `AOS_PROC_SELF`。
- **做法**（找過輪子：目錄驗證器有 Rust／npm 的，`jsonschema` 要編譯相依，都不合 aos 的規則 1～5；照舊用 Python 標準庫自己寫）：
  - 甲・最精簡：重寫 iface-check 補齊上面三個缺口，`kind`、`readonly` 先空；新做照 tooldef 的工具夾介面。
  - 乙・照規範做滿（**推薦**）：甲＋kind 出廠幾種、readonly 名單能加減而且記得住。
  - 丙・連依格式自動配：乙＋規則 2 自動挑程式；規範還沒有這條（第 176 段只是想法草稿），要先開規範線。
- **跟「物件具備哪些領域」的關係**：iface-check 的 `kind` 回答的就是「x 是不是一隻 agent／kernel」。第 340 段說領域以實際為準、meta.json 只是登記，所以 kind 要看登記還是看實際，是第 2 題。
- **要 agent-1207 配合的**：現在沒有。

## 要使用者裁的題

**第 1 題：iface-check 這次做到多大？**
白話：檢查器是用來回答「這個東西合不合那個介面」的程式。規範還寫了它要認得幾種常見的東西（例如 agent），讓人可以直接問「x 是不是 agent」。
例：做滿之後可以打 `iface-check iface check agent /home/你/.aos/K/kernel/procs/alice`，答 `ok`。
- 甲：只做「拿介面量東西」，`kind` 先空（打上面那句會答 `error: no kind "agent"`）。
- 乙（推薦）：照規範做滿，`kind` 出廠幾種（怎麼認看第 2 題）。
- 丙：乙＋依格式自動配（`.json` 自動交 JSON Schema 驗）；要先開規範線寫條文。
後果：甲最快，今天就完；乙多半天；丙要先排規範線，第 176 段原本定的是「先當想法草稿」。〔做法是我推的；三個選項的範圍都是規範已寫的〕

**第 2 題：認「x 是不是 agent／kernel」時，看登記還是看實際？**
白話：一隻 agent 有沒有 kernel 領域，它自己的 `X/meta.json` 會登記；但你第 340 段說過，可以悄悄變成 kernel 卻沒登記。
例：`X/meta.json` 寫 `{"ext": ["agent"]}`，可是 `X kernel ls` 叫得動。
- 甲：看登記（只讀 `X/meta.json`，不叫 X）。快、不碰 target，但悄悄變的認不出來。
- 乙（推薦）：看實際（對 X 叫唯讀的呼叫，例如 `X kernel ls`、`X agent status`），這些呼叫寫進 `kind ls` 與 `readonly ls`，人看得到。
- 丙：先看登記、沒登記再看實際。
後果：乙照第 340 段「以實際為準」；代價是要叫 target，算進 3 秒、target 沒在跑就答「判不了」。〔規範把認法交給實作；推薦是我推的〕

**第 3 題：舊的三支附屬工具 iface-ls、iface-test、schema-check 要不要跟著重做？**
白話：iface-ls 印出一棵介面會被怎麼讀；iface-test 拿一包好例子、壞例子跑一個介面；schema-check 是拿 JSON 檔當介面的那支。現行規範只在安裝佈局第2條點了它們的名字，沒寫它們該長怎樣；現在也沒人真的在用。
例：`iface-ls $AOS_HOME/iface/tools`（現在 install/test.sh 只量它回 0）。
- 甲（推薦）：只留 iface-check，三支連同 tool_lib.py、iface_lib.py 送 archive，安裝佈局第2條由規範線拿掉那三個名字。
- 乙：iface-ls、iface-test 照新叫法重寫，schema-check 送 archive。
- 丙：三支都照新規範重做。
後果：甲最省，`$AOS_HOME/bin` 少三支；以後要再做，照新規範重開。〔home 第2條是規範已定的字；推薦是我推的〕

**第 4 題：舊的 `proto9/spec/iface.md`（53 KB 的舊細則）重做完怎麼辦？**
白話：它裡面一大半是 schema-check 的 JSON 格式，其餘是 12-06 你定過、現行規範沒寫的幾條小規矩（例：`.aosmi` 多一個 i 剝一個、`.ifacei` 不內建、`.aosm` 的 `description` 鍵）。
- 甲（推薦）：整份進 `proto9/archive/spec/`；那幾條小規矩新程式照做、寫在它的 `--help`，另請規範線問你要不要補成條文。
- 乙：留原地，只刪 schema-check 那一大半。
- 丙：整份進 archive，那幾條不管。
後果：甲之後規範只剩 `spec/aos/` 一處；乙還得維護一份「不算規定」的檔。〔第 272 段「可以精簡的就精簡」、第 279 段「檢查器還照它做才留」是已定的；推薦是我推的〕

## 我打算直接定的（實作細節）

1. 新程式在 `proto9/py/` 原地重寫，不另開夾；`bin/iface-check` 就是規範說的 C，叫法 `iface-check iface check [-t S] /A /T`（字重了，但照規範的切法）；舊叫法不收（第 340 段）。
2. 另外收 `--run=no`（只比佈局）與 `--with=程式`（規則 2 用哪支），規範第1條准加、`--help` 寫明；沒給 `--with` 的可讀檔照舊當說明、只驗「有」（第 76 段乙）。
3. timeout、readonly 存在 `~/.aos/iface-check/`（安裝佈局第12條：放 `$AOS_HOME` 外面）。
4. 合計時間到了，整組收掉（介面那邊又叫一次 iface-check 的也一起收）。
5. 舊細則裡還照做的留著：連結走到底、系統說不是程式才落到規則 2、`.aosmi` 跳脫、`.ifacei` 不內建；壞的 `.aosm`、meta 照規範改成答 2。
6. kind 一種一個檔、放在檢查器旁的 `kinds/` 夾，多一種只加一個檔（第 336 段）。
7. 新 `iface/tools`＝工具夾，每個成員合 `iface/tooldef`（照 agent・原始碼的 `S/agent/tools/`）；`iface/tooldef` 字面跟上 0.4.0（量法不變）。

## 不用問就能做的（第二段現在就做）

- 照上面 1～5 重寫 iface-check：叫法、合計等待、絕對路徑、不印 stderr、拿掉兩個 env、規則 5 的 meta 與「介面寫錯」、`timeout`、`rules`、`readonly ls/add/rm`、`kind ls`（先空，等第 2 題）。
- 新 `iface/tools`；`iface/tooldef` 字面 0.4.0。
- `install`、`install/test.sh`、`tool/test.sh`、`py/README.md`、`iface/README.md` 跟上新叫法。
- 舊的 `iface-ls`、`iface-test`、`schema-check`、`iface/tool`、`tools-cases` 先不動也不刪，等第 3 題；做完列「可以送 archive」的清單。
