# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-20 上午（家機）——main（窗口）整理

寫的人：家機的 main。回覆繁中，白話、短，先講結論。他要「事情盡量交給 agent 做，你就負責跟我交流」：每件派 opus 帶隊、sonnet 做事（小事也一樣），窗口只跟他講話、驗收、改進度。

### 授權與狀況
- 不 push（家機 23:00 例行照舊；現在本機比遠端多 20 多個 commit）。
- 他授權的刪除都做完了：proto9/tool/tg 空殼、eca-override 的樹外雜物（~/.claude/projects 四夾、~/.claude.json 一筆、~/.gemini 兩段對話與四個 log）、暫存夾。
- 換版要給他「正規那一行」，不疊卸掛載那些；他要在普通終端機手打（Claude Code 殼不能跑；從 main 畫面複製會起 wl-copy 擋住 aos-shutdown）。

### 今天做完的
- 換版到 c2710b86d；管家 shell 與 mail_copy 改連安裝（aos-private c307764）；verify-1220 與 argon 驗完等換版四條。
- eca-kernel 第 8 步：起了 proc eca-kernel（root 底下、limits.json 照說明頁），但他問「爲啥root kernel要有aos eca kernel」後選「先停，併進 kernel 一族」：.zshrc 那行拿掉，沒有 eca 用它。
- 共用小工具三項（aosfile、aostime、aoslimit）、ns .exec 連結 bug、attention 數字、chores、過時進度 17 條照表改（659dc47bb）。
- notify-miss：main 的 agent llm 那行指著舊 lib/agent-1207，信從 12-17 起沒送進畫面；窗口已 llm set 改正、清掉卡住的 18 則，自測跳進畫面了；peek 說實話的修正等換版。
- llm-proxy 照他的點子加了 before_call hook：上游沒起就自己起 litellm、等 240 秒再送（它自己做的，在 ~/repo/llm_proxy）。
- decl-require-1220：正規調查（收料 → fable、astra 各想 → opus 審）＋原型。他的裁決在那夾 README「他的裁決（12-20）」：{envs, requires, use}、use 預設 aos-inst、四個位置照順序、v1 calls 整個退場、會動東西的檢查放 spec 夾 test/、只看退出碼是硬條件（要別的題目自己包一層，管線也是）、變數 AOS_DECL_CHECKER 與 AOS_DECL_BUSY（中途選過 BEENS 又改回）。

### 等著的
- 他玩 decl 原型；順了就派人寫進 proto9/spec、退 v1（三處清 .decl/ 的寫入端要先停：procown、kerntop、agentdecl）。
- 下次換版帶的東西列在進度 next-reinstall；換完 spec-translator 的 python .exec 可改回連結。
- 舊題：公開 aos、user 線搬 Windows、公司機 llm-setup、tg 小題、他「先記下來」的規範題、old-ideas 兩堆。
- 共用小工具第 4 項 aosargs 沒在這次範圍（toolbox 條目）。
