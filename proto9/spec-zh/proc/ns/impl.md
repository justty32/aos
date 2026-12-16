這份是 namespace 規範的實作檔：標準實作各組件在各系統上靠什麼，與巢狀的 `mem`、`cpu` 在 Linux 上的實況；每一節的標題就是那一條的標題。

# ns：實作

← [ns](readme.md)

這個檔裡的規範都不要求：別的實作可以用別的辦法把 proc 關起來，只要 proc 拿到的是清單給的。

## fs：看得到哪些路徑

- 在 Linux 上：靠 user namespace 加 mount namespace，例如 bwrap；系統關掉非特權 user namespace 的做不到。遮在看得到的東西底下的，是一個打不開、列不出的空夾或空檔；其餘看不到的路徑就是不存在。
- 在 Windows 上：靠權限擋，例如 AppContainer。看不到的是沒權限。
- 其他 unix（例如 macOS）：靠系統的沙箱擋讀寫。看不到的是沒權限。

## net：網路

在 Linux 上：靠 network namespace。在 Windows 上：靠系統的沙箱不給這台機器以外的網路，例如 AppContainer。

## ps：行程

在 Linux 上：靠 pid namespace，`/proc` 也只有自己的。

## mem 與 cpu：用量上限

在 Linux 上：靠 cgroup v2，要有交給這個帳號管的 cgroup（例如 systemd 的使用者工作階段）；沒有的做不到。在 Windows 上：靠 job object。

## 只能往內縮

在 Linux 上用 systemd 的使用者工作階段時：裡面的碰得到工作階段，它的 cgroup 就開在外層的旁邊、不在底下，外層的 `mem`、`cpu` 不算它；碰不到的，`mem`、`cpu` 根本做不到。要外層的上限完整，就別讓它碰到工作階段（遮掉 `/run/user/<uid>`）。
