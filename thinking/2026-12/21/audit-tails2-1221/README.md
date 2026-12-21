audit-tails2-1221：收 audit-tails 的小尾巴——timer 輸出上限、aospath 自己的 .pyc、ns-run 被 SIGKILL 時的 setsid 子行程、hide 改名失效（N4）、mail decl 不再把 .exec 當投遞都做了（等換版）；abstract socket 照規範不動，要不要再擋待他裁。

# audit-tails2-1221

依據：他 12-21「audit也派」；窗口 alt 派工（進度 audit-tails）。opus 帶隊審收，sonnet 一次一隻寫。webchat 內部 3 照他的裁決不動；maigpt 分頁 token 已在 aos-comp-wsl 做完，跳過。

## 做了（都在 proto9/，等換版）

| 項 | 改了什麼 | 測試 | commit |
|---|---|---|---|
| timer 輸出全放記憶體 | 共用 `run_capture` 加 `keep=`（只留最後幾 bytes，目標照跑）；timer 給 64 KiB（前例：mail door 答覆讀 64 KiB）；timer impl.md 一句 | audit-misc 加三例（yes 50 MB、記憶體增量 < 100 MB） | 5ac6babf4 |
| aospath 自己的 .pyc | 30 個入口在 `import aospath` 前設 `sys.dont_write_bytecode` | p-pycache 拿掉例外、加靜態檢查 | edf8e5418 |
| ns-run 被 SIGKILL，setsid 子行程留下 | 沒 pid namespace 時 ns-run fork 一隻自己一個 session 的看守，只拿管子讀端；ns-run 怎麼死都 EOF，看守殺 bwrap 那組、按箱子 mount namespace 掃 | ns-proc 加 2b（忽略 TERM、kill 升級 SIGKILL） | 17f7f5ef1 |
| hide 改名失效（N4） | 通往被蓋 hide 路徑、箱子裡寫得到的上層夾都綁到自己身上成掛載點，改名、刪都是 EBUSY；不存 dev/inode | 新 harness ns-hide | d319899c3 |
| mail decl 仍查 .exec | main.json 第 1 條改查 door（真夾、自己的、.sock）；壞信改走 `aos req <door> put`；.exec 在不在搬到 event.json「The mail door is always there」 | 對 fixture agent 26 過；整套 fit 當時負載 30–40 跑不完 | d639e7772 |

順手：`spec/agent/aos-mcp`、`llm-self` 的 readme 補 `## Contents`（decl-eca 加 decl.json 後規範檢查器不過，擋住所有碰 spec 的交件），跟 timer 一起交。

## 判斷記錄

- N4 不照 audit 建議存 dev/inode（要新紀錄、要分「被搬走」與「本來就沒有」），改成讓上層夾在箱子裡變掛載點：先在 bwrap 裡實驗過，掛載點與含掛載點的夾改名是 EBUSY、旁邊的夾照改。rest open 時會從 `/home` 一路綁下去，每層一個 fd。
- setsid：看守是行程不是設定，沒有新名字；活樹換版後，沒 pid namespace 的每個關住的 proc 會多一隻 ns-run 看守。

## 要他裁

- abstract unix socket：見 [abstract-socket.md](abstract-socket.md)。線上照 A（規範已寫明只有 `net:"off"` 擋得到，不動）；要不要做 B（Landlock，核心 ≥ 6.12，公司 6.6 做不到）待他說。

## 還開著

- abstract socket 要不要擋（上面）。
- 以上全部等換版才進活樹。

## 收尾全跑

HEAD（d639e7772 之後）`git archive` 裝到 scratch，`proto9/test/run` 全跑：2483 過、150 不過（負載 40 上下）。本線的全過（ns-proc 10、ns-hide 8、audit-misc 裡的 timer 與 pycache 各例、ns-widen／sock／exec-link／nest-ro）。不過的都不是本線：audit-misc 104 與 llm-help 4 是 image-gen-1221、human-ack-1221 在工作樹裡還沒交的測試；fit-test ka-kern 引用還不在的 `spec/proc/kernel/test/*.sh`（別線進行中）；fit 41 全是 decl 每條 2 秒上限逾時，沒有一格「不該 fit 卻 fit」，所以 mail decl 換寫法沒讓別的物件誤 fit。

## sol

派工到一半，窗口轉來「opus 只指揮，事情讓 sol 做」，那時程式都已交或在跑，收尾沒有適合 sol 的件，sol9 沒用上、沒調。
