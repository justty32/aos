status-pictures-1221：點子 5 第 3 步——agent 真的生圖、看圖、修圖，量出生圖能做到哪，寫進手冊 pictures.md 一段；結論是文字仍為預設，生圖只當給人看的那一張。

← [日索引](../README.md)

依據：alt 轉派（他 12-21 同意）；規劃 [ideas-plan-1220 fable.md §2](../../20/ideas-plan-1220/fable.md) 第 3 步，前兩步見 [tree-draw-1220](../../20/tree-draw-1220/README.md)。

## 怎麼試

- 暫存樹 `scratch up --line status-pictures-1221`；`src/fsm-image-gen` 抄一份，`agent/llm` 改成直叫活樹的 llm-proxy（`--model smart-and-can-draw-image`，`openai-image-gen`、`chatgpt-gpt-luna-low`、訂閱那條、一次一張）。活樹只被叫 llm，別的沒碰。
- 同一隻 agent 連著 `agent say` 七次（history 帶著前面的圖）；每張我自己用看圖讀一遍，對照給它的文字。

## 七次

| # | 要它做什麼 | 秒 | 結果 |
|---|---|---|---|
| 1 | 3 個節點的狀態圖（r、drawer、h1，停著的灰、底下一行警告） | 54 | 全對：字、顏色、上下關係 |
| 2 | 10 個節點的架構圖（root 下 llm-proxy、repo-aos 4 隻、user 2 隻；紅框、3 條虛線箭頭） | 75 | 字全對；**結構錯**：llm-proxy 畫成 repo-aos 與 user 的父 |
| 3 | 只用文字，逐行對照檢查第 2 張 | 43 | **抓到**那個錯，其餘說對 |
| 4 | 照第 3 次的結論重畫 | 71 | **還是錯**：repo-aos 改掛 llm-proxy 底下，user 掛 root；alt 多一條箭頭（共 4 條） |
| 5 | 同第 3 次的話，再檢查 | 50 | **沒抓到**，答「No mistakes」 |
| 6 | 我點名兩個錯，並把排法寫死（第二列由左到右 repo-aos、user、llm-proxy，root 只拉三條線，箭頭恰好三條） | 87 | 全對 |
| 7 | 16 列的狀態表（名字、pid、狀態、鐘，含一個「translator(翻譯)」） | 100 | 64 格逐一對過全對，中文也對 |

用了 7 次（預算 10）。每張 png 約 0.9～1.3 MB、1536×1024。第 7 次 ledger in 14722（history 帶著前 5 張圖一起送）、`image_gen` 的 image token 6144。

## 結論（誠實版）

- 字已經不是問題：7 張裡沒有一個字錯，16 列 pid 也對。舊印象「生圖會把字畫壞」這次沒出現。
- 錯在**結構**：誰是誰的父、線從哪拉到哪、箭頭幾條。10 個節點就錯，修一次還換一種錯。
- **自己檢查不可靠**：同一隻畫的檢查，第一次抓到、修完後說沒錯（其實有兩處）。檢查要叫的那一方自己看圖，逐項對照原文。
- 修圖要點名錯處、把排法寫死（哪一列、左到右的順序、幾條線）；只說「修好」它會換一種錯。
- 成本：每張 50～100 秒；同一隻連畫，history 帶著每張圖，輸入一直長；不相干的圖換一隻新的。
- 能做的：給人看的一張（簡報、說明頁、狀態快照），在文字版做好之後。不能做的：要 diff、要機器檢查、要常更新的圖——那些仍是文字（ASCII／SVG，`tree-draw`）。pictures.md 開頭「文字為預設」不變。

## 交的

- `proto9/install/handbook/pictures.md`：檔頭一句與開頭那段改成「文字為預設、生圖只給人看一次的那張」，檔尾加 generated images（when、ask、check、fix）；`readme.md` 的 pictures 那行補「何時、怎麼叫生圖」。5992 B。
- 進度 status-pictures：三步都做完，條目刪掉（pictures.md 隨下次換版裝進 doc/handbook/）。
- 圖：/tmp/aos-openai-media-1000/ 我的 5 張已刪（另兩次只回文字）；暫存樹收掉、刪了；開工與收尾的 pgrep 比過，活樹一台不少，我起的一台不剩。

## 怎麼驗

- 兩份 diff 逐行看過：跟給 sol6 的字一字不差，沒動別處。任務書把原檔第 1 行誤當兩行（檔頭句與「Never generate…」其實同一行），sol6 拆成檔頭句、空行、新段，合理，收下。
- `end-check`：這條線的檔沒問題（只印出別線的 ext-register-1221 README 超 8 KB）。

## sol6

goal set＋say 兩次（寫 pictures.md 約 9 分鐘、改 readme 一行約 5 分鐘），逐字照任務書，沒夾帶別的改動。
