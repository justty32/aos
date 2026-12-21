abstract unix socket 的一頁計畫：關住的 proc 沒寫 net:"off" 時連得到這台機器上的 abstract socket，要不要擋、怎麼擋，待他裁。

# abstract unix socket（audit 07 N7、04 M3）

## 現況

- abstract unix socket（名字以 `@` 開頭、沒有檔）不歸 `fs` 管；只有 `"net": "off"`（bwrap `--unshare-net`，箱子自己的網路 namespace）擋得到。
- 規範已寫明：`proto9/spec/proc/ns/main-detail.md:63`「An abstract unix socket is no file: only `"off"` blocks it.」（audit-fix-sec-1220 補的）。程式與規範一致，不是錯，是洞的大小問題。
- 這台（公司 WSL，12-21 看 `/proc/net/unix`）：**沒有 abstract 監聽者**；名字帶 `@` 的六個都是 systemd 連到匯流排的已連線端（狀態 03），連不進去。audit 列的 X11、ICE、nvidia 監聽者是家機（6.18）上的；X 沒 cookie 拒連。
- 實際能做什麼壞事：看機器上有哪些 abstract 監聽者、它們自己驗不驗身分。家機上要另查一次（dbus 若走 abstract 就要當真）。

## 選項

| | 做法 | 好處 | 壞處 |
|---|---|---|---|
| A（推薦） | 不動，維持規範寫明的界線 | 零成本；`hidden`＋`net:"off"` 本來就是唯一「算關住」的組合（規範已直說） | 沒寫 `net` 的箱子仍連得到 abstract socket |
| B | 有 `fs` 且沒 `net:"off"` 時，在箱子裡先套 Landlock `LANDLOCK_SCOPE_ABSTRACT_UNIX_SOCKET`（順便 `SCOPE_SIGNAL`）再 exec 目標 | 不斷網就能擋；也補上「沒 ps 時能對外送信號」 | 要 Linux ≥ 6.12（Landlock ABI 6）；**公司 WSL 是 6.6（ABI 3）做不到**，家機 6.18 可以：兩台行為不同；要在 bwrap 和目標之間多一支小程式（ctypes 叫 syscall）；這台測不了 |
| C' | 一律 `--unshare-net`，要網路的箱子經這台的代理出去（`pasta`、`slirp4netns` 這類，這台沒裝） | 每台都擋得住，箱子仍有網路 | 要裝新東西、多一層；規範的 `net` 意思要改寫 |
| C | 有 `fs` 就預設 `--unshare-net`，要網路另寫新值（如 `"net": "on"`） | 每台都擋得住 | 改預設＝改規範與所有清單；eca 叫模型要網路，現有清單全要改；是大方向 |

seccomp 不行：過濾器讀不到 `connect` 的位址內容，分不出 abstract 與檔案 socket，只能整個擋 unix `connect`，會連 `fs` 給的 socket 一起擋掉。B 的變體：核心不支援時印警告或不起（要他定哪個）。

## 推薦

A。理由：規範已把界線講清楚；B 在這台測不了、兩台不一致；C 是改預設的大題。若他想擋，先做 B 並只在家機驗，公司這台照 A，規範寫「核心支援時」。

## 要他裁的

A 不改行為，線上先照 A（不動）。要他裁的只有要不要再往前：

1. 要 B 嗎（家機上做與驗；公司 6.6 做不到，那時警告還是不起）？
2. C、C' 不建議，除非他想把「關住預設斷網」當方向。
