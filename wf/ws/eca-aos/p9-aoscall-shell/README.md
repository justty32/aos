p9-aoscall-shell 線（aoscall-shell-1209）的工作區：`aoscall` 不帶參數進一個還是 zsh 的介面——做了什麼、檔在哪、怎麼測。

# p9-aoscall-shell：`aoscall` 不帶參數進 zsh 介面

← [eca-aos 工作區](../README.md)｜回報：[for-dispatcher](for-dispatcher.md)｜用法：[工具包 README](../../../../proto9/tool/README.md)「給人用的：aoscall 介面」｜條文草稿：[aoscall介面-條文草稿-1209](../../../../thinking/2026-12/09/aoscall介面-條文草稿-1209.md)

## 依據

使用者 12-09 第 282、283 段（原話在 `proto9/spec/aos-原話/第274段起.md` 檔尾）：在殼裡打 `aoscall` 進一個像 ssh 的介面、目標是 cwd、還是 zsh、`agent`＋空白＋Tab 列出能做什麼；「2.做，都按推薦。指令同名時誰贏這件事，幫我讓他吃環境變數來決定，默認真的指令贏。」

## 做了什麼

- `proto9/experiments/agent-1207/aoscall`：不帶參數、stdin 與 stdout 都是終端機 → 進介面；其餘照舊（印用法、退 2）。
- `aoscallsh.py`（新）：`enter()` 寫一個暫時 `ZDOTDIR`（`.zshenv`、`.zshrc` 先讀他原本的、再 source 下一支），`exec zsh -i`；暫時夾在 `.zshrc` 第一行就刪。當程式用：`words DIR [W]`（Tab 的候選）、`has DIR WORD`（找不到指令時要不要轉給 aos）。候選來源：照呼叫第4條找得到的子項名＋跑著的目標對空 argv 回的用法行；不寫死子指令表。
- `aoscall-shell.zsh`（新）：提示字前綴 `[aos %2~]`、`command_not_found_handler`（包住他原本的）、`chpwd` 換目標、補全（`-command-`、`-first-` 都串接原本的）、`AOS_CALL_PREFER=command|target`。
- 安裝程式本體沒改（原型夾的檔本來就全抄進 `lib/agent-1207/`）；`proto9/install/test.sh` 加 2.27。
- 測試 `tests/shell.sh`＋`tests/shell_pty.py`（python pty 開真的互動 zsh，假 HOME、假目標，約 10 秒）。

## 派工經過（使用者 12-09 定的派線流程）

sonnet 兩隻蒐集（程式這邊、zsh 掛點實驗）→ opus 整理摘要 → fable 設計 → opus 挑毛病出定稿 → 指揮（opus）寫實作、sonnet 寫測試。各站的稿在 `~/.aos/scratch/aoscall-shell-1209/`（`gather/`、`design/design.txt`、`design/final.txt`；不進 git）。
