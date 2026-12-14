精簡工人 D 的報告：common/user 01～03、data-files 兩份、conventions 01～02、wf/org 八份、advices 01～02 的內容精簡結果、LOST 清單、拿不準與整份過時候選。

# 精簡 D：common／org／advices（線 wf-tidy-1214）

← [README](README.md)｜交接書 [02](02-交接書.md)

照交接書只做檔內精簡；沒 commit、沒 add、沒新增或刪檔。`check_anchors.py wf AGENTS.md`：**無輸出、退 0**（原本壞的 CLAIMS.md:41 也不見了，不是我的檔造成的）。被錨定的標題全部原文保留。

## 每檔前後 bytes（前＝HEAD；org 六份另有別人未交的改連結，我疊在上面改）

| 檔 | 前 → 後 | LOST | 殘留歷史 grep |
|---|---|---|---|
| common/user/01-說話授權與記憶 | 12032 → 8445 | 27 | 0 |
| common/user/02-交接與收工 | 5758 → 4210 | 5 | 0 |
| common/user/03-討論紀錄與規劃 | 8129 → 7025 | 5 | 1（「inst-exec 第三版」，交代原話是在什麼場合說的） |
| common/data-files | 6364 → 6346 | 0 | 1（現在式「改成列」） |
| common/data-files-fmt | 6629 → 6605 | 0 | 1（現在式「語意改成」） |
| conventions/01-程式碼慣例 | 7239 → 7186 | 0 | 1（原話「當沒有舊版」） |
| conventions/02-導航index維護鏈 | 3178 → 3136 | 0 | 0 |
| org/README | 10165 → 9511 | 1 | 1（現在式） |
| org/places | 3670 → 3692 | 1 | 0 |
| org/chore/README | 6000 → 5651 | 1 | 0 |
| org/core/README | 6819 → 6621 | 0 | 2（現在式） |
| org/frontend/README | 5453 → 4804 | 1 | 2（還沒定的改名、現在式） |
| org/kb/README | 4136 → 3909 | 0 | 0 |
| org/lead/README | 5592 → 5253 | 2 | 0 |
| org/templates/README | 4177 → 3848 | 0 | 1（現在式） |
| advices/01-daemon信件kernel安全 | 6050 → 5981 | 0 | 0 |
| advices/02-範本工具知識庫 | 6192 → 6071 | 1 | 1（原條標題） |

## 刪掉的使用者原話（請逐條看）

都在 `common/user/` 底下。

1. 01「使用者專區的回信也算授權」節：「照推薦，第12題就放ws/tools。舊的信箱沒在用，刪掉。先不考慮手機。push/刪檔這塊也算。網頁和看板...先做網頁就好。就先只考慮家裏這臺。」，連同摘句「push/刪檔這塊也算」。推翻它的是 12-12 第 439 段（專區退場）、第 440 段（信箱寄出的信才算授權）。標題留著，因為 AGENTS.md 鐵律 2 錨到它；內文換成一句「專區已退場，授權來源見 AGENTS.md 鐵律 2」。
2. 01 push 授權：09-06～09-13 的「通通允許 push」「隨便 push」，連同「新 session 開頭問一次」的做法。推翻它的是 11-27「Push就是一律晚上十一點push」（同節本來就寫了「不用每個 session 開頭再問」）。
3. 01 出門／不在時：「出門後大小決策全由頂層先做…做錯可以改回來」。原檔自己標明這句是轉述、不是逐字；後來被 11-15「決策鍊改回去」收窄（「決策鍊改回去」留著）。
4. 01 留底節：「弄一個互動式的」（11-07 晚，桌面看板）、「問我的問題你直接放全景網頁」（11-14 午）、選項代號「q1:retire」「q2:update」。推翻它們的是看板 11-14 停用，以及 12-12 第 439 段（全景頁、專區退場）。節裡仍然有效的 11-23「蒐集算打雜…」「尤其是寫程式」搬到「codex 與等待」那節當出處。留底節的標題被 user.md:26 錨著，所以保留，內文只剩「被取代的原話不在這裡留底，要找就看 git log」。
5. 03 留底節整節刪掉（沒被錨定）：11-07 傍晚的「開個agent，各線把進度都交給他，然後這個agent負責將進度丟到桌面html，實時更新」「那個agent也會把進度匯總並做總結，但不匯報給你。你這邊就是有需要的時候再去看那個agent的進度匯總就好」。推翻它們的是看板 11-14 停用（「q1:retire」）。
6. 02 日誌節：「感覺這塊能優化...」「1+3+4」。推翻它們的是 11-17 待裁網頁 wf-5i 選 a（日誌停寫、凍結）。標題保留（有錨點），內文換成凍結後的現況。

## 其他 LOST（不是原話）與主要刪改

明細在 [14b](14b-精簡-D-明細.md)：都是 AI 寫的格名、節名、舉例、問句，或是跟著被刪的環境（`~/aos-home`、專區、terra、部長、`eca_main`）、沿革句一起被刪的。

## 拿不準（沒刪，原樣留）

- 01：「eca-aos 排 16:50」（公司 push）、「由一隻 agent 的鐘推一次」現在是誰在推、sol／agent-fsm 的分工兩處。
- 02：收工時由 eca-aos 查 knowledge-zh-md；三百行那條「eca-aos 的讀法【擬】」。
- data-files-fmt：kernel-owned／project-owned、跟 llmkit 對照的兩張表（設計理由）。conventions/01 全部指向 proto8。
- org：整夾（eca-aos、`subagent wake`、全景頁、`~/.aos/view/config.json`、frontend 擁有的 `aos-user/` 程式夾、README:85「別處寫『部長』在這裡是 eca-aos」）。
- 注意：這台公司 WSL 的 `~/.aos/user/` 其實還在（有 `config.json`、`done/`）。我照交接書，把專區當成已退場處理。

## 整份過時候選

- `wf/org/` 整夾：proto8 那一代 eca-aos 工作室，家機樹已經不在，12-14 地盤 `wf/ws/eca-aos/<位子>/`、`wf/ws/main/` 也刪了。還連著它的有 AGENTS.md、rules-card.md:71、user.md（工作模式、子 agent 模型）、aos-teams.md:11、aos-teams/07:67、user/03（已拿掉）、public/patch-and-commit.md:55,69、public/活樹旁邊.md:26。
- `wf/advices/01`、`02`：全是 proto8 程式的意見（proto8 的程式 12-04 之後沒再改），只有 advices/README 連著它們。

## 講地盤 `wf/ws/<上層>/<名字>/` 的地方（沒改寫）

org/README:5,7,45,52,63,69；places:5,16,26,33,38；chore:23；core:5；frontend:5；kb:5,7；lead:5,7,19,31；templates:5,7。其中 kb:7、templates:7 的「地盤與筆記在」、lead:7 的 `wf/ws/main/`，在 12-14 刪 wf/ws 之後已經不對了。

## 清單外看到要改的

- user.md:26 還寫「留底在 user/01」，可是那節已經沒有內容；分檔表的 03 那列還列著「已被取代的原話（留底）」；「wf/user」那列還寫「有專區的機器照舊寄專區」「沒有專區放 wf/user」；子 agent 模型那格還引用專區的「q2:update」。
- tidy/content-trim.md:58 說月摘要照「user/02 日誌怎麼寫」做，可是那節現在只寫凍結後的現況。
- aos-teams/07:67「沒寫的寄 eca-aos」、aos-teams.md:11「分工見 wf/org」：等 wf/org 的去留定了再跟著改。
