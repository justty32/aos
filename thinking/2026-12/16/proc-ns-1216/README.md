這份是 12-16 替 proc 設計 namespace（把一隻 proc 關起來跑）的工作筆記：設計、依據的原話、跟原型差在哪、挖到的邊角、要使用者定的名字與題目。

# proc-ns-1216：namespace 規範

← [12-16](../README.md)

依據：使用者 12-16「讓fable去規劃設計namespace, bwrap這種的，放在spec/proc/底下」。新寫 `proto9/spec-new/proc/ns/`（英文正本）與 `proto9/spec-zh/proc/ns/`（中文），各四個檔；`proc/readme.md` 兩版各加一列，頂層 `readme.md` 兩版的 proc 那兩處加上 ns。沒動 `spec/`、`base/cmd`、`proto9/iface`、程式，沒 commit。

## 依據的原話

| 段 | 他說的 | 落在哪 |
|---|---|---|
| 268、301 | 「之後我們會做namespace kernel」；沒列的「先從全都看不到開始做吧」，三種「都可能想要」 | `fs` 的 `rest`：`hidden`（預設）、`ro`、`open` 加 `hide` |
| 300 | 「先甲然後乙」（先擋檔案，再檔案、網路、行程都擋） | 組件 `fs`、`net`、`ps` |
| 386、504 | proc「所見到的世界，就是namespace」；看不到就等於不存在 | 「namespace 是什麼」 |
| 389 | namespace「有大有小，大的可以被稱作kernel，小的就只是…針對特定做事」 | 誰跑一支程式都可以關；kernel 是支線 |
| 422 | 「提供一個標準規範讓大家遵守」，另有通用 lib 與常用的 namespace | 這份是規範；lib 與現成清單見待問 |
| 451、495 | kernel「盡量使用namespace」；「盡力就好」；「能自由組合的組件」：網路、mem/cpu、/usr、~/ | 一個鍵一個組件、沒寫的不管；`mem`、`cpu`；地方的名字 `sys`、`home`；可以只做幾個組件 |
| 477 | 清單漏列，去寫「直接失敗」 | `fs`「往不能寫的地方寫，直接失敗」 |
| 704、12-14 晚 | 請 agent 成為「有限制namespace的那種」kernel；「底下起的一律關，當然，各家有各家的實作」 | 共用的清單 `X/kernel/ns.json`；由來寫怎麼做到不管 |

第 386 段的 other_decl（先找自己的、再找對方的）、第 705 段的 `.cd` 與 `--view` 是把東西掛到別的路徑，這份沒做：他說那塊「先cut」，這份反過來定了「路徑不變」。

## 設計

- 放法：子領域夾 `proc/ns/`，排在 kernel 後面。它有自己的主線、細項、支線，一個檔放不下；它要提 kernel，而 proc 自己的支線不該提子領域。
- 清單是 JSON 物件，一個鍵一個組件：`fs`（`rest`、`ro`、`rw`、`hide`）、`net`（`off`）、`ps`（`own`）、`mem`、`cpu`、`env`。沒寫的鍵不管。
- `env` 是一串名字：起它的那一方自己的 env 只帶列出的下去，`[]` 一個都不帶；那一方替這隻另外給的（kernel 的 `AOS_PROC_SELF`、`AOS_KERNEL`、`--env`）照給。名字寫全、沒有萬用字元，合併時加起來。
- `fs` 一定給：自己的根基、cwd、自己的暫存夾（`X/ns/tmp`）、跑得起來要的（target、`$AOS_HOME`、`sys`，唯讀）。`hide` 遮不掉這幾樣：活樹在 `~/aos`，不這樣定的話遮 `home` 就把自己遮掉。
- 合併只有一條：給的（`ro`、`rw`、`env` 的名字）加起來，限制的取嚴的。同一條管 `--ns` 給好幾份，也管共用清單加 `--ns`。
- 只能往內縮：關著的再起東西，只給得出自己有的。要鬆不掉的界線，就把那個 kernel 自己關起來；這就是他說的掛在另一個 kernel 底下的 kernel。
- 做不到就不起：清單壞了、路徑不在、這台機器做不到寫了的組件，都不起、用英文說哪個鍵。
- 登記：實際用的清單寫在 `X/ns/list.json`，裡面只能讀。agent 撞牆時讀得到自己被關成怎樣，才能回報要補哪一條。
- kernel 支線：`exec --ns <清單檔>`（可多個、記路徑、每次起重讀）；`X/kernel/ns.json` 在就每一隻都關；關著的看不到管它的 kernel；`start`、`wake` 重關；`ls -j` 多 `"ns"`。
- 作業系統：主線只寫要做到什麼。細項一行一個系統：Linux 靠 user、mount、network、pid namespace 與 cgroup v2；Windows、macOS 只寫到「例如」，沒實測。

## 跟原型（agent-1207 的 kernns.py、ns-run）差在哪

| 原型 | 這份 |
|---|---|
| 清單是 target 的原始碼夾帶的 `S/kernel/ns`，文字檔，一行 `ro`／`rw`／`mail` 加路徑 | JSON；由叫 `exec` 的人（`--ns`）與 kernel（`ns.json`）給，原始碼夾帶的不讀 |
| 只有檔案，網路照開，行程一律隔開 | 六個組件各自開關 |
| 清單給到 kernel 的根基或包住它的路徑就拒絕 | 直接列才拒絕；包住的照給，kernel 那塊照樣看不到 |
| `mail R` 只給 R 的信門，並護住自己的信門 | 沒寫：信是 agent/mail 的事，排在 proc 後面，該由那份寫 |
| `ls -l` 多第四欄 `ns` | `ls -l` 不動，只在 `ls -j` 加鍵 |
| kernel 沒了，ns-run 把裡面收掉 | 沒寫，見邊角 |

程式沒改。照這份做要改 kernns.py 的讀清單、kernlib 的旗標與名單、kerncalls 的 `ls`。

## 挖到的邊角

- `rest` 是 `ro`、`open` 時擋不住請求：唯讀的地方照樣連得上 unix socket，看得到別的 kernel 的 sock 就能請它起一隻沒關的。這兩種只擋誤寫，要擋住得用 `hidden`。這台用 bwrap 實測過（唯讀加關網路，socket 照連）。已寫進細項。
- 沒寫 `env` 的清單，target 照樣拿到 kernel 整份 env，金鑰跟著進去。寫了 `env` 卻沒列 `PATH`、`AOS_HOME`，多半跑不起來；細項有提醒。
- eca-claude 關起來至少要給：Claude 帳號夾（能寫）、網路、它的工作夾。`net` 現在只有全關，關了它就問不到模型。
- Windows 上請求走本機 TCP，`net: off` 要留那幾個位址，做起來不容易，多半會落到「做不到就不起」。
- cgroup v2 在 WSL 上不一定交給使用者，`mem`、`cpu` 可能做不到。沒實測。
- kernel 沒來得及收就死了：kernel 規範說它起的照舊留著，原型的 ns-run 會把關著的收掉。兩邊不一樣，這份沒寫。
- 共用清單壞掉時一隻也起不來，再起時的叫醒也全失敗，直到修好。這是照「做不到就不起」推出來的，後果不小。

## 裁定（使用者 12-16，都照建議）

- 名字與鍵照寫的：`ns`、`--ns`、`X/kernel/ns.json`、`X/ns/list.json`、`X/ns/tmp`；`fs`、`rest`（`hidden`／`ro`／`open`）、`ro`、`rw`、`hide`、`net`（`off`）、`ps`（`own`）、`mem`、`cpu`、`sys`、`home`。
- 原始碼夾自己帶的清單不讀。
- `--ns` 只能多給，限制取嚴的。
- 寫了的組件做不到就不起。
- 現在就加 env 組件，只有列出的名字帶下去。鍵名 `env`、值是一串名字，這兩樣是我暫定的，還要他點頭。

## 待辦

- `net` 的「只准這幾個去處」：要關 eca 時再加。eca-claude 要網路才問得到模型，現在關它就不能寫 `net`。
- 現成的清單（常用的 namespace）與通用 lib 放哪：以後。放 `$AOS_HOME` 要動 base/home。
- 原型的 `mail` 行（信門）：另開一題，寫進 agent/mail。
- kernel 沒來得及收就死了時，關著的留不留：kernel 規範說留，原型的 ns-run 會收。要定一邊。
- 程式還沒照這份做（見上面對照表）。

## 檢查

- 連結：`linkcheck.py`：`proc/` 底下兩棵樹 0 壞。整棵樹現在 spec-zh 有 7 個壞的，都在別人正在寫的 `agent/eca/claude/`。
- `spec/.exec <proc> --same-as <另一棵的 proc>` 兩個方向都答 `ok`。整棵樹跑會退 1，講的是別人進行中的 `webchat`、`agent/eca/claude`、`base/call.md`，沒有一行在 `proc/`。
- 檔案清單：兩棵樹各多 `proc/ns/` 四個檔，除 `spec/.exec` 外一樣。
- 標題：`proc/` 與頂層 readme 原有 147 個一個沒少，各新增 48 個；細項的鍵都對得到主線或支線的條，沒有重名。
- 大小：readme 英 2580、中 2296；其餘最大 7354（英 main-detail.md），都在上限內。

沒跟上的：`spec-new/readme.md` 的版號沒動。

- 使用者另裁：env 寫了就全部要列，沒有一定帶的名字。
