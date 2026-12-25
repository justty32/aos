涵蓋：現況

## 現況

- 使用者正在用的樹下面叫「活樹」；兩台的 repo 都是 `~/repo/aos`，只有 `main`。
- **活樹是 `~/aos/run`**（兩台都是；使用者 12-17：「aos/run就是aos proc們的所在，不要亂動。活樹是~/aos/run，~/aos底下那些是啥你要自己去查。」）：跑著的 kernel 與底下的 agent、它們的對話、信、log 都在這。公司那台的根是 `~/aos/run/root`（12-23 起底下是 `guanyu`、`llms`、`peer`、`repo-aos`、`user`；`llms/` 裡有 `api-local`（原 `llm-local`）、`api-proxy`（原 `llm-proxy`）、`eca-kernel`、`webchat-maigpt`，`peer/` 裡有 `duet`、`manjaro`，`repo-aos/` 裡有窗口 `alt`、`comp-wsl`、`chores`、`argon`、`astra`、`qwen4`、`sol`～`sol9`，和 alt 的備援 `alt-backup`（[說明](../deploy/alt-backup.md)）），家機的根是 `~/aos/run`（12-23 晚起底下是 `llms`、`peer`、`repo-aos`、`user`；`llms/` 裡有 `api-proxy`（原 `llm-proxy`）、`eca-kernel`，`peer/` 裡有 `comp-wsl`（原 `peer-comp-wsl`），窗口 `main`、`alt` 在 `repo-aos/` 裡）；公司那台 12-16 前在 `~/aos9`，已不在。
- **`~/aos` 底下其他的不是活樹**（12-17 在家機實地看的，對過各自的說明）：
  - `home`：安裝，就是 `$AOS_HOME`（[proto9/install](../../../proto9/install/README.md) 裝出來的複本：程式、出廠的原始碼夾、工具、手冊、規範）。活樹的行程跑的是這裡的程式；換版是整個刪掉重裝，由窗口做。還沒刪的 `home-<日期>`、`home-backup` 照名字是舊安裝的備份（家機現在沒有）。
  - `peer`：港口，跟另一台過信（[proto9/tool/peer](../../../proto9/tool/peer/README.md)）。`peer/<機器名>` 是一個連結，連到活樹裡那隻港口（家機 `comp-wsl` → `run/kernel/procs/peer/kernel/procs/comp-wsl`；公司 12-23 起 `manjaro`、`duet` → `run/root/kernel/procs/peer/kernel/procs/<機器名>`），走進去就是活樹；`peer/.src/` 是那隻的原始碼夾，`peer/.work/` 是它的工作夾。
  - `mnt`、`mnt.ctl`：`aos-mount` 把活樹掛成一棵唯讀的資料夾樹給人逛（[p9ft](../../../proto9/tool/p9ft/README.md)），`mnt.ctl` 是它的控制 socket。家機有（殼設定的 alias 把 `~/aos/run/` 掛到 `~/aos/mnt`）；公司那台也有掛：`~/aos/mnt` 看到的是 `~/aos/run/root`（例 `~/aos/mnt/llms/api-proxy`）。裡面每隻的 `@real` 通到真的位置，寫進去就是寫進活樹。
  - `scratch`：暫存（12-17 起，見下面[「暫存夾放哪」](../../skills/dispatch/hard-rules.md#暫存夾放哪)）。兩台都有。
  - `persist`：12-16 起兩台都沒有。
  - `watch`：看門狗的政策與狀態，只有公司那台有（見 [dev-env「看門狗」](../deploy/watchdog.md)）。
  - 公司那台 `~/aos` 底下 12-23 看到的是 `home`、`mnt`、`mnt.ctl`、`peer`、`run`、`scratch`、`watch`。
- proto8 那一代的 `.stack`（每台各有各的、不進 git，使用者 11-23「直接變成.stack，然後把它git ignore，就這樣。換機那一套就不用了。」）一樣不碰。樹裡的 agent 派出去的每個子 agent，Bash 都帶著活樹的 `AOS_*` 變數。
- proto8 那一代的 `AOS_HOME` 是 `~/repo/aos/proto8`：跑的是那裡 `install.py` 產的 `bin/`（指令）、`lib/`（工具與共用套件），**改 `py/`、`cpp/` 存檔不會動到它，在那份 proto8 跑 `install.py` 才換**。`knowledge/`、`frontend/` 不經 install.py、直接讀，存檔即生效；`templates/` 要重抄進樹才生效。`~/.local/bin` 不放 aos 的東西。
- 各條為什麼、踩過什麼 → AGENTS/library.md 的 [行程與環境](../../library/pitfalls/process-env.md)。
