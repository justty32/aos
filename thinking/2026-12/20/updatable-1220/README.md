updatable 規範（proto9/spec/proc/updatable/，散文＋decl v2）寫好，程式跟上：agent 留一份「當初從原始碼夾拿的」當底、`src diff`／`src merge` 照 Debian conffile 三方比對、存檔讀不懂就不起且不覆寫；kernel、llm kernel、eca kernel、webchat 也合；兩個字名（`src diff`、`src merge`）等他點頭，llm kernel 幾個存檔讀不懂時還會蓋掉沒修。

# updatable-1220：proc/updatable 規範與程式

← [12-20](../README.md)｜進度 portable-updatable｜背景 [portable-updatable-1218](../../18/portable-updatable-1218.md)、[05-updatable](../../17/template-portable-1217/05-updatable.md)、[portable-1220](../portable-1220/README.md)

依據：他 12-17 裁「換版後接得上，加上跟得上新預設」、「跟上」要人叫才做；12-18 認 Debian conffile 三方比對（18/portable-updatable-1218.md:58）；12-20「點子清單能派就派，剩下都按推薦」；不做 mask；12-14「讀不懂就停下說一句、不覆寫、不做格式編號、不寫遷移」。

## 規範說什麼（英文頁為正）

- updatable＝過得了這夾的 requires；沒有標記。
- 換版後接得上：存檔讀得懂就接著跑；在、但讀不懂，就不起、log 一行點名那檔、檔不動，絕不當成「沒存」。唯一例外是 base/ext 原本就寫好的：清單讀不懂，這次照原始碼夾的跑、不覆寫。
- 跟上新預設：`X src diff` 只印、`X src merge` 才做。每一項看三份（底 b、原始碼夾現在 s、X 現在 x）：s=b 沒事或 `keep`；只有原始碼夾改了 `take`；兩邊改得一樣沒事；兩邊改得不同 `conflict`，留 X 的。merge 後每項的底改成原始碼夾現在的（跟 dpkg 一樣）。沒有底的舊 agent：一樣的沒事，不一樣的都是 conflict，merge 一次就有底。
- agent 的項目：`agent llm`、`agent llm-timeout`、`agent system`、每支工具、每個 hook、每層 ext 的每個名字（底就是 `ext-original`）。timer 每次起都照原始碼夾套，不算項目。

## 我定的（照前例，沒問他）

1. 「原本那份」放哪：放在 X 自己的本體、跟那一項同一個存檔（agent 是 `save.json` 的 `"original"`；ext 用現成的 `ext-original`），路徑照 portable 寫成 `$AOS_HOME/…`。前例是 ext-original 就放在 ext 旁邊；存值不存 hash，才印得出差在哪。
2. 版本握手：照 12-14 的裁定，轉正前不編號；「讀得懂就跑，讀不懂就停、點名、不動檔」就是 zlib 握手在 aos 的樣子。
3. 一個介面：一夾不拆（同 portable，fable 推薦）；要拆以後用 sub-check。
4. conflict 不停下來問：dpkg 非互動時預設留使用者的；原始碼夾那份用現成的 `S agent system` 等字讀。
5. 改了兩處舊規範：agent/hook.md「讀不懂存檔就從原始碼夾重來也算 init true」刪掉（照 12-14）；base/ext 的 `ext-original` 意思改成「從原始碼夾拿的：第一次起、每次 merge」。

## 驗了什麼

暫存 home（HEAD 加上本線的檔）跑 `proto9/test/run` 全部：2113 過、0 不過（fit 1612、updatable-follow 39、portable-move 26）。fit 表照實際：agent、kernel、llm kernel、eca kernel、webchat 合；測試用的裸 proc 與 X/agent、X/llm 這種面向夾不合（`src` 是頂層的字）。新 harness `updatable-follow`：三方比對每一列、沒底、讀不懂不起且檔不動、換 home 後每隻接得上。

## 還開著

- **要他點頭的名字**：`src diff`、`src merge`（放在現成的 `src` 底下，照 git 的 diff／merge；另一個選法是 `update`）。12-17 的 06 說呼叫名擬條文時再審。
- llm kernel 讀不懂時還會蓋掉或當空的：`outbox.json`（llmktell.py:43）；`hold.json`、設定檔、限額表是當空的起來（不蓋）；eca kernel 限額表沒查。
- 換 home 的測試是 `cp -a` 出廠 home，不是真的跑 install。
