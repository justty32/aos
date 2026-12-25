# aos-loop

`aos-loop - 以指定設定，定期執行一個 aos-exec 目標`（NAME，C-54 R1）

**一句話：`aos-loop [FLAGS] loop.json`——一次次跑 `exec`（目標＝`aos-exec -- 目標 參數...`；單子物件＝行程內跑），看它的結束碼決定下一步：0＝下一次、10＝正常停、其他非 0＝失敗。**
一個 lib（`lib/libaos-loop.a`，公開標頭 `aos/loop.hpp`）加一支薄薄的命令列（`bin/aos-loop`）。連 [aos-exec](../aos-exec/README.md) 的公開 API（它又帶進 aos-inst、aos-util、aos-directive）；目標每次在 fork 出來的子行程裡呼叫 aos-exec 的 `run_cli`，單子每次在自己行程內呼叫 aos-exec 的 `run_inst`。全家慣例見 [cpp/README.md](../README.md)。

像一個只會看紅綠燈的工讀生：老闆給他一張紙「這件事最多做 20 次」。他每做一次就看結果的燈號——綠（0）就再做一次、
「收工」牌（10）就下班、紅（其他）就停手，在 stderr 留一句「第幾次、做什麼、燈號幾」，帶著那個燈號回去。
做滿 20 次也下班，什麼都不說。老闆中途喊停（SIGTERM），他把話轉給正在做事的人，等那人收好，再帶著「被喊停」的燈號（128＋N）回去。

```sh
cat loop.json              # {"exec": {"argv": ["aos-fsm", "fsm.json"]}, "max": 20}
aos-loop loop.json         # 每次行程內跑單子 `aos-fsm fsm.json`（跑一次 fsm）；格退 10 → loop 以 0 結束
                           # 注意：寫成 "exec": ["aos-fsm", "fsm.json"]＝`aos-exec -- aos-fsm fsm.json`，aos-fsm 被當成路徑＝EntryMissing
echo '{"exec": "idle", "max": 5}' > loop.json
aos-loop --max 2 loop.json # 每次 `aos-exec -- idle`，旗標蓋過 loop.json 的 max：只跑 2 次
```

規範：窗 N-06～N-09、N-17、N-32、N-33 在 [NORMS/05 窗](../../docs/NORMS/05-基礎設施-窗.md)，結束碼 N-43 在 [NORMS/01 總則](../../docs/NORMS/01-總則.md)，loop 的定位在 [NORMS/04 loop 與 daemon](../../docs/NORMS/04-基礎設施-loop與daemon.md)；慣例 CONVENTION P-06、P-19～P-22、P-36。本頁只寫用法與實作細節。
骨架是公開的 `aos::loop::Loop`（aos-daemon 繼承它）。
`aos/loop.hpp` 同時公開 `CtlWindow`／`StateWindow`：`ctl`／`state` 的預設檔名與跨程式讀寫的欄位、指令值只在這裡定義，loop 本身與 daemon 引用同一份（K-2；[窗](docs/02-窗.md)）。
`exec` 可以直接放單子物件（使用者「不過exec本來就應該要可以直接放內嵌單子吧」「好，就這樣做」，[thinking 10-24](../../../thinking/2026-10/24/exec-relative/README.md#10-24-exec-直接放單子)）：物件＝每次行程內 `run_inst`（`src/run/inline.cpp`），見下面「用法」的 `exec`。

**轉交的碼**（stdio-unify R8、D4）：退非 0 時 stderr 有 `aos-loop: error:` 這行＝我錯（退 1）——只有 `aos-loop: error: RunFailed …` 例外：那是身體那次的碼原樣帶回（碼不是 1）；沒有錯誤行（128＋N）＝收到訊號。`aos-loop --help`＝英文說明印 stdout、退 0。

**state_flux 窗承接 `responded_at`、`ctl_seq`、`ctl_warning`**（no-pid P2，[thinking no-pid](../../../thinking/2026-11/05/no-pid/README.md)）：最近一次有反應的時間——讀到新的一道 ctl（好壞都算，第一道已套用過的不算）才更新；身體跑完一次不更新，閒著、睡著時都不動，不是心跳。之後給上一層 daemon 判 `stuck` 用。細節在 [docs/02 窗](docs/02-窗.md)。

**讀回自己的狀態**：state／state_flux 不在就安靜重建；在卻讀不了、JSON 壞或根不是物件，先改名成 `<檔名>.bad-<UTC 毫秒時間>` 留證、印一行 warning，再從新狀態開始。好檔仍照常接回有效的 paused／ctl_seq；aos-daemon 等 Loop 子類別也用同一條路。

**跑過幾次要開旗標才寫**（[N-09「計數器」](../../docs/NORMS/05-基礎設施-窗/02-N-09～N-11.md)）：state 沒有 `counter_runs`；給 `--enable-counters` 而且有 state 窗時，每跑一次寫 state 窗同資料夾的 `counter_runs.txt`（十進位整數＋換行），預設不寫。

**引擎的喚醒掛鉤 `wake_`／`woke`**（給 aos-daemon 的 poke 用，[thinking daemon-interrupt](../../../thinking/2026-11/09/daemon-interrupt/README.md)）：子類別把已擋住的訊號放進 `wake_`，`nap` 睡覺時連它們一起等，收到就呼叫 `woke(sig)`，回 true＝這一圈當作到時間了（提前跑）；不當收工訊號、不轉給身體。aos-loop 自己不設、不接 poke，行為不變。**子行程的訊號遮罩還原**：`run_folder` fork 出來的子行程用 aos-util `restore_signals` 把遮罩還原成 `block_signals` 之前的樣子，所以起 aos-loop 的人（例 aos-daemon）多擋的訊號，身體照常收得到。

**起來、要退時各跑一次（`on_start`／`on_stop`）**：使用者要 agent 的 hook 有「起來與停下」兩個事件，掛哪層選「aos-loop 自己加」（[thinking clock-hook](../../../thinking/2026-11/11/clock-hook/README.md)）。loop.json 選填 `on_start`、`on_stop`，寫法同 `exec`（字串、陣列、單子）；`on_start` 在第一次之前跑一次，`on_stop` 在 loop 要退時跑一次——stop、跑滿、身體退 10、身體失敗、收到訊號（daemon 的 sleep／rm／收工都是 SIGTERM）、自己的錯都跑得到，SIGKILL 跑不到。`on_stop` 的環境多 `AOS_LOOP_CODE`（要退的碼）、`AOS_LOOP_SIGNAL`（收到的訊號號碼，沒有＝空字串）與 `AOS_LOOP_CAUSE`（11-14 B7，為什麼收工的代號：`stop`／`sleep`／`remove`／`shutdown`／`stuck`／`signal`／`max`／`body_exit`／`error`；sleep／rm／收工／卡住由 daemon 在 SIGTERM 之前寫進 `$AOS_STACK/stop_cause.json`，其他由 loop 自己判；撞限額沒有獨立的值，看表上的 `limit_hit`；`error` 只是停止的分類，不是錯誤代號；`cause` 跟 daemon 表上的 `reason` 不同，`reason` 是給人看的一句話；值表、判斷順序、原因檔的認法見 [01 用法](docs/01-用法.md)）。兩格的期限＝`on_timeout_ms`（非負整數，0＝不限，預設 5000；daemon 收工只等子項 10 秒），到了 SIGTERM、1 秒後 SIGKILL 整群（這兩格的子行程自成一群）；退非 0、逾時、起不來＝收工（11-20 使用者「四個點都跟著停」，見下一段；aos-daemon 的這兩格 11-21 起也一樣，使用者「daemon 也停」）。loop 不知道它們是什麼（C-52）；agent 與 kernel 的範本把它們接到 `aos-hook fire -q --stop-on-nonzero --def $AOS_CD`（發 after_start／after_stop；handler 的碼原樣交給 loop）。細節 [01 用法](docs/01-用法.md)。

**身體每跑一次的前後（`on_before_run`／`on_after_run`）**：hook 介面第 5 刀（[設計 06](../../../thinking/2026-11/20/aos-hook-plan-1120/06-loop層的點.md)；使用者 11-20 選「在 loop 層加通用的點」「before_run / after_run」「能攔」「用旗標檔」「四個點都跟著停」；旗標檔 11-21 起範本不用了）。loop.json 選填，寫法同 `exec`，不吃 `on_timeout_ms`（要限時寫單子的 `timeout_ms`）。`on_before_run` 在「沒暫停、到時間了」之後跑：退 0＝先再讀一次 ctl（期間下的 stop／pause 照它），沒事才跑身體；**退 10＝跳過這一圈**（不跑、不算一次、不發 after，下一次＝現在加 `interval_ms`）；其他＝`aos-loop: error: PointFailed …`、以它的碼收工。`on_after_run` 在身體跑完、log 與 `RunFailed` 那行印完之後跑（身體起不來、這一圈收到訊號就不跑）；失敗時身體是 0＝以它的碼收工，身體本來就要收工＝一行 warning、照身體的結果。環境 `AOS_LOOP_RUNS`（兩格同一個數），after 多 `AOS_LOOP_RUN_CODE`、`AOS_LOOP_RUN_SIGNAL`（沒有＝空字串）、`AOS_LOOP_RUN_MS`，跑完還原。**`on_before_run_if`／`on_after_run_if`＝一個檔的路徑**：寫了就只在那個檔在時才跑，每圈只看一次在不在（aos 自己的範本 11-21 起不用它：編譯時有 hook 掛才接那個點）。四個點跑的期間收到訊號＝照收到訊號收工，不算失敗。aos-daemon 不收這四個鍵（寫了＝`CfgBad`）。範本與編譯出的 loop.json 用 `aos-hook fire -q --stop-on-nonzero --def $AOS_CD before_run|after_run` 接，只在編譯時有 hook 掛那個點才寫。細節 [01 用法](docs/01-用法.md)。

**閘（`gate`，11-25 idle-polling 第 1 刀）**：跑身體之前先問的小程式，退 10＝這拍跳過（不跑身體、不算次數、不發前後兩點、state 不重寫），退 0＝照跑，壞了＝一行 warning、照跑；`gate_timeout_ms` 預設 1000。閒著的 agent 不必每拍起 Python（閘本身是 C++ 的 `aos-idle`，第 2 刀）。細節見 [docs/01 的 gate](docs/01-用法.md)。

## 分檔目錄

> 超過 8 KB，依 [STRUCTURE](../../../AGENTS/structure.md) 按標題拆開；本檔留前言與表，各段逐字在下列分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [01-用法](docs/01-用法.md) | 用法：開頭、log、指示詞 |
| [02-窗](docs/02-窗.md) | 用法（續）：窗（ctl、state、state_flux）、結束碼、訊號 |
| [03-元素等](docs/03-元素等.md) | 元素；實作注意；錯誤代號 |
| [04-建置與測試](docs/04-建置與測試.md) | 建置與測試 |

<a id="用法"></a>
<a id="log"></a>
<a id="指示詞"></a>
<a id="窗ctlstate"></a>
<a id="結束碼"></a>
<a id="訊號"></a>
<a id="元素"></a>
<a id="實作注意"></a>
<a id="錯誤代號"></a>
<a id="建置與測試"></a>
