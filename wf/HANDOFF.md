# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-19 晚（家機）——main（窗口）收工前

寫的人：家機的 main。回覆繁中，白話、短，先講結論。他今天火氣大過：照前例能定的自己定（C、Unix、plan9），舉例站在「宣告＋程式＋規範三位一體」那層。派工照 user.md 新規矩：fable 規劃完離場、opus 帶隊、sonnet 做事，普通小任務也一樣；任務書寫明檔與段落，大檔先 grep。

### 授權與狀況
- 每週額度 12-19 傍晚重置，他說可以派。19:30 前收工（之後美國高峰）。不 push（家機 23:00 例行照舊）、不換版（等他說）。
- 他授權過的刪除都做完了（舊 tg 狀態夾）。

### 今天做完的（都在 main，沒裝）
- **.decl v1 前五步**（70b97f3f0…057d3d86d）：.iface 退場、include／at／操作鍵／--claims、req ext proc 三份 decl.json、--check 當連結器、timer 試搬（70 條：留 49、搬 impl 8、拆 5、成形狀 8；要守的規範只少 6%）。版號要帶一律 `名字-x.y.z`；精簡逐條分實作面與通用共識。第 6～8 步等他點頭。說明頁 artifact https://claude.ai/artifact/CNsPL1KYk7744Q9s76oKJq 。
- **tg**：做成使用者節點底下的 proc `tg`，整套搬到 `~/repo/aos-private/tg`（aos 刪掉 bce23aff3），活樹已換、他手機試過 OK、舊夾刪了。管家的 shell 與 user 上的 hook mail_copy 還連 aos repo，換版後照 aos-private/tg/setup.md 換。tg-line 其餘題（〔待看〕或不出聲、舊按鈕、attention 與翻譯員、提示兩格）還沒問。
- **大小規矩**：程式檔加 8 KB 上限（0120252dd），動到才拆。
- **token 調查**（thinking/2026-12/19/token-cost-1219/，a7d4ea0f2）：貴在做法不在程式、不重寫；他裁四題（da1feadfd）。
- **工具箱**（1f36051b2）：wf/tools/scratch up|down、codemap、end-check、proto9/test/run（382 項）、wf/ws/{main,impl,keep}、AGENTS.md 17→7 KB（歷史在 wf/agents-history.md）。
- **spec-zh**：英文為正、工具 wf/tools/spec-zh 產中文（預設直接叫 sol，提示加「用白話」，名詞表他說先不管）；收了 8 頁。
- **spec-translator**：常駐 fsm（sol、無工具、ns：只看自己＋安裝＋llm-proxy 的 llm/.sock、不連網、128M、1 CPU、compact_at 40000），活樹已起（repo-aos 底下），源在 aos-private/spec-translator。`spec-zh gen --via <根>` 用它。
- **eca-kernel 第 1～7 步＋插話做法 A**（1d9bbf45e…ef192c6f6、e14feb1b6…6cb93f03f）：假 CLI 整套全過、舊 eca 回歸 505 過、真 haiku 幾次小呼叫過、獨立審查四個小毛病修了。等換版；第 8 步上活樹照 proto9/install/docs/05-eca-kernel.md（根寫 ~/aos/run/root，家機是 ~/aos/run），要他說。沒帶 AOS_ECA_KERNEL 時 eca 跟以前一樣，所以只重裝也安全。兩題他裁（先只量、先不自動收）。
- **eca 線新名字待他點頭**（計畫表外的）：`X/eca/interject/`（`<id>.json`、`<id>.taken`、`closed`）、規範標題「中途接進正在跑的一輪」、帳本鍵 `measured`、`X/eca/slot` 的鍵（state number since cli how kernel pid start）。
- 兩頁 eca 中文已用 spec-zh（sol）重產；連結字 implementation 沒翻，名詞表他說以後再說。

### 收工後（12-19 晚～12-20 凌晨）
- 他運動回來口述 aos 三層，逐字記成原話第 723～726 段。走正規調查：opus 帶 sonnet 寫簡報，fable、astra 各想一份，opus 審成 review.md，都在 thinking/2026-12/19/layers-1219/。
- 他裁了兩題：kernel 是一族（管某種資源的 proc，共同介面是佇列、限額、帳本）；eca 的 token 先不歸 token kernel 管。
- 明天他要決定派不派兩件小事：暫存樹用假模型疊兩層 llm kernel；「愈用愈順手」小樣（an.py 收進 repo，挑一項重複的事做成工具）。派就照 opus 帶隊、sonnet 做事。
- 23:39 照例推了 main；之後本機還有 3 個小 commit，明晚 23:00 一起推。

### 等著的
- **共用小工具**（原子寫檔與 json、時間與 log、限額模組）：他勾了，等 eca 線收完再派（明天）。
- **kernel 的 bug**：`--ns` 起源夾時 `.exec` 是符號連結會被 bwrap 拒（spec-translator 先用 5 行 python 的 .exec 繞過）；修在 proto9/lib/proc/ns/kernns.py `_needed`，那檔 11.7 KB 要先拆，另開一件。
- **換版**：eca-override、eca-kernel、插話、.decl v1、工具箱都要換版才在活樹生效；換版要他說。換完：活樹各本體跑 `aos decl --check`、管家 shell 與 mail_copy 改連安裝、eca-kernel 上活樹（步 8）。
- 舊題：eca-override 外寫到的東西要不要刪（~/.claude/projects 四夾、~/.claude.json 一筆、~/.gemini 兩段、/tmp/tmux-1000/aos-eca-62696b0131）；公司機 llm-setup；think-1219 其餘。
- ~/aos/scratch 底下各線的夾（eca 那兩夾約 1 GB），沒行程在用就可以清（scratch-sweep）；機器上留一個空的 aos-eca.slice。
