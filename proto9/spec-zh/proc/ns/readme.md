這份是 aos namespace 規範：把一隻 proc 關起來跑，只給它清單上寫的：看得到哪些路徑、哪些能寫、連不連得到網路、看不看得到別人的行程、能用多少記憶體與 CPU、帶哪些環境變數。

# ns：namespace 規範

← [proc](../readme.md)

ns 的領域名是 `ns`。一隻 proc 的 namespace 是它看得到、用得到的世界；沒關的，跟起它的那一方一樣。起它的那一方可以照一份清單把它關起來。清單是一個 JSON 物件，一個鍵是一個組件，各管一件事，可以隨意組合：`fs`（路徑）、`net`（網路）、`ps`（行程）、`mem` 與 `cpu`（用量上限）、`env`（環境變數）。

關起來不改路徑，也不改它是一隻 proc。關著的再起東西，只給得出自己有的。清單上有一樣做不到，就不起。kernel 怎麼照清單關它起的 proc，寫在支線。

寫清單的人、做起它的那一方的人（例如做 kernel 的人）、要知道自己被關成怎樣的 proc 要讀。

這份需要系統能替一串行程另外定它看得到什麼、用得到多少，而且不用管理員權限。六個組件都做得到的是 Linux：靠 user、mount、network、pid namespace 與 cgroup v2。其他系統做得到其中幾樣。

## 由來

同一台機器、同一個帳號起的 proc，彼此的檔、家目錄、網路都碰得到，要擋只能靠講的。這份定下怎麼寫「這隻只給這些」，讓起它的那一方照著關。各系統、各實作怎麼做到，這份不管。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | namespace 與清單（是什麼、關起來、清單）、組件（`fs` 與它一定給的、路徑不變、`net`、`ps`、`mem` 與 `cpu`、`env`）、規矩（合併、只能往內縮、做不到就不起、關著的照樣是 proc、登記） |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：清單與路徑的寫法、各系統不一樣的地方、合併的例子、失敗時怎麼說 |
| 支線 | [kernel.md](kernel.md) | kernel 怎麼關：`exec --ns`、共用的清單 `X/kernel/ns.json`（它起的每一隻都關）、不把 kernel 自己交出去、外面的人從 P 跑的程式、停與再起、`ls -j`；細項在檔尾 |
| 實作 | [impl.md](impl.md) | 規範不要求：標準實作各組件在各系統上靠什麼（bwrap、namespace、cgroup v2 與 systemd 的使用者工作階段、AppContainer、job object），與巢狀的 `mem`、`cpu` 在 Linux 上的實況，與 Windows 實作的不同 |

會跑的：沒有。
