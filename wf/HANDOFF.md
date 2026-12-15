# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 16:10（公司 WSL）——`alt` 下班前交接，換版在即

寫的人：`alt`（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。我只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable），子 agent 不交件、我用 `commit-request` 交。**他 17:10 下班。換版會停掉我，起來後要他叫我才接著做。**

**授權與邊界**：17:00 前推一次（先 fetch、能 fast-forward 才推、不 force；只有 `main`）；那之後再推要先問他。**換版走正規那一行**，他本人在樹外的一般終端機打：`aos9down && rm -rf "$AOS_HOME" && ~/repo/aos/proto9/install/install "$AOS_HOME" && aos9up`（`~/aos9/mnt` 掛著，前面先 `fusermount3 -u ~/aos9/mnt`、後面掛回）。他 16:20：「難道不是走正規更新流程嗎？…你搞這麼一坨，路人根本不會想用我們的」——[`reswitch-1215`](../thinking/2026-12/15/reswitch-1215/README.md) 那一大段是窗口自己的檢查，**不要再叫他貼**；要他做的事只給正規的一行。真頁面每一回送話要他當場放行。往 `$AOS_HOME` 加東西要他確認（今天他同意了 `wcreload.py`、`ecaagy.py`）。那家網頁聊天服務的主機名、網址、公司名、對話內容不寫；環境變數、金鑰、conf 的值不印；只 kill 自己記下的 pid。

**換版後他叫我時，依序做**（16:12 已推 99 筆；之後的 commit 沒推，再推要先問他）
1. **先起 `wca-maigpt`**（他 16:13 在問「他在哪」，最先做）：照 [`28a`](ws/cmain/p9-wca-1214/28a-起它與驗活.md)，原始碼夾 `~/aos9/persist/src/wca-maigpt`（先 `mkdir -p ~/aos9/persist/src`），驗活不送話，加四支工具 `mail_ls`、`mail_show`、`mail_send`、`now`，告訴他怎麼跟它講話；第一句他自己問。
2. 起一隻 agy（Argon）的 eca：照 [`eca-agy-1215/03`](../thinking/2026-12/15/eca-agy-1215/03-怎麼起一隻.md) 第 3 步（`H=$AOS_HOME`，原始碼夾 `~/aos9/persist/src/eca-agy`）。我跟他說的預設：掛 root 底下、名字 `argon`、cwd `~/repo/aos`，他沒反對。對它 `eca open` 會回錯（沒做畫面），用 `agent ask`。
3. 把 `~/webchat-maigpt` 搬進 `~/aos9/persist/src/`（他：「webchat-maigpt也搬進persist，換版後一起做」）：步驟單 [`persist-move-1215`](../thinking/2026-12/15/persist-move-1215/README.md)——**16:20 已在暫存區小樹實跑過五步與退回**（沒驗：真分頁重新接上、同一個埠重開）；W 是 0 段走主線（`kernel rm --kill` → 搬夾 → 同名 `exec --name`），有段就走退路（停樹改名單）否則段會丟。放在 `persist/src/` 的原始碼夾，`agent/llm` 那行要寫絕對路徑（出廠的是相對路徑，搬出去會斷）。注意第 1 步的 `wca-maigpt` 指著 W 的根：W 的根被刪掉重建，順序上先搬 W 再起 wca 比較乾淨——**若他不急著玩，就先做第 3 步再做第 1 步**；他急就先起 wca，W 的搬家留到沒有段的時候。
4. 套 `~/.aos/scratch/home-ref-1215/step1.patch`（16:01 在 HEAD 上 `git apply --check` 還過）、交件、用正式 commit 重跑 A、C、E（[home-ref-1215](../thinking/2026-12/15/home-ref-1215/README.md)）。
5. experiments 的刪除補丁（`~/.aos/scratch/experiments-tidy-1215/tidy.patch`，只含三組測試樣本）審過再交；那支假 llm 有人在用（`proto9/tool/lualib` 的軌跡功能與範例），刪不刪要問他；相容分支另出一份補丁。

**等他回的**
- **他 16:10：「不要在~/底下亂放東西」**——這台自己的原始碼夾一律放 `~/aos9/persist/src/<名>`（[user.md](workflows/common/user.md)「這台自己的東西放哪」）。這個位置是我推的，他還沒說對不對；已在 `~/` 的 `~/webchat-maigpt`（W 的原始碼夾，root 的名單記著這個絕對路徑）要不要搬、他點頭才動。
- **llm 設計的 `$AOS_HOME` 清單**（淨增 3 個範本夾、4 個程式檔、1 份條文，減舊的直連程式；表在 [06 第 6 分檔](../thinking/2026-12/15/gpt-image-1215/06-重排-介面三版/06-清單施工驗法.md)）。他確認才從第一步施工。
- agy 的 eca 常駐合不合那家的條款，請他自己確認；畫面要不要做。
- `~/aos9` 真改名挑哪天（要他在座）。

**各線現況**（細節在 [`progress.json`](progress.json) 與各夾 README）
- **llm 介面三節＋兩條路**（`gpt-image-1215`）：他的框架在原話第 714～718 段。設計 06 已收內部審查 07、gpt astra high 08、Argon 09（`527e514ee`）。直連三支叫 `openai-*`；**設計與體系裡不出現任何一家服務的名字，只准當範例**。「哪個 llm kernel」由起 fsm 那行 `kernel exec --env AOS_LLM_KERNEL=…` 給，不放殼設定檔。五步：一（fsm 指 llm kernel、能力名、純文字）、二甲（條文）、二乙（直連改名拆開）、三（收圖搬成擴充 `image`）、四、五（生圖）。
- **exec／req**（`exec-req-1215`）：思考線寫完。動作只有跑與請求；要收的是「登記一行」的寫法（五個位子各寫各的）。下一步派 fable 擬小規範、另一隻審。三題我說照推薦走，他沒反對。
- **experiments 轉正**（`experiments-audit-1215`）：「照建議分兩段做」「六題都按照推薦」。第一段的規矩在[程式碼慣例](workflows/common/conventions/01-程式碼慣例.md)（動到 agent-1207 的檔：300 行內、一行 200 字元內、不抄第二份、註解不寫出處）。轉正後的夾名要我擬了送審。第二段跟 `~/aos9` 搬家同一次換版。
- **wca**：0.4.2 交了，真頁面第三、五回全過。沒驗到的三樣記在 progress。
- **fsm**：毛病修了五條半；4 與 8 的另一半要改規範，跟 llm 那五步一起排。
- **proxy**：他定「proxy不啟用」，`proxy-agy` 他砍了；`~/repo/llm_proxy` 工作樹留著那隻寫的草稿（沒 commit），沒人動。
- **先放著的**（他說的）：maigpt 與網頁聊天程式搬私有 repo；昨天留下的特殊 sleep 第 1、3、4 步、開場必讀瘦身、p9ft 說明頁、教學頁。家機還沒換版。

**今天學到的**
- 他排的框架別換成自己的：「三種」是規範的版，不是程式名；計畫別繞過體系已有的東西；體系不認得後面是哪一家服務。
- 他收回一句話時，先確認收回的是哪一半。今天把「那沒事了」當成整句撤回、沒派人做 eca，被罵。
- 不擺選項；計畫的後果別當「順便告知」。交給外面的模型審，真的抓得到內部審查漏的（Argon 抓到殼設定檔會讓測試樹打到活樹）。
- 改程式交件前另派一隻審；沒審過的改動不趕在換版前進 main。
- 舊測試腳本不在 repo，各線從 git 歷史抄到暫存區跑。原話只逐字記深聊（今天記到第 718 段），決策寫進濃縮版的總結。

上一條（12-15 15:10）在 git 歷史。
