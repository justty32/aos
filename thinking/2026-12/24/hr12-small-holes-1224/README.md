關在盒子裡的程式不能再冒名擋住別隻 proc 改名，一個寄件人也塞不滿別人的信箱；只寫沒跑，測試交給 Duet。

# hr12-small-holes-1224

← [12-24](../README.md)｜輸入：Duet 冷審 ns-review 的第 3、5 件；他 14:47 勾的「甲 冒名擋改名、丙 一個寄件人塞滿信箱」

## 做了什麼

**1. 冒名擋改名。** 以前 kernel 看「那隻 proc 底下還有沒有東西活著」只看行程的環境變數，盒子裡的程式可以亂寫。
現在先看行程在不在盒子裡（`lib/base/aos_boxof.py`）：盒子有自己的 mount namespace，kernel 起它時一定把 `P/ns` 掛進去，所以掛載表說得出是誰的盒子；
程式自己再開一層 namespace 或 chroot 時，往上找到最外面那層盒子，不採信它自己那層。

- 在盒子裡：環境變數跟盒子對得上才算；對不上或沒寫，就算在盒子的主人頭上（訊息寫 `the box of <root>`）。問不出是誰的盒子：不算。
- 不在盒子裡：照舊看環境變數。它本來就能送訊號、改任何檔，擋它的名字沒有用；孤兒行程也沒有別的證據。
- 都走 `kernold.procs_under` 一處：`kernel rename`、`rm --kill`、當掉後重起、kernel 結束時的清點、`aos-boot`、`aos-shutdown`、`aos-mv` 一起修到。
- 改名時順便比對記下的行程開始時間（以前只比 pid）。

派工單說每個關著的 proc 有自己的 systemd scope；程式裡只有寫了 mem、cpu 的才有，所以沒用 cgroup。

**2. 一個寄件人塞滿信箱。** 寄件人在盒子裡、收件的看得到它的盒子時，照盒子的主人算，換 `from` 沒用；不然照 `from`。
超過份額：跑著的拒收並說數字在哪設；停著的，寄件程式不放；已經在 spool 裡的留著，等那人的信被讀掉再收。
收件口：不出聲的連線斷掉；32 條全滿時，新的頂掉連了 1 秒以上還沒送完的最舊那條。

commit：`33c9538dd`（信箱第一步）、`f9a8ab15e`（冒名）、`7682c6fb6`（信箱第二步）。只用讀的查過，另有一個沒看過的 agent 冷審；找到的洞補了，補不了的列在「沒關掉的」。

## New names

都在收件人的 `agent/mail/limits.json`，沒寫就用預設：

| 名字 | 預設 | 是什麼 |
|---|---|---|
| `sender_letters` | `letters` 的四分之一，至少 1（出廠 500） | 一個寄件人沒讀的信最多幾封 |
| `sender_bytes` | `bytes` 的四分之一，至少 1 MiB（出廠 8 MiB） | 一個寄件人沒讀的信最多多大 |
| `idle_seconds` | 5（大於 0，最多 10） | 收件口的連線多久不出聲就斷 |

## 現有的設定會看到什麼不同

- 同一個寄件人累積 500 封或 8 MiB 沒讀的信，就先擋它；其他人照寄。`limits.json` 是今天才有的，還沒裝到活樹，沒有舊檔受影響。
- `limits.json` 只寫 `letters` 的，一個寄件人的份額跟著變成四分之一。
- 盒子裡清掉環境變數、還活著的程式，現在也算在它的 proc 頭上；以前看不到，現在 `rename`、`rm --kill`、`aos-shutdown` 會列出它。

## 沒關掉的

- 直接往 spool 夾寫檔的程式：檔案上沒有可信的寄件人，它能換名字，也能不管上限塞滿。停著的 agent 的 spool 還是可能這樣被塞。
- 收件的自己關在有獨立 pid namespace 的盒子裡時，看不到對方的 pid，只能照 `from` 算。
- 用 root 跑的 kernel：bwrap 不另開 user namespace，盒子裡的程式自己開的那層會被當成盒子，還能冒名。要補是在 `nsbwrap.command` 加 `--unshare-user`（那檔別條線在寫，沒動）。
- 盒子裡的 agent 在自己的工作夾起一棵 aos：從盒子外面對那棵樹跑 `aos-shutdown`，不再列出留下的行程；在盒子裡面跑照舊列得出來。
- 問使用者的門（`attention_door.py`）同樣是 32 條、10 秒，沒有改。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、在哪改 |
|---|---|---|---|
| 份額 | 四分之一 | 收件人 | `agent/mail/limits.json` |
| 閒置 | 5 秒 | 收件人 | 同上 |
| 滿了頂掉最舊的 | 連了 1 秒以上才頂 | 還不能設 | `aos_serve.OLD_CALL` |
| 問不出是誰的盒子 | 不算 | 還不能設 | `kernold.procs_under` |

## For Duet

都還沒跑過；兩支由 `misc/misc.sh` 自動撿到：`proto9/test/run <home> --only audit-misc`。

| 測試 | 要看到什麼 | 沒過多半是 |
|---|---|---|
| `p-box-claim.sh` `rename-passes-beside-a-liar`（與 `-with-own-pids`、`-a-nested-liar`）、`rm-kill-passes-beside-a-liar` | 盒子裡冒名的 sleep 活著，改名、刪除照樣成功；舊程式說 still alive | `aos_boxof.Boxes.look`：ioctl 或掛載表跟我讀到的不同 |
| 同檔 `the-box-says-whose-it-is` | 冒名的算在 liar 頭上、不在 victim 頭上，`boxed_in` 說得出 liar | 同上 |
| 同檔 `own-orphan-still-refuses-rename`、`shutdown-leaves-nothing` | 盒子外自己的孤兒照樣擋改名；收得乾淨（新舊都該過） | `procs_under` 沒在盒子裡的那一段 |
| `p-mail-limits.sh` `share-*`、`put-share-*`、`mput-share-*` | 同一人超過份額被拒、別人照收 | `mail_full_why`、`spool_put` |
| 同檔 `start-*` | 起來時只收到份額為止，剩的留在 spool，讀掉後才收 | `mail_hold`、`spool_take` |
| 同檔 `idle-*`、`full-of-idle-takes-letter` | 1 秒沒聲就斷；32 條閒著的佔滿時信還進得來 | `aos_serve` 的 `idle`、`make_room`；機器太慢時是時間 |

沒有測試的：盒子裡的程式換 `from` 寄信、用 chroot 騙過掛載表（冷審找到，已補，只讀過）。請 Duet 有空照著打一次。

最可能受影響的舊測試：audit-misc 的 `p-orphan`、`p-user-door`（同一個 `aos_serve`）、`p-attention`、`p-mail-from`；`ns-updoor`、`ns-limits`、`ns-proc`；`mail` 那幾支；`spec/proc/kernel/test/rename.sh`、`stopped.sh`；`tidy` 的 `mv_cuts.sh`。
