hr2-box-tools-1224：關進盒子的 agent，它的 shell 和 write_file 現在照清單做：清單給的夾讀得到、寫得到；sock 和網路清單點名才給；測試寫好了，還沒跑。

# hr2-box-tools-1224

← [12-24](../README.md)｜計畫 [hardrules-1224 第 2 條](../hardrules-1224/build-plan.md)（A2 A3 B3 B23）。依據他的原話：選項框「乙 十條照順序全做」；「四條線現在派，測試交給 Duet」。這台今天不跑測試，下面全部只靠讀。

## 做成什麼

| | 以前 | 現在 |
|---|---|---|
| 關著的 agent 用 `shell` 跑的指令 | 只看得到工作夾 | 加上清單 `ro`、`rw` 列的夾和檔 |
| 那些夾裡別的 proc 的夾（`kernel/`）、sock | 工作夾裡的看得到 | 都蓋掉；清單點名才給 |
| 指令的網路、sock | 永遠沒有 | 清單寫 `"shell": {"net": "on", "sock": ["/x/.sock"]}` 才有，看 `X/ns/list.json` |
| 指令的環境變數 | 固定九個名字 | 多 `AOS_KERNEL`、`AOS_USER_KERNEL`；`agent tools add -- $AOS_HOME/tool/base/shell GH_TOKEN` 再多給，`agent tools get shell` 的 `argv` 看得到 |
| `write_file` | 只有工作夾 | 關著的：加清單 `rw` 的夾；沒關的：掛工具時寫夾名 |

清單列了卻沒給的，輸出裡有一行 `[note]` 說原因。規範：`proc/ns/main-detail.md`「shell: the shell tool」、`impl.md`。

## 現有的設定會怎樣

- 關著的 agent：清單 `rw` 的夾，`shell` 和 `write_file` 從此寫得到（它的 CLI 本來就寫得到）。不要它寫的改列 `ro`。
- 工作夾裡的 sock、別的 proc 的 `kernel/`，指令以前看得到，現在看不到；要用就在 `shell` 的 `sock` 點名。
- 每個指令開跑前要先看過這些夾，很大的工作夾會慢一點（最多 6 秒）。
- `rest` 是 `ro`、`open`，或沒寫 `fs` 的：指令只拿得到**列出來**的，跟以前一樣不會看到整台機器。
- 沒關起來的 agent：只差多兩個環境變數。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 鍵名 `shell`、`net`、`sock` | 照調查裡的字 | — | 清單 |
| 列的夾太大、看不完 | 不給，`[note]` 說 | 寫清單的人在 `sock` 也點名那個夾，就不看直接給 | 清單 |
| 工作夾太大、看不完 | 照給並說明：深處的 sock 可能沒蓋到（以前是完全沒蓋） | 還不能設 | `nsinner.py` 的 `LOOK` |
| 自己的實例 | 點名也不給（連自己的 `.sock`） | 還不能設 | `nsinner.py` |
| 路上有連結放在指令寫得到的夾裡 | 不給，`[note]` 說；不然指令可以把連結改指別處 | 清單寫實際路徑 | 清單 |
| 看的時間、數目 | 6 秒、500 個 | 還不能設 | `LOOK`、`COVERS` |

## 沒做、要知道的

- 工作夾包住 agent 自己的實例時，`shell` 照舊整個不跑。hr11 把這種夾遮起來以後可以放寬，沒動。
- `write_file` 寫 `rw` 夾時，不管裡面有沒有別的 proc 的夾：清單給它寫，它就寫得到。自己的實例照舊不寫。
- 蓋 sock 只管指令開跑那一刻；跑到一半新開的 sock 沒蓋。
- 指令要經過的夾釘住以後，跨過它搬檔會變成複製加刪除（`mv` 自己會做），硬連結跨不過去。
- 清單 `rw` 的單個檔，`write_file` 不寫（`shell` 可以）。

## For Duet

跑 `proto9/test/run <home> --only ns-shell ns-list ns-limits`，再跑全套。要有 bwrap，不要用 root 跑。

| 測試 | 要看到 | 不過最可能是 |
|---|---|---|
| `ns-list` 的 `shell-key-*`、`shell-merge-*` | 全過 | `nslist._check_shell`、`merge` |
| `ns-shell`：`list-*`、`door-*` | 清單的夾讀得到；`ro` 寫不進；沒列的沒有 | `nsinner.Box` 的擺法；輸出是 `BoxFailed` 就看 bwrap 那句 |
| `cover-*`、`named-*`、`own-*` | 看不到 `SECRET`，連不上沒點名的 sock，點名的連得上 | `nsinner.look`、`_named` |
| `net-*` | 沒寫、清單關網路的只有盒子自己的介面；`on` 跟主機一樣 | `--share-net`；兩邊一樣時印 NOTE 跳過 |
| `env-*`、`note-*` | 名字給了才有；壞名字 `ToolBad`；`[note]` 後最後一行是 `exit: 0` | `shelltool`、`agentsrc.tool_get` |
| `wf-*` | 給的夾寫得進，其他 `OutsideCwd`，換成連結的 `LinkOutside` | `writefile.roots`、`pick` |
| `swapped-*`、`closed-*`、`above-*`、`in-covered-*` | 指令改連結、關夾、搬上層的夾，下一次還是拿不到；搬夾失敗 | `moved_by`、`_shut`、`_pins` |

在舊程式上，`list-*`、`door-*`、`named-sock-*`、`wf-boxed-rw-*`、`shell-*` 會不過。最可能被碰壞的舊測試：`ns-shell` 原有的（bwrap 的參數順序、環境不再用 `--setenv`）、`ns-limits` 的 `shell-not-boxed`、`audit-misc` 的 `p-self-fork` 與 `p-weak-model`、`agent-cli`（`tools get`）、`ns-cwd` 一類 hr11 新加的。

## 怎麼驗的

語法檢查、`end-check`、讀；冷審兩輪（沒看過過程的 agent）。第一輪抓到五個洞：指令在清單的路徑上放連結，下一次就拿到連結指的東西；`hide` 蓋住時自己的實例露出來；`chmod` 讓下一次看漏；塞滿工作夾讓它看不完；`write_file` 跟著換掉的連結寫出去。第二輪又抓到：搬動上層的夾可以把工作夾換掉、把蓋住的東西搬到點名的路徑；關掉列在裡面的夾會讓它漏蓋。都補了（路上的夾釘住，搬不動），多數有測試；塞滿的只擋住數目，時間不夠那種照上表。第二輪補的沒有再審一輪。
