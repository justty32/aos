# `knowledge/aos/orgs.md` 的中文映照版，給人看；正本是 `knowledge/` 那份

> 正本：`proto8/knowledge/aos/orgs.md`，跟到正本 commit `8236c07f2`（正本這頁最後一次改動）。英文譯成繁體中文，鍵名、指令、路徑、程式碼、錯誤代號照原樣；每個標題前一行的粗體 `#/…` 是那一節在正本裡的尋址，別頁寫的 `aos/orgs.md#/…` 對的就是它。改請改正本，再照 [README](../README.md) 的做法跟上這份。

---

**`#/Orgs: who owns what in a workspace, and who gets the work next`**

# 組織（org）：工作區裡什麼歸誰、工作接下來交給誰

一個 org 是工作區 `wf/org/` 裡的一小組文件，那裡的每個 agent 都會讀：有哪些位子、每個位子管什麼、工作怎麼交接、東西放哪裡。

重點：

- org 不是 agent，也不是 daemon：它什麼都不強制、不選模型，也不掛上 agent。
- 一個工作區有不只一個 agent 時才用它；先把樹立起來。
- 範本是 `$AOS_HOME/templates/orgs/basic`：把它複製到 `wf/org`，回答九個選擇，填好佔位字，每個位子做一張卡片。
- 它不附 agent 定義：每個位子的定義都從一個 agent 範本做出來，再給一段短短的系統文字，指向它的卡片。

更多：`aos/orgs.md#/What is in the template`、`aos/orgs.md#/How to set one up`、`aos/orgs.md#/The nine choices`、`aos/orgs.md#/Orgs and kits`、`aos/orgs.md#/What an org does not do`。

**`#/What is in the template`**

# 範本裡有什麼

- `$AOS_HOME/templates/orgs/README.md`：org 是什麼、設起來的步驟、佔位字的表、它跟其他範本怎麼並排放。
- `basic/`：骨架。它的檔案就是 org 本身：入口 `README.md`（位子表、標準流程）、`places.md`（東西放哪裡、什麼可以寫）、`letters.md`（請求與回覆）、領頭者的卡片 `lead/README.md`，和一張空白卡片 `seat/README.md`。
- 一張卡片有四節：Duties（職責）、Read and write scope（讀寫範圍）、Handoffs（交接）、Model（模型）。
- `basic/CHOICES.md`：九個選擇；其他檔案用 `CHOICE n` 標出每個答案要寫進去的地方。
- `basic/extras/`：可選的部分（它的 README 說每一樣什麼時候值得拿、放到哪裡）：`system.seat.txt`、`site.txt`、`helper/`、`improvements.md`、`gates.md`。
- 範本是英文的；卡片用你的 agent 和你的使用者工作時用的語言寫。

**`#/How to set one up`**

# 怎麼設一個

照 `$AOS_HOME/templates/orgs/README.md#/orgs/How to use` 的步驟做；那裡才是依據，這裡只是大綱：

1. 把 `basic` 複製到 `<workspace>/wf/org`（`wf/` 必須已經存在，`wf/org` 必須還不存在）。
2. 回答 `wf/org/CHOICES.md`，然後把每個答案寫到檔案裡寫著 `CHOICE n` 的地方。
3. 拿 `extras/` 裡你需要的部分；最後一步做完後把這個資料夾刪掉。
4. 填好整個 org 只有一個值的佔位字（`<PROJECT>`、`<LEAD>`、`<TEMP>`、...）。`grep -rn '<[^>]*>' <workspace>/wf/org` 會列出還沒填的。
5. 從 `seat/` 為每個位子做一張卡片，並在位子表加一列。
6. 在工作區的 `AGENTS.md` 加一行，指向 `wf/org/README.md`。
7. 從一個 agent 範本做出每個位子的定義（用哪些：`$AOS_HOME/templates/README.md`），把填好 `<SEAT>` 和 `<AGENT>` 的 `extras/system.seat.txt` 放進它的 `system.txt`，設好腦，檢查它，再掛上它（`aos/agents.md`）。

**`#/The nine choices`**

# 九個選擇

每個 org 都在 `CHOICES.md` 回答這些一次；沒有一題有標準答案，那裡的每個選項都寫了什麼時候適合。

1. 領頭者是什麼身體（寫程式的 CLI，還是 agent-fsm）？
2. 位子是不是一直掛著？
3. 位子怎麼切？
4. 誰來 commit？
5. 工作怎麼由沒做這件事的人檢查？
6. 不是你做的改動，你怎麼處理？
7. 用完就丟的檔案和一個位子自己的筆記放哪裡？
8. 一個位子可不可以啟動下屬，或在閒著時改進自己？
9. 定義放在哪裡，是不是複本？

**`#/Orgs and kits`**

# org 與配給包

- 位子在 `wf/org/` 有一張卡片，而且會讀它。為了一件工作掛上的幫手是從配給包（`aos/kits.md`）做出來的，不讀那些卡片。
- 配給包的現場層（要回報給誰、語言、當地規則）來自 org：`basic/extras/site.txt`。
- 要用它，就自己做一個配給包：複製配給包的資料夾，把填好的 `site.txt` 放進它的 `system.txt`，就在角色那部分之前（`aos/kits.md#/Layers of a kit's system text`）。

**`#/What an org does not do`**

# org 不做的事

- 它的寫入範圍是一種約定：同一個帳號上的 agent 哪裡都能寫，也沒有東西檢查誰 commit 了誰的檔案。卡片應該寫明每個限制由哪一層負責：卡片的文字、工具裡的檢查，或作業系統。
- 它不在 `wf/org/` 以外建資料夾。
- 它不是工作流：某種工作怎麼做，留在 `wf/workflows/`。
