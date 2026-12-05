aos-procfs：讓一支行程用 FUSE（不靠 libfuse，自己照 `linux/fuse.h` 跟核心講）把自己的目錄掛出來、照 aos proc 介面回答的 C++20 小庫（含照 Maildir 收信的 `mailbox/` 夾、讀的時候會等的事件流 `events`、認環境變數是不是給自己的），附一隻最小的 aos proc 範例 `aos-procfs-demo` 與測試。

# aos-procfs（proto9 第一塊正式程式，11-25）

← [proto9](../../README.md)｜介面：[01-aos-proc介面草稿](../../docs/01-aos-proc介面草稿.md)｜前身：[Python 玩具 fuse-proc-1125](../../experiments/fuse-proc-1125/README.md)

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| `include/aos/procfs.hpp` | 對外介面 |
| `include/aos/fields.hpp` | 欄位表：一個檔的內容宣告成一個 struct、每個欄位只寫一次，生出純文字與 json（procfs.hpp 會帶進來） |
| `src/answer.cpp` | 回答的線：讀 `/dev/fuse`、分派、回覆、屬性 |
| `src/ops.cpp` | 回答的線上一般節點較長的操作（開檔、讀寫、列夾、socket 節點）、POLL 與 poll 通知（11-29 晚從 `events.cpp` 搬來，`events.cpp` 才不超過 300 行） |
| `src/mail_ops.cpp` | 回答的線上信箱的操作：分派、讀、刪、搬進 `new/`（不覆蓋、可拒收） |
| `src/mail_write.cpp` | 回答的線上信箱的「寫」：在 `tmp/` 開檔或信夾、寫入、截短、改屬性，照上限擋 |
| `src/mailbox.cpp` | 收信這一邊：`add_mailbox`、`take()`、`stats()`、丟掉過期的 `tmp/` |
| `src/env.cpp` | `env_assignment()`：`AOS_NAME`、`AOS_MOUNT` 是不是給自己的 |
| `src/ctl.cpp` | 指令檔：鎖、回饋四行、做事的線 |
| `src/events.cpp` | 事件流：`add_events`、`push`、`end`、`stats`；讀的時候沒有新事件就把回覆留著、INTERRUPT、poll 的回答（回 POLL 請求與送通知的在 `ops.cpp`） |
| `src/fs.cpp` | 節點表（含拿掉整棵 `remove_tree`）、叫核心丟快取的通知、掛上／卸下的流程 |
| `src/mount.cpp` | `fusermount3`＋socketpair、mountinfo、abort、清死掉的掛載 |
| `src/kv.cpp` | 「名稱: 值」一行、json 字串跳脫 |
| `src/internal.hpp` | 庫內部共用的型別 |
| `demo/main.cpp`、`demo/mail.cpp`（＋`mail.hpp`）、`demo/trees.cpp`（＋`trees.hpp`）、`demo/events.cpp`（＋`events.hpp`）、`demo/files.hpp` | `aos-procfs-demo`；事件流（`--events`）在 `events.cpp`；信箱那一部分在 `mail.cpp`；測試用的 `trees/`（`tree`、`rmtree`）在 `trees.cpp`；`status`、`settings`、`attrs` 的欄位表在 `files.hpp` |
| `tests/fields_test.cpp` | 欄位表的測試（C++，編成 `build/bin/fields-test`） |
| `tests/run.py` | 測試：ctl、status、abort、socket、symlink、環境變數（`tests/common.py` 是共用小工具） |
| `tests/ctl_wait.py` | 「做完才回」的 ctl 的測試（demo `--ctl-wait`） |
| `tests/ctl_split.py` | 一次 `write()` 不會變成兩道指令（見「一次寫入的上限」） |
| `tests/mail.py`、`tests/mail_more.py` | 信箱的測試 |
| `tests/tree.py` | 拿掉整棵（`remove_tree`）的測試（demo 的 `tree`、`rmtree`） |
| `tests/events.py`、`tests/events_more.py` | 事件流的測試（demo `--events`；後半與小工具在 `events_more.py`） |
| `tests/events_race.py`（＋`tests/events_race.cpp`） | 事件流跟 `remove_tree` 同時動不卡死、`EPOLLET`、`readv`、一個開檔一個等著的讀、卸載後再掛上（小伺服器 `events_race.cpp` 由測試自己用 g++ 編成 `build/bin/events-race`） |
| `tests/probe_abort.py` | 實測 abort 的細節（印觀察，不判對錯） |
| `tests/bench.py` | 跟 Python 玩具比延遲與記憶體 |

## 怎麼編、怎麼跑

```
cd proto9/cpp/aos-procfs
make                 # build/libaos-procfs.a、build/bin/aos-procfs-demo、build/bin/fields-test；-Wall -Wextra 沒有警告
make test            # = build/bin/fields-test、tests/run.py、tests/ctl_wait.py、tests/ctl_split.py、tests/mail.py、tests/tree.py、tests/events.py 與 tests/events_race.py；只跑事件流某幾組：python3 tests/events.py interrupt poll、python3 tests/events_race.py slots；只跑某幾組：python3 tests/run.py basic kill、python3 tests/ctl_wait.py lock、python3 tests/mail.py clash big、python3 tests/tree.py basic
python3 tests/bench.py 500
python3 tests/probe_abort.py
```

手動玩：

```
$ build/bin/aos-procfs-demo foo ~/.aos/scratch/proto9-procfs-1125/mnt/foo &
pid: 12345
AOS_ROOT=/proc/12345/cwd
$ cat /proc/12345/cwd/status
aos_name: foo
aos_phase: running
aos_pid: 12345
aos_started_at: 2026-11-25T15:48:45+08:00
aos_ctl_cmd: -
aos_ctl_state: -
aos_ctl_error: -
aos_ctl_count: 0
$ echo pause > /proc/12345/cwd/ctl
$ cd /proc/12345/cwd/mailbox
$ printf 'hello\n' > tmp/a && mv tmp/a new/a   # 寄一封：tmp/ 寫好，再搬進 new/
$ printf 'again' > tmp/a && mv tmp/a new/a
mv: cannot overwrite '/proc/12345/cwd/mailbox/new/a': File exists
$ echo take > ../ctl; grep mail_ ../status     # demo 拿走一封
$ cd /
$ echo stop > /proc/12345/cwd/ctl          # 行程退出、掛載與掛載點夾都沒了
$ build/bin/aos-procfs-demo --cleanup <掛載點>   # 收 kill -9 之後留下的死掛載
```

demo 的參數：`NAME MOUNTPOINT [--threads N] [--socket] [--ctl-wait] [--no-max-pages] [--persists PATH] [--obey WORDS] [--mail-max-bytes N] [--mail-max-letters N] [--mail-max-total N] [--mail-stale S]`，或 `--cleanup PATH [--force]`。不給 NAME、MOUNTPOINT 時用 `$AOS_NAME`、`$AOS_MOUNT`，但只在 `$AOS_NAME_PID` 等於自己的 PID 時（見下面「環境變數」）。ctl 收 `stop`、`pause`、`resume`，測試用另有 `slow N`（做 N 秒）、`link 名 目標`／`unlink 名`（在 `links/` 底下隨時加、拿掉 symlink）、`tree 名`（在 `trees/` 底下加一整棵 `trees/<名>/`：`info`、`count`〔每開一次加 1〕、`sub/deep`、`link` → `info`，模擬 daemon 的 `procs/<名>/`）、`rmtree 路徑`（拿掉任何路徑連同底下；不給拿＝`failed`＋`RemoveRefused`）、`take`（從 `mailbox/new/` 拿走最早的一封；沒有信＝`failed`＋`MailEmpty`）、`refuse on|off`（拒收開關：開著時搬進 `new/` 那一步失敗、`EPERM`）。`--socket` 讓根夾可以放 unix socket，並在裡面 bind 一個 echo socket `sock`。`--ctl-wait` 讓 ctl 變成「做完才回」（見下面那一節；不給＝原本的「寫回來＝收到」）。`--no-max-pages` 是測試用：不跟核心談 `FUSE_MAX_PAGES`，照 Linux 4.20 以前的核心走（見「一次寫入的上限」）。`--persists PATH` 是 `settings` 的 `aos_persists`（沒給寫 `-`）；`--obey WORDS` 讓 `settings` 多一行 `aos_obey: WORDS`（11-26 的舊擬：proc 自己說被 register 進 daemon 時准 daemon 下哪幾個字；12-05 起 obey 改成接在 kernel 的 add 那一行後面寫、kernel 自己記，見 [spec/obey.md](../../spec/obey.md)，沒有程式讀這一行；沒給就沒有這行）。demo 一律擺 `mailbox/`，`attrs` 多一行 `aos_mailbox: yes`；`status` 多幾行不帶 `aos_` 的：`mail_waiting`（`new/` 幾封）、`mail_writing`（`tmp/` 幾項）、`mail_bytes`、`mail_delivered`、`mail_taken`、`mail_refused`、`mail_dropped_stale`、`mail_last_refusal`、`mail_refusing`、`mail_last_name`、`mail_last_bytes`（最後 `take` 的那封）。demo 不讀 eventfd，信等 ctl 的 `take` 才拿。

`--events` 讓 demo 多擺一個事件流 `events` 與看它狀況的 `events_stats`（`last_seq`、`first_kept`、`kept`、`bytes`、`readers`、`waiting`、`dropped`、`ended` 八行），ctl 多三個字：`event 文字`（推一則）、`burst N`（一口氣推 `burst 1`…`burst N`）、`endevents`（結束這個流）。另有 `--events-oldest`、`--events-max N`、`--events-bytes N`、`--events-line N`、`--events-readers N`（給了任何一個也算 `--events`），對應 `EventLimits` 的五格。不給 `--events` 時 demo 跟以前一模一樣。

## 庫的介面一覽

全部在 `namespace aos::procfs`。

| 東西 | 做什麼 |
|---|---|
| `Fs(Options)` | 一個要掛出來的目錄。`Options`：`fsname`（實際寫成 `<fsname>:<PID>`）、`threads`（回答的線幾條，預設 1）、`root_sockets`、`on_gone`（連線沒了時叫一次）、`max_pages`（測試用，`false`＝不談 `FUSE_MAX_PAGES`） |
| `add_dir(path, sockets=false)` | 子目錄；`sockets` 允許在裡面 bind unix socket |
| `add_text(path, Producer)` | 只讀純文字。開檔那刻叫 `Producer` 產生一份、整次讀都讀那份；size 報 0＋`direct_io`。內容用欄位表的 `to_text(…)` 產生（見下面「欄位表」） |
| `add_json(path, 內容)` | 只讀、內容不變（`_metainfo.json`）；報真長度、可快取 |
| `add_file(path, shared_ptr<const string>, mode)` | 同 `add_json`，但權限位自己給（只收 `0444`、`0555`），內容用 `shared_ptr` 給、好幾個節點共用一份。`0555` 的可以 exec（走頁快取、報真長度）。給 aos-daemon 擺入口 `.aos/kernel/exec` 用（11-30，aos-daemon 的 T3【擬】；這裡自己的測試沒加，用法在 aos-daemon 的 `entry` 組） |
| `add_ctl(path, prefix)` → `Ctl&` | 只寫指令檔；`prefix` 例 `aos_ctl_`、`aos_procs_ctl_` |
| `add_symlink(path, 目標)`／`remove(path)` | 隨時可加、拿掉；名字與屬性都不快取（entry_valid＝0）。`remove` 只拿 symlink 與 socket（不變） |
| `remove_tree(path)` | 拿掉一個節點連同底下的一切（夾、純文字、json、symlink、socket；也可以只拿一個檔），路徑馬上走不到；它或底下有 ctl、信箱就不給拿（回 false）。見下面「拿掉整棵」 |
| `mount(掛載點)`／`unmount()` | 掛上（夾不在就建）、起回答的線與每個 ctl 的做事的線；卸下見下 |
| `Ctl::on(字, Action, Check)` | 註冊一個字。`Check` 在回答的線上看參數（回 `"代號 原因"` 就拒）；`Action` 在做事的線上做，回 `Result::done()`（`aos_ctl_state: done`、error `-`）／`failed("代號 原因")`（`failed`＋原因）／`hold_until_exit()` |
| `Ctl::reply_when_done()` | 這個 ctl 改成「做完才回」：寫入等 `Action` 跑完才回來，`done`＝寫入成功、`failed`＝寫入失敗 `EIO`（見下面「做完才回的 ctl」）。要在 `mount` 之前叫；不叫＝原本的「寫回來＝收到」 |
| `Ctl::show(f)` | 回饋的 `cmd` 怎麼寫（11-29，給 aos-daemon 的 `start -json`）：收下或拒的那一行先交給 `f`、記它回的字（例：設定整份放在指令裡時只記長度，env 不進 `status`）。在回答的線上叫、不可阻塞；要在 `mount` 之前叫；不叫＝照原樣 |
| `Ctl::MAX_LINE` | 一次寫入最多 131072 位元組（128 KiB）；超過的整次拒，見下面「一次寫入的上限」 |
| `Fs::ctl_max_write()` | 這次掛載 ctl 一次寫入真正的上限：通常就是 `MAX_LINE`；核心沒給 `FUSE_MAX_PAGES`（舊核心）時是 31 頁（4 KiB 頁＝126976）。給 status、log 用，看得出是不是在舊核心上 |
| `Ctl::snapshot()` | 回饋四行的值（`Feedback` 這個欄位表），放進 status 的欄位表裡：`F(aos::procfs::Feedback, aos_ctl_, Embed)`；`Ctl::feedback()` 是同一份寫成純文字 |
| `AOS_RECORD`、`to_text`、`to_json` | 欄位表（`aos/fields.hpp`），見下面 |
| `kv_line` | 「名稱: 值」一行：值裡的換行換成空白、空值寫 `-`（以前的 `Kv` 拿掉了，改用欄位表） |
| `connection_id(path)` | 從 `/proc/self/mountinfo` 找連線編號（`/sys/fs/fuse/connections/<編號>`） |
| `abort_connection(path)` | 往那個編號的 `abort` 寫 1 |
| `cleanup_dead_mount(path, force)` | 給 daemon 收屍：`fusermount3 -u -z`。伺服器 PID（從 fsname 認）還在就回 `Alive` 不動；不是 aosproc 的回 `Foreign` |
| `on_answer_thread()` | 這條是不是回答的線 |
| `add_mailbox(path, MailLimits, Accept)` → `Mailbox&` | 擺出信箱夾 `path/{tmp,new,cur}/`（見下面「信箱資料夾」）；要在 `mount` 之前加 |
| `Mailbox::take()` | 拿走 `new/` 裡最早搬進來的一封（`Letter`：名字、內容、信夾裡每個檔、byte 數、搬進來那次請求的 uid／pid、時間）；沒有回 `nullopt`。執行緒安全、只碰記憶體 |
| `Mailbox::fd()` | eventfd：每寄到一封加 1；可讀＝有新信，讀掉 8 byte 清零再 `take()` 到拿不到 |
| `Mailbox::stats()` | 幾封在等、幾項在寫、合計 byte、寄到／拿走／拒收／過期丟掉的次數、最後一次拒收的原因；O(1)，可以在 `status` 的 Producer 裡叫 |
| `env_assignment()` | `AOS_NAME`、`AOS_MOUNT`，只在 `AOS_NAME_PID` 等於 `getpid()` 時給，否則 `nullopt` |
| `add_events(path, EventLimits)` → `Events&` | 擺出一個事件流（只讀的檔，讀的時候沒有新事件就等），見下面「事件流」；要在 `mount` 之前加，`remove_tree` 不給拿 |
| `Events::push(文字)` | 推一則，回它的序號（從 1 起）；`end()` 之後回 0。哪條線都能叫、只碰記憶體、不阻塞，等著的讀在這裡當場回 |
| `Events::end()` | 不再有事件：讀的人讀完留著的就拿到 EOF。`unmount()` 會自己叫 |
| `Events::stats()` | 最後的序號、留著最舊的序號、留著幾則幾 byte、開著幾個、正在等的讀幾次、丟掉幾則、結束了沒；可以在 `Producer` 裡叫 |

**「回答的線不碰檔案系統」怎麼讓人難違反**：檔的內容只能經 `Producer` 給（介面文件寫明不可阻塞、不可碰路徑，連 `localtime` 都別叫——demo 的 `aos_started_at` 是起來時先算好的）；ctl 的事一律交給做事的線，回答的線上只跑 `Check`（只看參數）與信箱的 `Accept`（只看那封信）；庫裡會碰檔案系統或要跟核心講話的函數（`mount`、`unmount`、`abort_connection`、`cleanup_dead_mount`、`remove_tree`）在回答的線上叫就丟 `std::logic_error`。叫 `Producer` 時不拿著節點表的鎖。庫擋不住的是使用者在 `Producer`／`Check` 裡硬去讀檔——這只能靠文件。

**掛載與卸載**：socketpair 一端給 `fusermount3`（環境 `_FUSE_COMMFD`，fork 之前就把 argv／envp 備好），另一端 `recvmsg(MSG_CMSG_CLOEXEC)` 收 `/dev/fuse` 的 fd，收到那刻就是 close-on-exec。選項 `fsname=<fsname>:<PID>,subtype=aosproc,default_permissions`（不用 `auto_unmount`，玩具實測這台不收）。`unmount()`：自己站在掛載點裡就先 `chdir("/")`，`fusermount3 -u`；失敗（別人站在裡面）才 `-u -z`，再 abort 那條連線讓回答的線醒來；等回答的線最多 2 秒；最後刪掉 mount 時建的夾。

**避開的玩具十三坑**：`default_permissions` 有加（1）；ctl 的 SETATTR size=0 回成功、什麼都不動（2）；FORGET／BATCH_FORGET／INTERRUPT 不回（3；INTERRUPT 只有在有「做完才回」的 ctl 或事件流時才理，見下）；demo 掛好、回答的線起來之後才 chdir（4）；卸之前先離開自己的掛載點、失敗才 lazy（5）；回答的線不碰路徑（6）；fd close-on-exec（7）；`fusermount3` 子行程 cwd 是 `/`（8）；不靠 `auto_unmount`，給 `cleanup_dead_mount`（9）；symlink 與 socket 的 entry／attr 都不快取，其餘固定節點快取 1 秒（10）；C++ 一個來回快很多（11，見延遲）；bwrap（12）庫管不到，照舊；不認得的字讓寫入失敗、多行就拒（13，照草稿【定】）。另外：OPENDIR 那刻拍一份名單，`procs/` 分段讀時名單變了也不漏不重。

## 做完才回的 ctl（`Ctl::reply_when_done()`，11-26）

使用者 11-26 定：寫 ctl 要等那件事做完才回來，做的時候失敗，那次寫入就要失敗。原本的 ctl 是「寫回來＝收到」（`Check` 過了就回），做完沒做成只看得到 `aos_ctl_state`。改成一個可選的模式，一個 ctl 一個開關（比每個字各一個簡單：同一個檔的寫入照同一套規矩）；不開的 ctl 一切照舊，舊的測試一條沒改。

**行為**：

| 情形 | 寫入 | 回饋 |
|---|---|---|
| `Check` 過了、`Action` 回 `done()` | 等 `Action` 跑完才回，成功 | 寫入回來時已經是 `done`、error `-` |
| `Action` 回 `failed("代號 原因")` | 等跑完，**失敗 `EIO`**【擬】（殼裡是 `write error: Input/output error`） | `failed`＋原因（寫入帶不了字，原因照舊只在 `*_error`） |
| `Action` 回 `hold_until_exit()`（`stop`） | `Action` 回來那刻就回成功【擬】 | 照舊停在 `doing`、鎖到行程結束 |
| 不認得的字、`Check` 拒、多行 | 當場 `EINVAL`（不變） | `rejected`（不變） |
| 鎖著 | 開檔或寫入當場 `EBUSY`（不變） | 不動（不變） |
| 空寫入 | 當場成功（不變） | 不動 |
| 等的人收到訊號（Ctrl-C、`kill`、`kill -9`） | 當場放開：`EINTR`（或照訊號死掉） | 指令照做，做完記 `done`／`failed`；鎖照舊到做完才放 |
| 等的時候行程 `unmount()`（例 SIGTERM） | `ECONNABORTED`【擬】 | — |
| 等的時候連線被 abort、伺服器死掉 | 核心給的錯（`ECONNABORTED`；死掉是 `ENOTCONN` 之類） | — |

**怎麼做到「回答的線不等」**：回答的線收下那次 WRITE（`Check` 過了、上鎖、交給做事的線）之後**不回**，只把它的 unique 記在 ctl 上，接著去答別的請求（讀 `status`、寫別的檔都照常，測試量到等著的時候讀 `status` 約 10 ms 內）。做事的線跑完 `Action`、先寫好回饋，再拿著 ctl 的鎖把那次 WRITE 的回覆寫進 `/dev/fuse`。所以寫入一回來，`status` 已經是 `done`／`failed`。

**訊號（FUSE 的 INTERRUPT）**：核心把請求交給伺服器之後，等的人連 `kill -9` 都殺不掉，要等伺服器回（上面「實測一」那種 D 狀態）；核心改送一個 INTERRUPT。所以有「做完才回」的 ctl 時，回答的線會理 INTERRUPT：那次寫入還留著，就當場回 `EINTR`，等的人馬上放開（測試量到約 10 ms；`kill -9` 也是）。指令不取消（`Action` 已經在做事的線上跑了、沒有辦法叫停），結果照舊記在回饋裡。找不到那次寫入時回 `EAGAIN`（協議的做法）：多條回答的線時，那次 WRITE 可能還在別條線上沒登記，核心會再送一次；已經回了的，核心收到 `EAGAIN` 就丟掉。沒有這種 ctl 時 INTERRUPT 照舊不理（其他請求都當場回完，用不著）。

要知道：Python 的 `os.write` 碰到 `EINTR` 會自己重寫一次（PEP 475，除非訊號處理丟例外），重寫多半撞到還沒放的鎖、拿到 `EBUSY`。

**先開好檔的第二個人**：核心在做 FUSE 的 direct_io 寫入時拿著那個檔的鎖，寫過檔尾時是獨佔的。ctl 報的大小是 0，每次寫都過檔尾，於是先開好 ctl 的第二個人寫的時候會排在第一個人的鎖後面（排的時候殺不掉），等第一道做完、鎖放了，他的指令再被收下——不是當場 `EBUSY`（實測過：不報大的大小時，測試的「兩人先開好檔」那條沒過，第二個人等了 2 秒後寫入成功）。所以「做完才回」的 ctl：開檔時多給核心 `FOPEN_PARALLEL_DIRECT_WRITES`（准同一個檔並行寫），大小報成 1 GiB【擬】（寫入不過檔尾，核心才真的並行），第二個人的寫入進得來、當場 `EBUSY`。後果：`stat`、`ls -l` 看到這種 ctl 的大小是 1073741824；預設的 ctl 照舊是 0。`echo x > ctl` 這種每次開檔的不受影響（開檔那步就 `EBUSY`）。還剩一個很窄的縫：第二個人開檔剛好在第一個人上鎖之前、`O_TRUNC` 的截短排在第一個人的寫入後面，那時他會等到第一道做完。

**`Action` 一直不回**：寫的人一直等（可以 Ctrl-C、`kill` 放開，見上），ctl 一直鎖著。沒做逾時【擬】：該等多久只有 `Action` 自己知道（例 aos-daemon 叫主執行緒做事有自己的 60 秒），庫不替它猜。

**卸載**：`unmount()` 一開始先把還留著的寫入回 `ECONNABORTED`（不然那人拿著開著的檔，`fusermount3 -u` 會失敗、只能 lazy＋abort）；關 `/dev/fuse` 之前讓 ctl 不再回覆（之後才做完的指令，回覆不會寫進已經關掉、可能被別人拿去用的 fd）。

測試（`tests/ctl_wait.py` 37 條全過）：預設的 ctl 照舊（大小 0、寫入當場回、做的時候失敗照樣寫入成功）；`pause` 寫入回來時 `status` 已經是 `done`、`paused`；`slow 1` 的寫入約 1 秒才回；做的時候失敗是 `EIO`＋`failed`＋原因；不認得的字照舊 `EINVAL`；空寫入；殼的 `echo` 也等；大小 1 GiB；`stop` 寫入成功、行程退 0；等著的時候讀 `status` 快、第二個人當場 `EBUSY`、回饋不動；兩人先開好檔再先後寫，第二個當場 `EBUSY`；SIGINT、SIGKILL 放開等的人、指令照做到 `done`（一條回答的線與 `--threads 4` 各一次）；等著的時候伺服器收到 SIGTERM，等的人拿到 `ECONNABORTED`、伺服器退 0、掛載沒了。

## 事件流 `events`（`Fs::add_events`，11-29）【擬】改了、有測試、審查中

使用者 11-29 18:42「都先按照推薦」：aos-daemon 的目錄要有一個 `events` 檔，讀的時候會等（[daemon職責-1126](../../../proto8/thinking/2026-11/26/daemon職責-1126.md) 第 48 條；調查在 `~/.aos/scratch/daemon-gaps-1129/gaps.md` 缺口 2 的乙）。這一步只做庫裡的一種新節點與 demo、測試；aos-daemon 接上（收屍、起動、`forget` 各推一行）是下一步。

**給擁有者（daemon）的**：`Events& ev = fs.add_events("events", limits);`（`mount` 之前），之後隨時 `ev.push("…")`。庫在前面加序號：讀的人看到的一行是 `<序號> <文字>`（例 `17 2026-11-29T09:30:01Z agent.tool3 state alive -> dead (exit 0)`，文字長什麼樣是 daemon 的事）。文字裡的換行與控制字元換成空白，超過 `max_line` 截掉（不切半個 UTF-8 字）。

**給讀的人的**：

| 情形 | 讀到什麼 |
|---|---|
| 有比自己的位置新的事件 | 馬上回，一次回幾行**整行**（緩衝放不下一整行時才給一段，下次接著給，不丟） |
| 沒有 | **等**，直到下一則推進來（等的時候收到訊號就放開，見下） |
| 落後太多、要讀的那幾則已經被丟掉 | 先一行 `lost A..B`（A 到 B 這幾則丟了），接著從還留著最舊的那則讀；序號本身也看得出跳號 |
| `O_NONBLOCK` 開（或之後 `fcntl` 設）、沒有新的 | `EAGAIN` |
| 擁有者 `end()`、或 `unmount()`（例 daemon 正常結束） | 留著的讀完之後 **EOF**【擬】：`cat events` 結束、退 0；Python 讀到 `b""`（調查時寫的是卸載回 `ECONNABORTED`，跟「做完才回」的 ctl 一樣；改成 EOF，因為這是「流正常結束」，殼與迴圈都不必當成錯；死掉照舊是錯，分得出來） |
| 伺服器被殺、連線被 abort | 核心給的錯（`ENOTCONN`、`ECONNABORTED`）——跟正常結束分得出來 |
| 寫 | 不行（檔是 0444；`EACCES`） |

- **新開的從哪讀【擬】：預設從「現在」**（只看開檔之後推的）。理由：這是「變化」的流，開檔就倒出一堆舊事件，等「某隻結束了」的人可能撞到同名的上一隻的 `exit`；`cat events` 也比較像 `tail -f`。要不漏的做法：**先開 `events`、再讀一次現況（`procs/`）、再開始讀 `events`**——開檔之後的變化一則都不會少。要看歷史的，擁有者可以設 `from_oldest = true`：新開的從還留著最舊的那則讀起（沒有 `lost` 行）。一個流只有一種（比用開檔參數挑簡單；要兩種就擺兩個檔）。
- **每個開檔的人各自讀到哪**（照 fh 記，`dup`、`fork` 之後共用同一個位置），一個 fd 看得到全部。
- **留多少**：`max_events`（預設 1024 則）與 `max_bytes`（預設 256 KiB，含序號與換行；至少留最新一則）先碰到哪個算哪個，滿了丟最舊的。只在記憶體裡，擁有者重起之後序號從 1 重來。
- **人數上限**：同時開著最多 `max_readers`（預設 16）個，再開 `EBUSY`；關掉就空出來。**一個開檔最多一個等著的讀**（11-29 晚第 2 輪審查 N-1，改了、有測試、審查中）：同一個 fd（含 `dup`、`fork` 來的）好幾條線一起讀、都沒有新事件時，第一條等，**第二條起當場 `EBUSY`**（選 `EBUSY` 不選 `EAGAIN`：`EAGAIN` 是「`O_NONBLOCK` 沒東西」，迴圈會當成「等一下再讀」去轉圈；`EBUSY` 跟開第 17 個一樣是「位子不夠」）。以前正在等的讀只算總數（最多 `max_readers`），一個 fd 開 16 條線一起讀就用光，別人開的檔一等就 `EBUSY`（審查的人重現了）。現在等著的讀不會比開檔多，總數那條碰不到、留著當保險。一個 fd 要好幾條線讀就自己排隊（本來每則也只會給其中一條）。測試 `events_race.py slots`：一個 fd 16 條線一起讀，1 條等、15 條當場 `EBUSY`、`status` 的 `waiting` 是 1；另一個 fd 的讀照樣等（`waiting` 2）、推一則就拿到。

**怎麼做到「讀的人等、回答的線不等」**：跟「做完才回」的 ctl 同一招。沒有新事件時，回答的線把那次 READ 的 unique 記在事件流上就去答別的請求（測試：16 個人都在等時讀 `status`、寫 ctl、`ls` 都在幾 ms 內回）。`push` 的那條線（daemon 自己的）推進來時，拿著事件流的鎖把留著的讀一個個回掉（回覆只是寫 `/dev/fuse`，不等）；要叫醒 poll 的人，**放開事件流的鎖之後**才送（見下一段）。卸載時先回完（EOF），關 `/dev/fuse` 之前讓事件流不再回覆。

**跟 `remove_tree` 同時動不會卡死（11-29 晚，審查 H-1 的修正）**：`remove_tree` 送的 `FUSE_NOTIFY_INVAL_ENTRY` 在核心裡要拿那個夾的鎖，那夾有 LOOKUP 還沒回就**等到它回了**才回來。以前 poll 的通知跟它共用一把鎖、而且是拿著事件流的鎖送的：A 線 `remove_tree` 在核心裡等一個 LOOKUP → B 線推事件、拿著事件流的鎖等那把通知鎖 → 回答的線碰到任何事件流的請求（讀、poll、開、關）就等事件流的鎖 → 那個 LOOKUP 永遠沒人回。整個掛載卡死，行程殺不掉（D 狀態），只能 abort 連線（審查的人重現了；aos-daemon 的 `forget` 與收屍推 `exit` 就是這兩條線）。現在：(1) 推事件、`end()` 都只在鎖裡記下要叫醒誰，放開鎖才送通知，回答的線要事件流的鎖時不會等到核心；(2) poll 的通知自己一把鎖（`pmu`），不排在 `notify_gone` 後面——`FUSE_NOTIFY_POLL` 在核心裡只叫醒等的人、不等任何東西，所以 **`push` 不會卡住**，擁有者拿著自己的鎖推也安全（aos-daemon 拿著 `S.mu` 推 `kill`、`status` 也要 `S.mu`：以前就算只做了 (1)，`notify_gone` 在等時 `push` 還是會等那把共用的鎖，一條回答的線又在等 `S.mu`，照樣卡死；測試量到過）。`unmount` 關 fd 時兩把都拿（先 `nmu` 再 `pmu`），之後誰都不再往那個 fd 寫；放開事件流的鎖之後才送的通知遇到已經關掉的 fd 就不送。

**訊號（INTERRUPT）**：有事件流時回答的線會理 INTERRUPT：那次讀還留著就當場回 `EINTR`，等的人馬上放開（測試量到約 2～3 ms；`kill -9`、`timeout 0.5 cat events` 也一樣）。Python 的 `os.read` 碰到 `EINTR` 會自己重讀（PEP 475），訊號處理丟例外才會出來（`Ctrl-C` 就是）。

**poll／select／epoll**：有做。沒有新事件時回「不可讀」；**每次核心來問（有沒有新事件都一樣）都記下它給的 kh**，下一則推進來（或結束）時送一次 `FUSE_NOTIFY_POLL` 叫醒，送了就清、等核心再來問（測試：`select` 先 0.3 秒不可讀、推一則就醒）。以前只在「不可讀」時記：`EPOLLET`（邊緣觸發）的 epoll 拿到一次可讀之後核心不會再來問，要被叫醒才問，所以第一則之後的事件都叫不醒它（11-29 晚審查 M-1，已修；測試：level 與 edge 各推 5 則，每則都醒）。多送的通知沒關係（核心看到沒人在等那個 kh 就丟掉）。以前庫對 POLL 回 `ENOSYS`，核心就當整個掛載不支援、一律報可讀；現在庫自己回，**其他的檔照舊一律報可讀可寫**（內容都在記憶體裡，讀寫當場回；做完才回的 ctl 寫的時候會等，這點跟以前一樣不準）。

**核心那邊要知道的兩件**：
- 開檔回 `FOPEN_DIRECT_IO | FOPEN_STREAM | FOPEN_NONSEEKABLE`：不走頁快取、沒有檔案位置（不能 `lseek`，`stat` 大小是 0）。`STREAM` 也讓同一個 fd 好幾條線一起讀時不在核心的位置鎖上排隊（那個鎖等的時候殺不掉）。
- 一次大的讀（例 Python `read(1 << 20)`）核心會拆成幾個 READ（每個最多約 `max_pages` 頁，128～140 KiB，見「一次寫入的上限」），**前一個被填滿才送下一個**——後面那個要是在這裡等，讀的人明明拿到東西了還回不來。所以庫回的東西**總是至少留 1 byte 不填滿**（整行裝不下就不裝），一行也不准超過 64 KiB（`max_line` 設更大會被壓回 64 KiB）。測試：推 12000 則（約 190 KB）再 `read(1 << 20)`，兩次讀拿完、不等。「緩衝放不下一整行、給一段」那條路以前會剛好填滿：`readv` 給很多 1 byte 的小段時，核心一個 READ 只裝得下 `max_pages` 段（這台 34 byte），一行剛好 34 byte 就填滿、下一個 READ 在這裡等、`readv` 回不來（11-29 晚審查 L-3，重現了）。現在那條路也留 1 byte（給 `size - 1`，剩下的下次給）；只有 1 byte 的 READ 沒辦法留，照給。測試：`readv` 300 個 1 byte 的小段，推 4～125 byte 的行各一則，每則都當場拿到。

**卸載之後再掛上（同一個 `Fs` 物件；11-29 晚第 2 輪審查 N-2，改了、有測試、審查中）**：以前 `unmount()` 只清掉留著的讀，開檔的名單沒清（舊連線的開檔核心不會再送 RELEASE），也一直記著「結束了」：再掛上之後開檔的位子被舊的佔著、一讀就 EOF。現在 `unmount()` 把舊連線的開檔全清掉（事件流的讀的人，與 `Fs` 的 fh 表：一般檔、夾、事件流、被切過的 ctl），`mount()` 時事件流回到「沒結束」——**除非擁有者叫過 `end()`**，那就再掛上也照樣 EOF。留著的事件與序號不清：再掛上之後序號接著上一次（新開的照舊從「現在」或最舊的讀）。測試 `events_race.py slots`：卸載時開著 3 個，`readers` 回到 0；再掛上開得了、沒有新的是 `EAGAIN`（不是 EOF）、推一則就讀到、開得滿 16 個；`end()` 之後卸載再掛上，讀是 EOF。改之前的庫 `slots` 8 條裡 6 條失敗（`waiting` 16、別人的讀 `EBUSY`、卸載後 `readers` 3、再掛上讀到 EOF、只開得了 13 個）。只測了事件流；ctl 的做事的線卸載時停掉、`mount()` 再起，信箱照舊，再掛上的其他部分沒專門測。

**沒做、要知道的**：沒有「從某個序號接著讀」（擁有者重起、或讀的人重開檔，從現在或最舊的開始）；序號重起從 1 來，讀的人分不出「daemon 重起了」，要靠事件文字（daemon 可以起來時推一行）；不擋讀的人是誰（能開這個檔的都能讀，權限照檔的 0444 與掛載點的路）；`Events` 跟著 `Fs` 活，`remove_tree` 不給拿。

測試（`tests/events.py`＋`tests/events_more.py` 65 條全過）：檔是 0444、大小 0；等著的讀一推就醒（約 2 ms）、內容 `1 hello  world`（空白照留）；後開的從現在讀；寫不進去；`cat` 沒有新的就等（`timeout` 收掉）；`--events-oldest` 新開的拿到留著的 4..8、沒有 `lost`、接著 `EAGAIN`，統計對；5 個人同時讀 50 則，各自全拿、照順序、每次讀都是整行（一條回答的線與 `--threads 4` 各一次）；只留 8 則時落後的人拿到 `lost 1..12` 再 13..20，沒落後的人沒有 `lost`；`--events-bytes 60` 時留著的不超過 60 byte；5 byte 的小緩衝一段段拼回原樣；`--events-line 10` 截在 10 byte、不切半個 α；一次讀 1 MiB 拿 190 KB 不等；SIGUSR1、SIGKILL、`timeout 0.5 cat` 都當場放開、之後沒有留著的讀、再讀照常（一條與四條回答的線各一次）；`endevents` 時等著的人拿到剩下的再 EOF、還沒開始讀的也是、之後 `cat` 當場結束、再推失敗；4 個人等著時伺服器收到 SIGTERM，3 個 `cat` 都退 0、Python 讀到 EOF、伺服器退 0、掛載沒了；16 個人等著時 `status`、ctl、`ls` 都快，第 17 個開檔 `EBUSY`、關一個就開得了、一則叫醒全部 16 個；`O_NONBLOCK` 沒有新的當場 `EAGAIN`；`select` 推之前不可讀、推了就醒，`status` 的 `select` 照舊當場可讀。

11-29 晚審查 H-1、M-1、L-3 的修正另有 `tests/events_race.py`（原本 8 條；`make test` 有跑它，約 20 秒；第 2 輪審查 N-1、N-2 加了 `slots` 8 條，共 16 條）：`race1`、`race4`——小伺服器 `tests/events_race.cpp`（測試自己用 g++ 連 `build/libaos-procfs.a` 編，不動 `Makefile`）一條線在 `procs/` 底下一直加夾、`remove_tree`，另一條拿著鎖 L 一直推事件，`status` 產生內容也要 L；外面 6 條線 `stat` 不存在的名字、3 條 poll＋讀 `events`、1 條開關 `events`、2 條讀 `status`，跑 6 秒，回答的線 1 條與 4 條各一次；兩邊的數字 3 秒不動就算卡住、abort 連線收場。`epollet`——level 與 edge 各推 5 則，每則 `epoll_wait` 都醒、都讀得到。`readv`——見上面「核心那邊」。改之前的庫：`race1`、`race4` 一兩秒內就卡住（abort 收場），`epollet` 的 edge 第 2 則起叫不醒，`readv` 在 34 byte 那行卡住；只做 (1)、poll 通知照舊用 `nmu` 時 `race1` 照樣卡住（`race4` 那次過了）。改之後連跑 6 次 8 條全過；整個 `make test` 照過（`fields-test` 5、`run.py` 40、`ctl_wait.py` 45、`ctl_split.py` 35、`mail.py` 36、`tree.py` 36、`events.py` 65，在 e353e6a0c 之後的 HEAD 的一份拷貝裡加上這件改動跑；`5 byte` 小讀現在一次拿 4 byte，照樣拼回原樣）。

## 拿掉整棵（`Fs::remove_tree`，11-26）

使用者 11-26 定 daemon 的 `procs/<名字>/` 要是真的夾、`forget` 了就消失（[daemon職責-1126](../../../proto8/thinking/2026-11/26/daemon職責-1126.md)「實作時定的」第 4 條）。以前掛上之後夾、檔都能加（`add_dir`、`add_text` 一直可以），但只拿得掉 symlink 與 socket。現在多一個 `remove_tree(path)`，原本的 `remove` 一個字沒改。

**做什麼**：拿著節點表的鎖，把那個節點跟底下全部從表上拿掉，再叫核心丟掉那個名字的快取，然後回 true。可以拿夾、純文字、json、symlink、socket，也可以只拿一個檔（`procs/x/state` 這種）。

**不給拿（回 false，什麼都不動）**：路徑不在、根、它或底下有 ctl、信箱（夾或信）。ctl 有自己的做事的線、還可能有人在等「做完才回」；信箱有收信的那一邊在 `take()`。兩樣都跟著 `Fs` 活到底。根丟 `std::runtime_error`（`empty path`，跟 `remove` 一樣）。在回答的線上叫丟 `std::logic_error`。

**為什麼安全**：

| 會碰到的 | 怎麼處理 |
|---|---|
| 核心的名字快取（一般節點快取 1 秒） | 拿掉後寫一個 `FUSE_NOTIFY_INVAL_ENTRY`（伺服器主動通知，`unique` 0）給那個名字的上一層。核心丟掉那個名字（連同底下的快取），寫入回來時路徑就走不到了；之後同名再加，看到的是新的。核心本來就沒快取（沒人走過）時回 `ENOENT`，不管 |
| 通知會不會卡住 | 核心收到通知時要拿上一層夾的鎖。那把鎖可能被正在查名字的人拿著、等回答的線回話，所以寫通知的線不能是回答的線（丟 `logic_error`），而且寫的時候不拿節點表的鎖（回答的線才答得了）。測試：200 次加拿，旁邊兩支殼一直讀，一條與四條回答的線都沒卡 |
| 節點編號 | 不回收（本來就是）。核心手上的舊編號再來，表上找不到，回 `ENOENT`；不會認錯成後來加的節點。所以 FORGET 照舊不用記 |
| 已經開著的檔 | 純文字檔開檔那刻就產生好一份、放在 fh 上；拿掉之後照舊讀得完，`close` 也成功。列到一半的夾（OPENDIR 拍的名單）照舊列得完。關掉時（RELEASE、RELEASEDIR）把那份放掉——以前節點不在時這兩個回 `ENOENT`、那份就漏了（信被拿走後還開著的信夾也會漏），順手修掉。`FLUSH` 對不在的節點改回成功（以前是 `ENOENT`，`close` 會報錯） |
| 正在答的請求 | 回答的線拿著表鎖時才碰節點，要用的東西（`Producer`、內容）先抄出來再放鎖。拿掉也是拿著表鎖做，所以不會有人拿著已經不在的節點 |
| `Producer` 抓著的東西 | 拿掉的節點先搬到鎖外面才解構（使用者的東西不在拿著表鎖時碰）。正在跑的那次 `Producer` 是抄出來的一份，跑完才放 |
| 站在拿掉的夾裡（`cd` 進去）、拿著夾的 fd | 之後在裡面找名字都是 `ENOENT` |

**demo 與測試**：demo 的 `tree 名`、`rmtree 路徑`（見上面 demo 的參數）。`tests/tree.py` 36 條全過（basic 25、busy 5、busy4 5，加「沒有殘留」）：加一整棵、讀得到；同名再加是 `failed`、第一棵不動；先讓核心快取那條路、開著一個檔與一個夾，再拿掉——寫入回來時路徑已經走不到（約 16 ms，比 1 秒的快取短很多）、`ls trees/` 沒有它、開著的檔讀到開檔那刻的那份、`close` 成功、從開著的夾找名字是 `ENOENT`；同名馬上再加，讀到新的；只拿一個檔、只拿一個 symlink；`ctl`、`mailbox`、`mailbox/new`、不在的、`/`、`.` 都不給拿；demo 掛上前加的普通夾 `trees` 也拿得掉、之後往裡面加是 `failed`；busy 見上。

## 欄位表：每個欄位只宣告一次，純文字與 json 都從它生（11-26）

C++ 沒有反射，所以一個有結構的檔（`status`、`settings`、`attrs`、daemon 的 `procs_status`）寫成一張 X-macro 欄位表：一行一欄（型別、名字、怎麼寫），`AOS_RECORD(名, 表)` 生出 struct 與走過每一欄的 `visit`。`to_text(值)` 生純文字、`to_json(值)` 生 json（一行）。規則：

- **純文字＝把 json 攤平**：巢狀的名稱用 `.` 接（daemon 的 `procs_status` 是 `std::map<名字, 一隻的欄位表>`，攤平就是 `kid.phase`）。
- 字串空的、`std::optional` 沒有值：純文字寫 `-`、json 是 `null`。整數照寫。
- 第三格 `Always`（一定寫）／`OmitEmpty`（空的整行不寫：例 `external` 只有外來登記的有）／`Embed`（把另一張表攤進這一層、名稱是「格名＋它的欄名」不加 `.`：回饋四行 `F(Feedback, aos_ctl_, Embed)` → `aos_ctl_cmd`…，json 也是攤平的同名鍵）。
- 只收這幾種型別：字串、整數、`std::optional`、另一張表、`std::map<std::string, 表>`。

現在有的表：

| 檔 | 表 | 在哪 |
|---|---|---|
| ctl 回饋四行 | `Feedback`（cmd、state、error、count） | `include/aos/procfs.hpp` |
| demo `status` | `DemoStatus`（四行＋`Feedback`＋`DemoMailStatus` 的 `mail_*` 十一行） | `demo/files.hpp` |
| demo `settings` | `DemoSettings`（`aos_persists`、`aos_mailbox`、`aos_obey`〔OmitEmpty〕） | 同上 |
| demo `attrs` | `DemoAttrs`（`aos_kind`、`aos_live`、`aos_mailbox`） | 同上 |
| daemon 的四個 | `DaemonStatus`、`DaemonSettings`、`DaemonAttrs`、`ProcRow`（`procs_status` 的一隻） | 舊 aos-daemon 的 `src/daemon.hpp`（11-26 收掉，最後一版在 commit `068bfb2fb`；新的 aos-daemon 沒用這幾個） |

`_metainfo.json` 本來就是 json、信箱裡的信是寄的人寫的，都不走欄位表。改成欄位表之前與之後各跑一次、逐 byte 比過 demo 與 daemon 的 `status`、`settings`、`attrs`、`procs_status`：除了 `persist`→`persists` 改名與外來登記多一行 `名字.obey`，一樣。json 版的檔（`status.json`…）還沒擺出來（草稿第 4 節「之後再做」）；現在只有 `fields_test` 驗 json 的樣子。

## 環境變數：只認給自己的（照 systemd 的 `LISTEN_PID`）

（舊 aos-daemon，11-26 收掉）daemon 起一支底下的 proc 時給 `AOS_NAME`、`AOS_MOUNT`、`AOS_ROOT`。孫子行程會原樣繼承前兩個，以為是給自己的。現在 daemon 另給 `AOS_NAME_PID=<那一支的 PID>`（fork 之後、exec 之前由孩子自己填），庫的 `env_assignment()` 只在 `AOS_NAME_PID` 等於 `getpid()` 時把名字與掛載點交出來，否則當沒給。demo 與 aos-daemon 起來時都走它。`AOS_ROOT` 不在此限：底下每一支都該知道根。

**後果**：包一層殼的（例 `sh -c '...; demo'`）要 `exec` 真的程式，PID 才會不變；不 exec 的話真的程式是孫子，會不理這兩個變數（demo 退 1、說 `need NAME and MOUNTPOINT (or $AOS_NAME and $AOS_MOUNT with $AOS_NAME_PID = own pid)`）。測試：`run.py` 的 `env` 組（沒有 `AOS_NAME_PID` 不認；殼設成殼自己的 `$$` 再 fork 出 demo 不認；`exec` 的認）、aos-daemon 的 `envpid` 組。

## 信箱資料夾 `mailbox/`（草稿第 9 節「信箱資料夾，照 Maildir，先做這個」）

### proto8 怎麼寄一封信（照著做的對象）

讀了知識庫 `aos/mailbox.md`、`aos/cli/mailbox.md` 與寄信的程式碼（全部只讀）：`aos-mailbox send`（Python，`proto8/py/aos/apps/mailbox/`）自己不碰信箱，叫 C++ 的 **`aos-post send`**（`proto8/cpp/aos-post/src/send/send.cpp`，檔名產生在 `aos-util`）。aos-post 實際做的：

| 步 | 系統呼叫 | 說明 |
|---|---|---|
| 0 | `stat` 信箱、`tmp/`、`new/`；`access(tmp/ 與 new/, W_OK\|X_OK)` | 不是夾＝`MailboxMissing`，不可寫＝`MailboxBad`；不看 `cur/`（但 `aos-mailbox send --box` 要三個夾都在） |
| 1 | `mkdir tmp/<名>` | **一封信是一個夾**。名字預設 `<UTC 奈秒 20 位>.<pid>.<行程起動 tick>`；`mkdir` 撞名（EEXIST）就換一個時間再試，最多 100 次；自己給的名字撞名＝`LetterExists` |
| 2 | 附檔：在 `tmp/<名>/` 裡複製（`copy_file`） | 選用 |
| 3 | `open(tmp/<名>/.letter.json.<pid>.tmp, O_WRONLY\|O_CREAT\|O_TRUNC)`、`write`、`fsync`、`close`、`rename` 成 `letter.json` | aos-util 的 `write_json`（先 `create_directories` 那一夾，已經在） |
| 4 | `rename(tmp/<名>, new/<名>)` | 夾改名是一步完成的；失敗就整個 `tmp/<名>` 刪掉（`remove_all`：先 `unlink` 檔、再 `rmdir`）。`EEXIST`／`ENOTEMPTY`＝`LetterExists`，其餘＝`WriteFailed` |

不用 `link`。`--ordered` 另在信箱根拿 `order.lock/`（`mkdir`）、寫 `order.json`。舊的 `send_prepared` 用 `tmp/.<名>` 再搬成 `new/<名>`。收信的 `take` 是 `rename new/<名> → cur/<名>`。

### 這裡的形狀

`mailbox/` 底下 `tmp/`、`new/`、`cur/` 三個夾，跟 proto8 同形，所以**同一支寄信程式不改一個字就能寄進活著的 proc**：實測 proto8 的 `proto8/bin/aos-post send /proc/<PID>/cwd/mailbox` 寄進 demo，退 0、`new/<名>/letter.json` 讀得到原樣的 body（`mail.py` 的 `aospost` 組；不帶任何 `AOS_*` 環境變數、站在 scratch 裡跑，不碰任何活的樹）。同一組也驗了：同一個自己給的名字寄兩次，第二次 aos-post 報 `LetterExists`、第一封原樣、它自己把 `tmp/` 清掉；proc 拒收時 aos-post 報 `WriteFailed ... Operation not permitted`、`tmp/` 清掉。`aos-post send --ordered` 寄不進來（`MkdirFailed cannot create .../mailbox/order.lock: Permission denied`，什麼都沒留下；手動試的，沒進測試）。

- **一封信可以是一個檔（Maildir、殼裡 `printf > tmp/x && mv tmp/x new/x`），也可以是一個夾（aos-post）**。信夾裡只能放檔、不能再開夾。
- `tmp/`：寄的人在這裡開檔、開信夾、寫、截短、改名（同一夾裡）、刪。
- `new/`：**只能從 `tmp/` 搬進來**（`rename`／`renameat2` 的 `RENAME_NOREPLACE` 都收）。搬進來那一刻就封住：權限拿掉寫的位，之後寫、刪、搬、在裡面開東西都失敗；`cat` 照樣讀得到。只有 proc 的 `take()` 拿得走。
- `cur/`：永遠是空的、不能寫，只為了跟 proto8／Maildir 同形（`aos-mailbox send --box` 要看到三個夾）。
- 信箱根：不能寫（所以 `--ordered` 的 `order.lock/` 開不了）。

### 存在哪、上限、錯誤號

信全在 proc 的記憶體裡（節點表上的一個個節點），回答的線只碰記憶體。上限都有預設，`MailLimits` 可改（demo 用 `--mail-*`）：

| 上限 | 預設 | 超過時 |
|---|---|---|
| 一封幾 byte（`max_letter_bytes`；信夾＝裡面全部的檔加起來） | 8 MiB | 那次 `write`（或截長）失敗 `EFBIG` |
| `tmp/`＋`new/` 頂層合計幾項（`max_letters`） | 4096 | 在 `tmp/` 開新的一項時失敗 `ENOSPC` |
| `tmp/`＋`new/` 合計幾 byte（`max_total_bytes`） | 64 MiB | 那次 `write` 失敗 `ENOSPC` |
| 一個信夾裡幾個檔（`max_files`） | 64 | 開檔失敗 `ENOSPC` |
| `tmp/` 裡多久沒動就丟（`stale_tmp_seconds`） | 36 小時（Maildir 的數字） | 整項丟掉（`mail_dropped_stale` 加 1） |

其他會失敗的地方：搬到 `new/` 已有的名字＝`EEXIST`（不覆蓋）；名字 `.` 開頭搬進 `new/`、名字有控制字元＝`EINVAL`；正在投遞中（等 accept 回話）的那一項再搬＝`EBUSY`；在 `new/` 或 `cur/` 開東西、刪 `new/` 的、從 `new/` 搬出去、信夾裡開夾、`link`、`symlink`＝`EPERM`（不用 `EXDEV`：`mv` 碰到 `EXDEV` 會改成複製）；`cur/` 與根被權限位擋＝`EACCES`。`fsync` 一律成功（記憶體裡沒有可以再往下寫的地方）。過期的 `tmp/` 不另開一條線清：在 `tmp/` 開新東西、列 `tmp/`、`stats()` 時順手掃（最多一秒一次，只掃 `tmp/`）。

### 收信這一邊（給 proc 用的）

- **回答的線上沒有會等的回呼**。寄到時庫只做三件事：把那一項從 `tmp/` 搬到 `new/`、封住、往 eventfd 加 1。
- `Mailbox::take()` 拿走 `new/` 裡**最早搬進來的**一封（照搬進來的先後，不照名字排）；`Letter` 帶名字、內容（單檔＝它的內容；信夾＝`letter.json` 的內容，另有每個檔的清單）、byte 數、**搬進 `new/` 那次請求的 uid／pid**（FUSE 請求表頭裡核心填的；是做 `rename` 的那支行程，例 `mv`，不是它的殼）、時間。拿走後 `new/` 裡就沒有了。
- `Mailbox::fd()`：eventfd，`poll` 它、讀掉、再 `take()` 到拿不到為止。
- `Accept`（選用）：搬進 `new/` 那一刻在回答的線上叫，不拿著庫的鎖（先把那一項封住，叫完再拿鎖、再確認一次名字沒被別人先佔）。規矩同 ctl 的 `Check`：只看那封信、只讀記憶體、不可阻塞。回 `{errno, 原因}` 就拒：那次 `rename` 失敗、回那個 errno（`EXDEV` 換成 `EPERM`），信留在 `tmp/`（寄的人自己清；aos-post 會清），原因記進 `stats().last_refusal`。
- `stats()` 是 O(1)（加上掃一次 `tmp/`），`new/` 等多少封都一樣快。

### 量到的（這台 WSL2、Python 直接下系統呼叫、中位數）

- 寄一封小信（`open(O_CREAT|O_EXCL)`＋`write`＋`fsync`＋`close`＋`rename`）約 250～265 微秒（四次跑）。
- 1 MB 的信分 11 次 `write`、再搬進 `new/`：約 7～16 毫秒，讀回來逐 byte 一樣。
- 讀 `status`：沒有信時約 36～51 微秒，`new/` 裡等著 1000 封時約 38～43 微秒（同一個量級；以前沒有信箱時是 40～49）。
- proc 被 SIGSTOP 時寄信會卡住（跟讀它的 `status` 一樣，是預期的）；SIGCONT 後那次寄信接著做完、信寄到。

## 照了草稿哪些【擬】

- 第 5 節：名稱小寫加底線、冒號後一個空白、沒有值寫 `-`；行的先後沒意思。
- 第 6 節：基礎三字 `stop`、`pause`、`resume`。
- 第 6 節【定】（使用者 11-25）：收下了、做的時候失敗＝`aos_ctl_state: failed`、原因在 `aos_ctl_error`；`done` 一定是做成了、`aos_ctl_error: -`。`rejected` 照舊（門口就不收、寫入失敗）。
- 使用者 11-26 定：寫 ctl 要等做完才回、做的時候失敗寫入就失敗——做成可選的 `reply_when_done()`（見「做完才回的 ctl」），預設的 ctl 不變；那一節裡的【擬】：失敗回 `EIO`、`hold_until_exit` 在 `Action` 回來時就回成功、卸載時回 `ECONNABORTED`、報 1 GiB 大小、不做逾時。
- 第 6 節鎖的細節：寫不進去＝那次開檔或寫入當場 EBUSY、不動 `aos_ctl_*`；`pause` 停住就算做完（放鎖）；`stop` 的做完是行程結束（`hold_until_exit`，鎖到退出，`aos_ctl_state` 停在 `doing`）。
- 第 7 節 `settings` 兩行 `aos_persists`、`aos_mailbox`（demo 沒有就寫 `-`；11-26 照草稿從 `aos_persist` 改名）；`aos_obey`：11-26 照草稿第 7 節當時的【擬】做的，demo 給了 `--obey` 才寫；12-05 草稿拿掉了這一行（obey 不放 proc 的 `settings`，見 [spec/obey.md](../../spec/obey.md)），demo 還沒跟著拿掉。
- 第 4 節保留名：demo 自己多擺的夾叫 `links/`，沒佔 `procs/`。
- 第 9 節【擬】：擺了信箱夾的 proc 在 `attrs` 寫 `aos_mailbox: yes`（demo 有）。`settings` 的 `aos_mailbox` 意思不變（掛了的時候信投到哪，硬碟上的；demo 沒有，寫 `-`）。

## 碰到的【開】與怎麼處理（都挑保守的，使用者看了不對就改）

| 碰到的 | 怎麼做 |
|---|---|
| 還沒收過指令時 `aos_ctl_state` 寫什麼 | `-`（跟 `aos_ctl_cmd` 一樣） |
| 被拒的那次算不算 `aos_ctl_count`、動不動 `aos_ctl_cmd` | 算、會動（被拒的原因也要在回饋裡，回饋講的是「最後一次」）；只有「鎖著被擋」的不動 |
| 被拒時寫入回什麼錯 | `EINVAL`（殼裡是 `write error: Invalid argument`）；鎖著是 `EBUSY` |
| 多行被拒的回饋 | 照不認得的字一樣記 `rejected`、`aos_ctl_error: LinesTooMany 2 lines in one write` |
| 參數不對（`slow x`） | 跟不認得的字一樣：`rejected`、`ArgumentsBad …`、寫入失敗 |
| 空寫入（`echo > ctl`） | 什麼都不動、回成功 |
| `aos_started_at` 的格式 | ISO 8601 本地時間帶時差（`2026-11-25T15:48:45+08:00`） |
| socket 叫什麼（第 9 節） | 沒定；demo 只為了測試叫 `sock`，不是標準名 |
| 掛載點放哪 | 呼叫的人給；測試全放 `~/.aos/scratch/proto9-procfs-1125/mnt/` |
| `_metainfo.json` 的內容 | demo 只放一行 `summary` |

**信箱與環境變數碰到的【開】**（都挑保守的）：

| 碰到的 | 怎麼做 |
|---|---|
| 一封信是一個檔還是一個夾 | 兩種都收（Maildir 是檔、proto8 aos-post 是夾）；信夾只有一層，裡面不能再開夾 |
| 上限的預設 | 一封 8 MiB、合計 4096 項、合計 64 MiB、一個信夾 64 個檔、`tmp/` 36 小時；都可改 |
| 超過上限回什麼 | 單封太大 `EFBIG`；項數、總量、檔數 `ENOSPC`。都算進 `refused`、原因記進 `last_refusal` |
| 項數上限數哪些 | `tmp/`＋`new/` 頂層合計；在 `tmp/` 開新的一項時就擋（早點失敗，不必寫完才知道） |
| 拒收回什麼 | 由 proc 的 `Accept` 自己挑；demo 用 `EPERM`（`Operation not permitted`），原因 `MailRefused ...` |
| demo 怎麼拒收 | 另一個 ctl 字 `refuse on|off`，不跟 `pause` 綁在一起 |
| 被拒的信 | 留在 `tmp/`、解封，寄的人自己刪（aos-post 會刪）；過期了也會被丟 |
| `take()` 的順序 | 照搬進 `new/` 的先後（不是 aos-post 的「有序名在前、照名字排」）；要照名字的 proc 之後再加 |
| 寄件人是誰 | 記搬進 `new/` 那次 `rename` 請求的 uid／pid；不擋 |
| `cur/`、信箱根 | 擺著、不能寫；所以 `aos-post send --ordered`（要在根開 `order.lock/`）寄不進來 |
| 搬出 `new/`、刪 `new/` 的、改 `new/` 的 | 一律拒（`EPERM`）：寄到了就歸 proc，只有 `take()` 拿得走；`cat` 照讀 |
| 名字 | `.` 開頭的不能搬進 `new/`（`EINVAL`；Maildir、aos-post 都說 `.` 開頭不算信）；控制字元、`/`、超過 255 字拒 |
| 過期怎麼算 | 寄的人最後一次動它（開、寫、截短、改名）起算，不看 `stat` 的時間（寄的人改得了那個） |
| 過期誰來清 | 不另開線：在 `tmp/` 開新東西、列 `tmp/`、`stats()` 時順手掃 |
| `fsync` | 一律成功 |
| 屬性快取 | 信箱裡的一切名字與屬性都不快取（`entry_valid`、`attr_valid` 都是 0），檔用 `direct_io` |
| `AOS_NAME_PID` 對不上、或格式不對 | 當沒給（不報錯），程式照沒給環境變數的情形走 |

**一次寫入的上限（11-29，改了、有測試、審查中）**：一次寫入最多 `Ctl::MAX_LINE`＝131072 位元組（128 KiB，連行尾換行）；超過的當場 `EINVAL`、`aos_ctl_state: rejected`、`aos_ctl_error: WriteTooBig at least N bytes in one write (at most 131072)`，後半截不會被當成另一道指令。以前的洞：核心把一次 `write` 照 max_write（128 KiB）**與每次請求最多幾頁**（沒談 `FUSE_MAX_PAGES` 時是 32 頁）切成幾次 WRITE；寫的人的緩衝不對齊頁時，一次請求只到 128 KiB 減掉頁內位置，所以連 128 KiB 以內的寫入也會被切成兩次，**每一段都被當成一道指令**（改之前的 demo 量到：`link` 加 13 萬個空白再接 `l0 t` 剛好 131072 位元組，被切成 `link`（`ArgumentsBad`）與 `l0 t` 兩道；`pause` 加 20 萬個空白再接 `stop`，`stop` 照做、demo 結束）。現在：FUSE 起動時核心有提供就談 `FUSE_MAX_PAGES`（Linux 4.20 起），每次請求最多 max_write 加一頁；max_write 改成 `MAX_LINE` 加一頁（135168），所以 131072 以內的寫入不管緩衝在哪都一次到，再大的第一段就超過 `MAX_LINE`、整次拒（第一段失敗，核心不送後面的段）。核心沒談成 `FUSE_MAX_PAGES` 的沒有這層保護（11-29 晚補了：上限降成 31 頁，見下一段）。信箱的寫入照舊照位置收，跟著每段變大一頁，沒別的影響（`mail.py` 照過）。`tests/ctl_wait.py` 的 `big` 驗了（預設的 ctl 與做完才回的各 4 條：131072 位元組在頁內位置 0、1、2049、4095 都是一道、131073 拒、20 萬空白後的 `stop` 沒做；對 HEAD 6319252d9 的庫跑 8 條裡 6 條失敗）。

**一次 `write()` 不會變成兩道指令（11-29 晚，審查 M2 之後，改了、有測試、審查中）**：上面那段只擋住「單一緩衝、不對齊頁」那種切法；審查找到另外三條路，一次 `write()` 照樣變成兩道指令，都重現了（對 HEAD db43f43c9 的庫）：

1. **writev 的緩衝太多**：核心每個緩衝至少算一頁，34 頁（`max_pages`）滿了就切。`writev` 35 個小緩衝（共 47 位元組）就變成兩次 WRITE：前 34 個一段、第 35 個一段，各當一道指令（做完才回的 ctl 兩道都跑；一般的 ctl 後段剛好碰到前段還鎖著才拿 `EBUSY`，看時機）。
2. **整段空白超過上限**：第一段（max_write＝135168）全是空白時，以前在查大小之前就當「空寫入」回 0，核心接著送後段，後段當成一道指令。
3. **沒有 `FUSE_MAX_PAGES` 的核心（4.20 以前）**：上面那層保護整個不在，原來的洞照舊。

改的：

- **ctl 開成串流**（`FOPEN_STREAM | FOPEN_NONSEEKABLE`，Linux 5.2 起）：沒有檔案位置，每次 `write()` 都從位置 0 寫起；核心把一次 `write()` 切開時，後段的位置是前面幾段的長度。回答的線看到位置不是 0（做完才回的 ctl 附加寫的第一次是它報的大小 1 GiB，也收）就拒：`EINVAL`、`aos_ctl_state: rejected`、`aos_ctl_error: WriteSplit write at offset N, not at the start: …`，`aos_ctl_cmd` 只記 `<N bytes>`（後段可能從設定的半中間開始，`Ctl::show` 認不出來，原樣記會把 env 寫進 status）。**拒過一次的那個開著的檔，之後的寫入一律拒**（`WriteSplit an earlier write on this open file …`），關掉重開才行：照短寫把剩下的重送的程式（例 Rust 的 `write_all_vectored`），重送的是新的 `write()`、位置 0，跟新指令分不出來，所以整個檔不收。只在核心的 FUSE 協議 7.31 起做這個檢查（那一定認得 `FOPEN_STREAM`）；更舊的核心同一個 fd 的第二次寫本來就從後面的位置寫，不能這樣分。
- **查大小移到「空白」之前**：整段空白但超過上限的也整次拒（`WriteTooBig`），後段不會送來。
- **沒談到 `FUSE_MAX_PAGES`**（舊核心，或測試用的 `Options::max_pages = false`、demo `--no-max-pages`）：一次 WRITE 最多 32 頁，所以 ctl 一次寫入的上限降成 **31 頁（4 KiB 頁＝126976 位元組）**——這麼大的單一緩衝不管在頁裡哪裡最多佔 32 頁、一次到；更大的被切時第一段至少 31 頁加 1 byte，超過上限、整次拒，後段不會送來。上限在 `WriteTooBig … (at most 126976)` 看得到，程式裡用 `Fs::ctl_max_write()` 拿（給 status、log 用；daemon 還沒接）。

**用法改變**（只在 ctl 上；信箱、事件流、純文字檔都不動，`mail.py`、`events.py`、`tree.py` 照過）：

- `pwrite`／`pwritev` 寫 ctl → 核心當場回 `ESPIPE`，伺服器收不到（以前照收，位置不管）。
- **用 `O_APPEND` 開 ctl（殼的 `>>`）→ `EINVAL`**（以前照收）。原因：附加寫的位置是核心記的大小，每寫一次核心就把它記大（寫過了檔尾），下一次的位置跟「被切開的後段」分不出來；不擋的話是「有時成、有時拒」（實測：兩次 `echo … >> ctl` 第二次被拒）。開檔之後才加的附加（`fcntl` 加 `O_APPEND`、`pwritev2` 的 `RWF_APPEND`）擋不到開檔這步，照位置規則：做完才回的 ctl 第一次收、之後拒；一般的 ctl 前面寫過就拒——都是寧可拒，不會變成兩道。repo 裡沒有人用 `>>` 寫 ctl（找過）。
- aio、io_uring 給了位置的寫入：位置不是 0 就拒（同上）。
- 同一個 fd 寫兩次照舊是兩道指令（串流：兩次都從位置 0）。

**剩下的（寫明、沒擋住）**：

- **writev 緩衝太多時，前段照樣當一道指令跑**——核心給的請求裡沒有「後面還有」的記號，前段的大小也看不出是不是被切過（34 個緩衝可以只有 34 位元組），回答前段時沒辦法知道。現在保證的是「一次 `write()` 最多一道指令」，不是「被切開的就一道都不跑」：前段可能是一道被截短的指令（例 `kill main` ＋後段的 ` KILL`，前段照預設的訊號做）。`write()` 回短的長度（前段的長度），回饋是 `rejected WriteSplit`（做完才回的 ctl 一定是；一般的 ctl 後段到的時候前段多半還鎖著，那時後段拿 `EBUSY`、回饋還是前段的，看時機）。要寫 ctl 就用一個緩衝、一般的 `write()`——殼的 `echo`、Python 的 `os.write`／`open().write`、C 的 `write` 都是。
- **舊核心上的 writev 也一樣**（32 個緩衝起就切）；**協議 7.31 以前的核心**連後段都認不出來，writev 的後段照舊會變成第二道指令。31 頁上限擋得住單一緩衝的切法。
- 沒在真的舊核心上試過：舊核心的路是在這台（6.18）用 `--no-max-pages` 不談 `FUSE_MAX_PAGES` 模擬的（核心照預設的 32 頁切，跟舊核心一樣【估】）；協議 7.31 以前的路沒法在這台模擬，沒試。

測試先寫：`tests/ctl_split.py` 35 條（`split` 每種 ctl 13 條：writev 35 個緩衝、前段照跑、照短寫重送、重開照收、135168／139264／200000 個空白後接指令、`pwrite` 位置 99 與 0、同一個 fd 寫兩次、`O_APPEND` 開檔與殼的 `>>`／`>`、`RWF_APPEND`、停得掉；`oldkernel` 每種 4 條：`--no-max-pages` 下 126976 位元組在頁內位置 0、1、3000、4095 都是一道，131072 位元組在同樣四個位置都整次拒 `at most 126976`、什麼都沒跑、一般的寫照收、停得掉；加最後一條沒有殘留）。對 HEAD db43f43c9 的庫：`split` 26 條裡 17 條失敗（一般的 ctl 的 writev 那條在 HEAD 也過：後段剛好碰到前段還鎖著、拿 `EBUSY`），`oldkernel` 起不來（HEAD 沒有 `--no-max-pages`）。審查的人的 `p2.py` 對改過的庫（daemon 在暫存副本編）：writev 35 → 只起了 `v1`、後段 `rejected WriteSplit`；135168 個空白接指令 → `WriteTooBig`；`pwrite` → `ESPIPE`；`O_APPEND` → `EINVAL`。

另外發現一件會影響「一次寫入一道」的事：**bash 的 `printf 'a\nb\n' > ctl` 會拆成兩次 write**，於是兩道各自被收（或第二道撞到鎖 EBUSY），不會被當成「多行就拒」。真正一次寫兩行（例 Python `os.write(fd, b"a\nb\n")`）才會被拒。測試用的是後者。

## 實測一：伺服器不回答、abort

`tests/probe_abort.py`（對 demo 送 SIGSTOP，草稿第 8 節【定】「被 Linux 暫停的算卡住」）：

```
mountinfo dev 0:89 -> connection 89; exists in /sys/fs/fuse/connections: True
one reader, server SIGSTOPped 1s: S wchan=request_wait_answer, rc=None
waiting = 1
after SIGKILL to it: Z wchan=0, rc=-9
two more readers 1s: S wchan=request_wait_answer / S wchan=request_wait_answer
waiting = 2
after abort: reader rc=1 stderr='cat: /proc/287553/cwd/status: Software caused connection abort'
after abort: reader2 rc=1 stderr='cat: /proc/287553/cwd/settings: Software caused connection abort'
mount still in /proc/mounts: True
stat mountpoint: ... Transport endpoint is not connected
ls /proc/PID/cwd/: ... Transport endpoint is not connected
server after SIGCONT: exited rc=0
mount after server exit: False ; dir exists: False
```

- **編號怎麼對**：`/proc/self/mountinfo` 第 3 欄是 `major:minor`（這裡 `0:89`），連線編號＝`major<<20 | minor`（major 是 0 時就是 minor），即 `/sys/fs/fuse/connections/89/`。那幾個檔的主人是掛的人，不用 sudo 就寫得了。庫的 `connection_id()` 只讀 mountinfo，不 stat 掛載點（stat 卡住的掛載會跟著卡）。
- **卡住**：讀 `status` 的人卡住（`waiting` 跟著加）。
- **寫 abort**：卡住的人**當場被放開**，拿到 `ECONNABORTED`（殼裡是 `Software caused connection abort`），退出碼 1。之後那個掛載變**死殼**：還在 `/proc/mounts`，`stat`、`ls`、`cat` 都是 `Transport endpoint is not connected`；因為伺服器還活著、站在裡面，`/proc/<PID>/cwd/` 也是同一個錯（不是 No such file）。
- 伺服器 SIGCONT 之後讀 `/dev/fuse` 拿到 ENODEV，庫叫 `on_gone`，demo 照正常結束走：`fusermount3 -u` 卸得掉、夾也刪了、退出碼 0。伺服器若不配合，就得靠 `cleanup_dead_mount(path, force=true)`（PID 還在，不 force 會回 `Alive`）。
- **跟草稿「殺不掉」不完全一樣**：伺服器被暫停時請求還排在核心裡、沒被拿走，卡住的人 **SIGKILL 殺得掉**（上面 Z）。玩具踩到的「殺不掉」（D 狀態）是伺服器已經把請求讀走、卻不回的情形。第一次跑時另見到第二個讀同一個名字的人卡在 `d_alloc_parallel`（D 狀態，排在前一個人的 LOOKUP 後面），那個殺不殺得掉沒測。
- 測試裡另有一組 `abort` 把這幾點斷言了一次。

## 實測二：在掛出來的目錄裡 bind unix socket

**做得到**，做成庫的選項（`add_dir(path, true)` 或 `Options::root_sockets`）。庫多做 MKNOD（只收 `S_IFSOCK`）與 UNLINK（只准刪 socket 節點）；開了的夾權限是 0755（`default_permissions` 要寫的權限才放 bind 過去）。demo `--socket` 在根夾 bind `sock`，從 `/proc/<PID>/cwd/sock` connect、送 `ping` 收到 `pong: ping`（測試 `socket` 組）。普通檔照樣建不了（CREATE、MKDIR… 回 EPERM）。

要知道的：開了之後，同一個帳號的別人也能在那個夾裡 bind 自己的 socket（只擋普通檔）；socket 節點在 unmount 時跟著掛載消失。路徑長度照 unix socket 的 108 字元限制，`/proc/<PID>/cwd/sock` 很短沒問題。

## 延遲與記憶體（`tests/bench.py 500`，兩次）

每次都是 Python 裡 `open`＋`read` 到底＋`close`（不含起 `cat` 行程），兩邊都只開一條回答的線；寫 ctl 是 `open`＋`write("resume\n")`＋`close`，撞到上一道還鎖著（EBUSY）就等一下重來、那次不算。中位數，微秒：

| | 第 1 次 | 第 2 次 |
|---|---|---|
| 普通檔（scratch） | 2.6 | 2.5 |
| C++ 讀 `status` | 40.0 | 48.9 |
| Python 玩具讀 `status` | 313.6 | 249.8 |
| C++ 寫 `ctl` | 31.1 | 36.6 |
| Python 玩具寫 `ctl` | 1525.1 | 1861.7 |
| 記憶體 VmRSS | C++ 約 4.2 MB | 玩具約 13.4 MB |

C++ 讀 `status` 比玩具快 5～8 倍，寫 ctl 快約 50 倍（玩具每道指令另開一條執行緒）；比普通檔仍慢約 15～20 倍（一次讀是好幾個 FUSE 來回）。

## 測試（`tests/run.py`、`tests/mail.py`）

`build/bin/fields-test` 5 條全過：同一個 struct 的純文字與 json 逐 byte 對照（攤平、`Embed` 不加 `.`、map 的鍵、空值 `-`／`null`、`OmitEmpty`、json 跳脫）。

`tests/ctl_wait.py` 45 條全過（見「做完才回的 ctl」；11-29 加 `big` 8 條，見「一次寫入的上限」）。

`tests/tree.py` 36 條全過（見「拿掉整棵」）。

`tests/events.py` 65 條全過（見「事件流」）。加了事件流之後（連同同一天「一次寫入的上限」的改動）整個 `make test` 全過：`fields-test` 5、`run.py` 40、`ctl_wait.py` 45、`mail.py` 36、`tree.py` 36、`events.py` 65（在工作副本的一份拷貝裡編、跑，沒動 `build/`）。11-29 晚加了 `ctl_split.py`（見「一次 `write()` 不會變成兩道指令」）之後：`fields-test` 5、`run.py` 40、`ctl_wait.py` 45、`ctl_split.py` 35、`mail.py` 36、`tree.py` 36、`events.py` 65，全過（一樣在拷貝裡；`mail.py` 的 proto8 `aos-post` 用的是 repo 裡編好的那支）。11-29 晚事件流第 2 輪審查 N-1、N-2 之後（`make test` 已經跑 `events_race.py`）：`fields-test` 5、`run.py` 40、`ctl_wait.py` 45、`ctl_split.py` 35、`mail.py` 36、`tree.py` 36、`events.py` 65、`events_race.py` 16，全過（在 repo 裡跑）。

`tests/run.py` 40 條全過（basic 19、kill 5、abort 3、socket 4、links 5、env 3，加最後一條「沒有殘留的行程與掛載」）。驗的有：status 八行；`pause` 後 `aos_phase: paused`；`slow 3` 進行中別人寫 `pause` 當場 busy、回饋沒動、`status` 照樣讀得到（約 5～9 ms）；兩人先開檔再先後寫第二個 EBUSY；不認得的字寫入失敗且 `rejected`；一次寫兩行被拒；收下了、做的時候失敗（`unlink` 不存在的）是 `failed`＋原因；`done` 時 error 是 `-`；`stop` 後退出、掛載與夾都沒了；`kill -9` 後 `/proc/<PID>/cwd` 馬上不見、死掛載留著、`--cleanup` 活著時不動、死了收得掉；abort；socket；symlink 隨時加、拿掉（拿掉後馬上走不到）；`AOS_NAME_PID` 三種情形（見上面「環境變數」）。

**寫進 ctl 回來只代表「收到」**（預設的 ctl；「做完才回」的見上面那一節）：收下的那一刻 `aos_ctl_state` 已經是 `doing`（回答的線上設的），做完才變 `done`／`failed`。測試凡是「寫 ctl、再看狀態」的，都要等那一道做完再看（11-26 查過兩支的全部測試）：`basic` 的 `pause` 原本看到 `aos_phase: paused` 就讀回饋（phase 是做到一半改的，`done` 還沒記）；`mail.py` 的 `take` 原本只等 `mail_taken` 加 1 就看 `mail_last_name`（計數在 `take()` 裡就加了，名字要做事的線做完才寫），`refuse on` 之後馬上寫下一道可能撞到還沒放的鎖——都改成寫完等 `aos_ctl_state` 不是 `doing`（`mail_more.py` 的 `ctl_done`）。

`tests/mail.py`（後半在 `tests/mail_more.py`）36 條全過（shell 3、half 3、clash 2、limits 5、refuse 3、take 3、stale 1、big 2、guards 2、folder 3、aospost 3、stopped 2、many 3，加「沒有殘留」）。掛載與暫存放 `~/.aos/scratch/proto9-mailbox-1125/`。驗的有：`attrs` 有 `aos_mailbox: yes`、`settings` 的照舊是 `-`；殼裡 `printf > tmp/a && mv tmp/a new/a` 寄到、`status` 的 `mail_*` 跟著動；寫一半的只在 `tmp/`、`new/` 看不到；搬進 `new/` 後還開著的 fd 再寫＝`EPERM`；撞名＝`EEXIST`（`rename` 與 `mv` 都是）、第一封原樣；`.` 開頭搬不進 `new/`；三種上限各自 `EFBIG`／`ENOSPC`、拿走與刪掉後又有空間；拒收時 `mv` 失敗、`new/` 沒東西、信還在 `tmp/`，關掉拒收同一個 `mv` 就過；`take` 拿最早的、計數跟著動、沒信時 `failed MailEmpty`；過期的檔與信夾被丟、新的留著；1 MB 的信逐 byte 一樣；不該做的九樣都擋下；信夾的形狀（aos-post 那幾步用殼做一次）；proto8 `aos-post` 實寄三種情形；被 SIGSTOP 時寄信卡住、SIGCONT 後寄到；1000 封等著時讀 `status` 一樣快。整支要放在 `timeout` 底下跑（`make test` 沒包；直接下系統呼叫的那幾步，伺服器真壞掉時會卡住）。

`many` 的「讀 `status` 一樣快」是量時間的，機器很忙時偶爾沒過：11-26 這台 load average 8～10 時（另有別的工作在跑），改之前與改之後的 demo 都量到過 200～340 微秒的一次中位數；兩隻交錯各讀 3000 次，中位數 54.0 與 55.3 微秒，一樣快。

收尾：`tests/common.py` 用 atexit＋SIGTERM 收——叫醒被暫停的、殺掉起過的、`fusermount3 -u -z` 卸掉 scratch 底下 `fuse.aosproc` 的掛載、刪空夾。只跑部分、或跑到一半被 `timeout` 殺掉也會收（實測過）。限時的殼指令到時只 kill、不等（卡在 FUSE 裡的人等不到）。

## 行數

庫（`include/`＋`src/`）2795 行（欄位表 `fields.hpp` 155）；demo 595 行；測試與量測 2438 行（11-29 晚事件流第 2 輪審查 N-1、N-2：`tests/events_race.py` 的 `slots`；之前 2765、595、2316，那是加了 `events_race.py`／`.cpp` 之後；再之前 2723、595、1971，是一次 `write()` 不會變成兩道指令、`tests/ctl_split.py`；再之前 2671、593、1780。11-29：加了事件流 `src/events.cpp`、`demo/events.*`、`tests/events*.py`，連同同一天「一次寫入的上限」、`Ctl::show` 的改動；11-26 加了 `remove_tree` 與 `tests/tree.py` 之後是 2251、487、1338，再之前 2155、431、1189）。每個檔都在 300 行以內，只有 `demo/main.cpp` 302（`src/answer.cpp` 300）：原本 391 行的 `answer.cpp` 拆成 `answer.cpp`（分派、屬性）與 `ops.cpp`（一般節點的較長操作），信箱另三個檔。

## 還沒做的

- daemon 的部分（`procs/`、`procs_ctl`、`procs_status`、卡住的檢查）：庫備好了零件（symlink 隨時加拿、夾與檔隨時加、整棵拿掉、ctl 可設字首、`connection_id`／`abort_connection`／`cleanup_dead_mount`）；舊的 aos-daemon（用過這些零件）11-26 收掉，最後一版在 commit `068bfb2fb`；現在的 [aos-daemon](../aos-daemon/README.md)（原本叫 aos-daemon2）用 FUSE 掛 `/aos` 給主 kernel 時才用這個庫。
- `remove_tree`：拿不掉 ctl 與信箱（含底下有的）；拿掉後核心手上的舊節點直到 FORGET 才放，庫不記（編號不回收，所以不會錯）。通知只送那個名字的上一層一個，底下的名字靠核心自己跟著丟。
- 各檔的 json 版（`status.json`…）：欄位表生得出來，檔還沒擺；`persists` 在目錄裡怎麼擺（草稿第 12 節第 4 條）。
- 卸載時回答的線 2 秒內醒不來（abort 也失敗）就只 detach、不關 fd；這時 `Fs` 若被解構，線會碰到已經釋放的記憶體——現在只有行程馬上要結束的情形會走到，沒處理。
- 回答的線只靠文件守規矩：`Producer` 裡硬去讀檔，庫攔不到。
- 事件流（11-29）：還沒接到 aos-daemon（下一步）；沒有「從某個序號接著讀」；擁有者重起序號從 1 來；卸載時給 EOF（調查時寫的是 `ECONNABORTED`，改成 EOF 讓 `cat` 正常結束，見「事件流」）；沒有逾時。
- 做完才回的 ctl：沒有逾時；訊號只放開等的人、不取消指令（`Action` 沒有叫停的辦法）；一個 ctl 一個開關，同一個檔不能有的字做完才回、有的不用。
- 收到的請求長度、名稱都有防越界，但沒做模糊測試；INIT 只對過這台的 7.39。
- 別的 Linux 帳號、bwrap 沙箱裡用 socket：沒測。
- 信箱：plumber 那種「一個只寫的檔 `msg`」、socket 上的一行一則、各檔的 json 版都沒做。`aos-post send --ordered` 寄不進來（要在信箱根開 `order.lock/`）。`link()` 式的投遞（老的 qmail 那樣 `link tmp/x new/x` 再 `unlink`）不收。信只在記憶體裡：proc 一死，還沒 `take()` 的信就沒了（草稿「收到後還沒處理就死：介面不保證」）。`new/` 裡找名字、拿最早的一封都是線性掃，幾千封還好，再多要換資料結構。
- 沒進 `proto8/cpp/Makefile`、沒進 code map 與 `_index.json`（只准寫這一夾）。
