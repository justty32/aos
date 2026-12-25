kernel 把它起的 proc 關進命名空間的那一半：讀清單、合併、在 Linux 上照做。

# lib/proc/ns

← [lib](../../README.md)｜規範：[spec/proc/ns](../../../spec/proc/ns/readme.md)

## 入口

- `ns-run`：kernel 起一個要關起來的 proc 時跑的是它，不是人打的。`ns-run [systemd-run ... --] BWRAP [bwrap 的選項...] -- PROGRAM`：讓 bwrap 自成一個行程組，SIGTERM、SIGINT 轉給裡面的程式本身，退出碼照程式的回，不留東西。`kernns` 經 `aos_path.prog('ns-run')` 找到它。

## 模組

- `nslist.py`：命名空間的清單：讀一個清單檔並檢查、把幾份合成一份（哪條 `ro`、`rw` 輸給 `hide` 在這裡一份一份算）、寫紀錄。出錯時說清單檔與鍵，不說 env 的值。
- `nsbwrap.py`：合好的清單在 Linux 上怎麼做：fs、net、ps、ipc 用 bwrap，mem、cpu 用 systemd 的使用者 scope（cgroup v2）；起之前先說這台做不到什麼（做得到才記住，做不到下次再試）。只有 mem、cpu 的清單只開 scope，不用 bwrap（`limits_command`）。
- `kernns.py`：kernel 怎麼關它起的 proc：讀哪幾份清單（共用的 `X/kernel/ns.json` 在前，再來是 `exec --ns` 的檔，每次起之前重讀）、一定給的、紀錄寫在 `P/ns/list.json`。kernel 的 `kernexec`、`kernlib` 用它。
- `kernnsplace.py`：一次起動的各個「放哪裡」與為它們開的 fd（`Plan`）、不另外給就看不到的有哪些（`Sight`，含自己的 `/tmp`），以及它可能自己改寬了命名空間時為什麼不起（`widen_why`）。
- `kernnscwd.py`：工作夾是起它的 kernel、或包著它時給什麼（`judge`）：認得哪些是 kernel 本身的（清單沒點名就不給），其餘一個個放進唯讀的框；上面每一層 kernel 同一條。工作夾就在 kernel 本身裡面的，照要的給。什麼都不擋起動。
- `kernnsneed.py`：關起來的 proc 要跑起來需要什麼，唯讀給（`needed`）。程式路上的連結（含資料夾的連結）照 execve 那樣一個個走（`link_chain`），連結本身由 kernel 在裡面照原樣做成連結（`nsbwrap` 的 `link`），不是綁上去。
- `kernnsrec.py`：紀錄 `P/ns/list.json` 與暫存夾 `P/ns/tmp`，寫入與清空都不跟著連結走（`write_record`、`drop_record`、`fresh_tmp`）。
- `nskeys.py`：Linux 的 keyring：`ns-run` 起箱子前換一個新的空 session keyring（`join_new`）；`ipc` 是 `"own"` 時 `nsbwrap` 交給 bwrap 一段 seccomp，三個金鑰系統呼叫都答 ENOSYS（`refusing`），因為同帳號的 user keyring 只靠換 session 擋不住。
- `kernmailguard.py`：關起來的 proc 的本體裡，寄信的人會跑或會寫的那幾處（`agent/mail/.exec` 等），kernel 每次起之前在外面重做一份，`kernns` 再把那幾個夾綁回原處、`agent/mail` 唯讀。不管是不是 agent 都做。
- `nsinner.py`：箱子裡再一層的箱子（給 `shell` 工具用，不是 proc）：cwd、清單 `ro`／`rw` 列的、全新的 `/tmp`、`$AOS_HOME` 與 sys 唯讀，自己的實例永遠不給；先把這些夾看過一遍（`look`，限時），裡面的 kernel 夾與 sock 蓋掉，清單的 `shell` 列了才給（網路也是）；自己的 pid／ipc／uts／cgroup、不能再開 user namespace；`/proc` 先試新的，被拒就不給，絕不綁外面的。`make` 先用無害指令試過才給 argv，做不起來給原因；`limit_self` 在 exec 前設 oom_score_adj、RLIMIT_NPROC、RLIMIT_FSIZE。不用 `kernnsneed.needed`（它會加來源夾）。
