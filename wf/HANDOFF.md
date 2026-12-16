# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 下午（公司）——`alt` 第三次 compact 前交接

寫的人：`alt`（`~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。

**push**：使用者「今天一律16:57推」。已排一次性 cron 16:57 `git push origin main`（session 內，compact 後用 CronList 看還在不在，不在就重排）。現在沒推的：ce5ec3683（impl 規範）、f322bf89f（agent-1207 照宣告）、本交接。

**規範現況**：`proto9/spec-new` 英文正本、`proto9/spec-zh` 中文，佈局一樣。已搬 spec/ base/ proc/ llm/ agent/（含 eca、wca），新增 **impl/**（實作規範：主線＋py/、cpp/，300 行、一行 200 字元、文件 4/8 KB；檔頭第一行也守 200、註解引用寫標題）。連結檢查 `/tmp/claude-1000/s/950370115448/scratchpad/linkcheck.py <樹>`。還沒搬：webchat 等其餘 iface。

**今天下午已定、已做**
- 05 待裁全部問完（`thinking/2026-12/16/spec-en-1216/05-待裁-agent-eca-wca.md` 最後兩節）：fresh 改 restart；**eca／wca 照自己宣告**（清單寫了就算、跑著可 ext add／rm、不看 llm，功能失效自負；base「物件具備領域」補「登記隨物件自己、沒人檢查、以後另有規範」）；含糊句照建議；eca-a2a T 從投入算、接連幾輪接到閒（人問的也接）。commit 6f70ed111。
- agent-1207 照上面改完（opus），已裝進 ~/aos/home/lib/agent-1207（備份 ~/.aos/scratch/agent-decl-1216/home-backup/），f322bf89f。跑著的 agent 重起才用到。待辦：畫面按 Esc 中斷時 a2a 等到時限；README 114 KB、docs/自己定的.md 83 KB 超過上限未拆。
- comp-wsl 寄 #9（fable 研究 Windows 原生 aos：只搬最底層，sock 改成寫位址＋token 的普通檔）、#10（~/repo/aos-comp-wsl/win-proc 第一步五項都過，連線上限 1 秒）。

**還在跑**：fable（背景 Agent）把規範改成不綁作業系統：使用者「應該改成…後續有些規範要綁作業系統，那就是他的事」「照建議，派fable去改」——主線寫要做到什麼，unix／Windows 做法放細項或 impl/（它在寫 impl/py/os.md）；ns、掛載、tmux 照舊。筆記會在 `thinking/2026-12/16/os-neutral-1216/README.md`。**工作樹裡 proto9/spec-new 的改動是它的，不要交**；它回來後：看過、拿它自己定的用選項框問使用者、中文版同步、讓 sol 潤英文、查標題不變與連結、再 commit（線 spec-new-1216，日索引用 day_upsert）。

**樹上的東西（公司這台）**
- `repo-aos` 底下：alt；argon；sol、sol2（fsm 潤英文，要 LiteLLM :4000，閒著）；comp-wsl（eca claude＋kernel，工作夾 ~/repo/aos-comp-wsl，不設 CLAUDE_CONFIG_DIR）。
- root 底下 `webchats-maigpt` kernel：W 與 wca `test`；W 離線，等他重載分頁。
