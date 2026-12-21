這檔是 decl-wave2-1221 子線 proc 的紀錄：proc 頂層與 proc/hook 的 test/ 查了哪些規則、留了哪些、時間與驗證。

# proc（第 2 波 test/）

← [plan](plan.md)

## 檔

`spec/proc/test/{cwd,pause,log}.{json,sh}`、`spec/proc/hook/test/hook.{json,sh}`、`test/fit/tree-test-proc.sh`、`tests-proc.tsv`、兩份 readme.md 各一列。
固定物件 `holder`（proclib＋prochook，字 `holder fire/slow/say`、cwd、`cwd set`、`ctl pause/resume`）：tp-main（無 log）、tp-log、tp-hook、tp-hookd（其 X/holder）。
子線原本寫了停 X 的 `stop.json`；停 X 屬第 3 波（plan §1），lead 交件前拿掉。

`hook.sh [--part reg|notify|block] EVENT [層字…] [-- 觸發字…]` 通用，用法與退出碼在檔頭；hook.json 拆三個 require，各自 ≤9 s。

## 查了

- cwd：設真資料夾、讀得回；相對、不存在、檔案被拒、有理由、不變；放回。
- pause：可有；有則兩字退出 0，暫停時還答 state。
- log：無檔時非 0 有理由；找檔次序（含 log.10 在 log.2 前、out.txt 不算）；20 行、1 KiB 從整行起、超長末行；有 log 時行進檔、清成 0 後續寫。
- hook：add（檔名為名、重名、--name、相對路徑、非 before_ 不能 -b）、ls、ls -a、rm；跑時的 AOS_HOOK_EVENT、stdin JSON、只帶記下的 argv；通知型不等、依序、-t 殺後下一個照跑；-b 等、非 0 擋且後面不跑、逾時擋、叫不起來放行、後面仍可擋。

## 留著

- main 的 ctl stop（停 X，第 3 波）：退出 0、懸著的呼叫拿結尾、之後 X/state 與 .sock 沒了。
- 暫停續行、cwd 後 exec（領域事）；停止中的 state 與拒新呼叫（搶時間）；SIGKILL 清理與 log 起前截斷（kernel 線）。
- hook：60 s 預設（impl）、擋的理由怎麼露出（領域定）、叫不起來的警告行、重啟後保留、`$` 字。

## 不合的規則

沒有找到（wave 1 兩缺口已被修：state 檔、非 before_ 的 -b）。

## 時間與證明

- 負載 30–35（8 核）：proc 19 s／17 s，proc/hook 11 s。CPU 約 3 s、sleep 約 3 s，估閒時各約 5–6 s；沒量到閒機，請領頭量。
- proc 四檔過 tp-main、tp-log；資料夾、已停、kernel 夾、X/holder 不過。
- hook 過 tp-hookd；另過核心 agent 的 X/agent（new_mail，reg）、agent X＋層字 `agent`、holder X＋層字 `holder`；資料夾、已停、proc X、agent X 無層字不過。觸發字給 false 時 hook.sh 正確不過且清乾淨。
- end-check 只剩 fit/README.md 未列新檔（領頭加）。
