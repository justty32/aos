hr4-proc-set-1224：停著的 proc 可以改設定再起（`kernel setenv`），歷史照舊；proc 可以帶參數、選開機時起不起、停的時候等多久，拿下清單時夾子可以留著；測試寫好、還沒跑。

# hr4-proc-set-1224

← [12-24](../README.md)｜[hardrules-1224](../hardrules-1224/README.md) 第 4 條（A4 A9 A14 B8 B9）。依據他的原話：選項框「乙 十條照順序全做」；「四條線現在派，測試交給 Duet」。名字照他 15:05 改過：`kernel set`→`setenv`、`--boot`→`--boot-behavior`、`--stop-wait`→`--grace-wait`、`rm --keep`→`rm --mv`；舊寫法不留。登記簿的鍵跟著叫 `boot_behavior`、`grace_wait`；記號檔 `ns/kept` 沒改名。

## 做成什麼

| 要做的事 | 寫法 |
|---|---|
| 停著、睡著的 proc 換設定，id 與歷史不變，下次起才生效 | `kernel setenv <id> [--env N=V] [--ns F] [--log N] [--cwd D] [--boot-behavior …] [--grace-wait S] [-- 目標 參數…]`；給 `''` 是拿掉 |
| 給程式參數，重起照給 | `kernel exec [旗標] -- <目標> <參數>…` |
| kernel 再起時這隻怎麼辦 | `--boot-behavior wake`（預設，睡著的叫醒）、`stay`（不叫）、`always`（停著的也起） |
| 停的時候等幾秒才硬殺 | `--grace-wait 秒`（0～86400；沒給是 5，kernel 是 20） |
| 拿下清單、夾子留著 | `kernel rm --mv <絕對路徑> <id>`：搬一次，全成或全不成 |
| 藍圖寫參數 | `proc(args=[…])` |

- `setenv` 名字像只管 env，其實清單、log、工作夾、目標、參數都改；整批成或整批不成；在跑的、`kernel add` 進來的不行。
- 本來關著、這次改了清單或工作夾，會印一行 `note:`。紀錄不動，等沒關的那次真的起來才拿掉；起失敗紀錄還在（這點 hr1 已做，這裡補測試）。
- 關過的 proc 用 `--mv` 搬走後留記號 `ns/kept`：外面照樣不跑裡面的程式，寄信、清單、工作夾也不跟裡面的連結走。

## 現有的設定會怎樣

沒寫新旗標的 proc，怎麼起、怎麼停、開機叫不叫都跟以前一樣；舊的登記簿照讀。看得出不同的：

- `--env A=~/x` 以前拒絕，現在收，值照原樣（`~` 不展開），proc id 前多一行 `warning:`。值裡有換行以前拒絕，現在收。理由是 A14 點名這兩樣；登記簿是 JSON、env 不經殼，放得下。
- `AOS_MTPP` 的一段可以用 `/` 開頭；只有 `..` 拒絕，訊息跟著換。
- `ls -j` 對有 `--ns` 的 proc 多一個 `nsopt`（下次起用的清單；`ns` 還是上次用的）。
- `rm` 不帶旗標的拒絕訊息、`kernel` 的用法說明換了字。
- `kernel exec T --`（後面沒東西）以前收，現在結束碼 2。
- `kernel exec` 的旗標要打全名：以前打開頭（例如 `--stop`）也收，現在結束碼 2，不然 `--boot` 會被當成 `--boot-behavior` 的縮寫。
- 被硬切斷的 proc，kernel 再起時登記簿當場改成 `sleeping`。
- `aos-refs` 也看參數裡的路徑；`aos-mv` 搬的時候帶著參數、`boot_behavior`、`grace_wait`。
- 換回舊 kernel：它不認得新的鍵，不理也不留，參數會不見。

## 冷審（opus，沒看過施工）抓到、都補了的

- 留下的夾裡，那隻以前放的連結會把信、ns 清單、工作夾帶到外面。
- 本身沒有紀錄、但在別人盒子裡的 proc，`--mv` 搬出來就看不出來歷：現在拒絕。
- 切斷後 `--boot-behavior stay` 的那隻，登記簿還寫著 `running`，`aos-mv` 會把它起起來。
- `aos-fork` 沒說要起的孩子跟著帶 `always`，下次開機自己起：現在改成 `wake`。

補的這幾處沒有再請人審一輪。

## 沒做

- `rm --mv` 只能搬到同一個檔案系統；搬回來不提供。
- 藍圖不寫也不比 `boot_behavior`、`grace_wait`。`aos-fork … .`（放自己底下）照舊不帶這些。
- 別的 kernel 底下、還沒搬走的關著的夾，經裡面的連結列進清單，照舊會跟（這條線以前就這樣，沒動）。
- `--grace-wait` 超過 30 秒：`aos-shutdown` 等 30 秒就列出還沒停的；上層 kernel 停下層時只看下層自己的秒數，兩邊都要設；kernel 不在時盒子自己的 5 秒沒變。
- 換帳號（env）或工作夾再起的 claude eca：aos 的歷史在，CLI 那邊是新對話，開頭帶前情。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| `--boot-behavior` 的三個字 | `wake`、`stay`、`always` | 起它的人 | `kernreg.BOOTS` |
| `--grace-wait` 上限 | 一天 | 還不能設 | `kernexec.GRACE_WAIT_MAX` |
| `setenv --env` | 照名字合併，`''` 先清空 | 打指令的人 | `kernsetenv.py` |
| `setenv --ns` | 整份換掉，不合併 | 打指令的人 | `kernsetenv.py` |
| 記號的名字 | `ns/kept` | 還不能設 | `aos_box.KEPT` |

## For Duet

Renamed at 15:05: `p-proc-set.sh` is now `p-proc-setenv.sh`, `p-proc-keep.sh` is `p-proc-mv.sh`; labels with `stop-wait` say `grace-wait`, `keep-*` say `mv-*`, and `plain-kept`, `shut-kept` say `plain-moved`, `shut-moved`. "unknown call" or "unrecognized arguments" means an old spelling was missed.

Nothing was run here: only `ast.parse`, `bash -n`, `end-check`, and reading. Run in a scratch tree, bwrap and a systemd user session present.

New (harness `audit-misc`, `proto9/test/misc/`):

- `p-proc-setenv.sh` (proc-setenv): settings change only for the next start, id and files stay, refusals change nothing, secret env values are never printed. `row-kept-over-boot` compares the whole `ls -j` row: a failure there first means the test is too strict. `shut-start-fails` makes the log name a folder. `shut-failed-start-keeps-record` failing is a real hole: programs written in the box run outside.
- `p-proc-args.sh` (proc-args): arguments arrive unchanged at exec, start, boot, `--like`, in a box, under a mem limit; `env-tilde-*`, `env-line-break`. `mem-*` fails without a systemd user session. `box-*` failing means `nsbwrap.py` (also changed by hr11) lost the words.
- `p-proc-boot.sh` (proc-boot, `--boot-behavior` and `--grace-wait`): wake/stay/always over a reboot, a cut-off kernel (`cut-stay-*`, kill -9), stop waits. `long-wait-lets-it-end` depends on bash running its TERM trap in time. `old-*-refused`: the old words exit 2.
- `p-proc-mv.sh` (proc-mv): the move, its refusals, the mark. `shut-still-refused`, `shut-letter-refused`, `shut-list-link-refused` failing is a hole, unless `$W/put` shows an import error.

Changed: `misc/p-fork.sh` (`always-*`), `base/blueprint-cli.sh`, `base/blueprint-ns.sh` (args), `spec/proc/kernel/test/exec.sh`, `spec/proc/kernel/decl.json`, `spec/base/test/md-lookup.sh`, `spec/base/cmd/decl/main-detail.json` (`~`, line break, `/` prefix now accepted).

Most at risk: every kernel test (exec, start, wake, sleep, rm, rename, registry, restart), `ns-list`, `ns-limits`, `ns-hide`, `ns-box`, `list-links`, `p-fork`, `p-self-fork*`, `p-link`, `p-mail-*`, `p-watch*`, and the own tests of `wf/tools/aos-mv` and `aos-refs`. An import error naming `aos_box` in `kernfd.py` would break nearly all of them at once. No test covers yet: `rm --mv` of a proc inside another box, the new keys through `aos-mv`, `args` in `aos-refs`.
