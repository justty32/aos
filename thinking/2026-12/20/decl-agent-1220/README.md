線 decl-agent-1220（decl-all 第 1 波第二批）把 agent、agent/mail、agent/goal 三夾的唯讀 decl 寫在散文旁（70 條 require）、fixture 加四檔 tree-agent-*；實作不合 1 處（mail show 先印 n、dir）與散文沒說清的幾處留給窗口。

# decl-agent-1220

← [12-20](../README.md)｜任務書 [wave1.md §4](../decl-fit0-1220/wave1.md)｜計畫 [decl-all-1220](../decl-all-1220/README.md)

依據：他 12-20「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」。opus 帶隊，四隻 sonnet 各一份（agent 主頁、agent 分支頁、mail、goal）。

## 做了什麼

- `proto9/spec/agent/decl/`：main 4、ctl 5、llm 8、detail 3、ext 4、hook 4、from 1、timeout 2、tokens 1、source 8，共 40 條；探正 `agent status`，反向的都在自己的 shell 裡先探。restart、park、hook-tool 全要停機、回合或模型，沒寫。
- source.md 的規則查的是「X 的 `src` 指回的 S」（source.md:11），S 用 `aos exec` 跑（S 沒 sock）：預設可讀、help、未知字非 0、沒 argv 不成 agent、`S/agent/system`、`llm` 與印出一致、meta。X 是 source 路徑本身的那種規範沒開（要新夾名，見下）。
- `agent/mail/decl/`：main 5、send 12、event 4、detail 4，共 25 條；拒收的 put、send、show、rm 都比對 `ls -a -j` 前後不變；ls 欄位的確切樣式放 envs。
- `agent/goal/decl.json` 5 條：fsm-text 預設就帶 goal，所以核心 agent 也合；反例是拿掉 goal 的 agent-nogoal。
- 散文只加一行：source.md「Folder layout」補 `S/agent/timer/timers.json`（timer-src-1220 留的）。index.md、mail、goal 的 readme 各加 decl 一列。
- fixture：`tree-agent-main.sh`（agent-hist：手 append 25 筆 history，沒回合）、`tree-agent-branch.sh`（source 路徑當反例）、`tree-agent-mail.sh`（agent-mail：信箱有四封）、`tree-agent-goal.sh`（agent-goal、agent-nogoal），各配 kinds 表。

## 驗了什麼

- 私有複本（HEAD＋本線檔）`proto9/test/run`：687 過 0 不過（fit 470、fit-test 101）。工作樹含 decl-llm-1220 未交的檔：901 過 0 不過（17 spec × 32 物件 30 s）。
- folder、stopped、root、kernel、proc、agent-hook、source 都不合 agent 三夾；agent-nogoal 不合 goal。
- 單物件計時：agent 40 條 5.8 s，最慢 hook.json#0（X/agent 對 proc/hook 的子檢查）0.6 s。
- end-check：本線檔沒問題；fit/README.md 沒列各線 tree/kinds 檔（不准改，留窗口）。

## 實作不合（沒寫成 require）

- mail/main/detail.md:42：`show` 應先印「Letters」的鍵（id、from…），實作先印 `n: 1`、`dir: in`。show 會改信箱，本來就不寫成唯讀 require。

## 散文沒說清、留給窗口

- source 自己當 X 的規範要不要另開一夾（新名字，要他定）；現在只經 running agent 的 src 查。
- goal：讀出的格式、`goal done` 後 tool 與 hook 還在不在、執行中 `ext add goal` 要不要寫進 meta.json、三個事件要不要出現在 `hook ls -a`，散文都沒定。
- mail：`ls -j` 多出的鍵名（n、dir、seen）沒寫；拒收的退出碼只說非 0。
- hook.md、timeout、from：拒收只說非 0。
- 和 decl-llm-1220 的交界：它的 agent-llm 也合 agent、agent/mail、agent/goal，那三列寫在它的 kinds-llm-kernel.tsv；要本線先交，它在 HEAD 上才不會報「spec 沒 decl」。
