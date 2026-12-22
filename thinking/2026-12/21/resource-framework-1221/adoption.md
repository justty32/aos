resource-framework-1221 的採納表與待他裁的選項框：第四輪檢查（astra、argon）與審查（sol7）挑的每一點收了沒、怎麼改，以及 A～D 四題。

# 採納表與選項框

← [README](README.md)｜合稿 [design.md](design.md)｜改法清單 [round4-fixes](round4-fixes.md)

## 一句話

合稿 design.md 第一版（11.6 KB）三方都沒簽「同意」：astra 挑 2 處、argon 挑 6 處、sol7 審出 8 處加一題新岔路。opus 收成 18 條改法交 fable，fable 全改完（14.0 KB），只在第 9 條留一行異議。改後沒再請 astra、argon 複簽。

## 採納表

| 來源 | 挑的錯 | 收不收 | 改成（design.md 節） |
|---|---|---|---|
| astra | 計數器變小時只給該欄 null，跟計票的「整對拒絕」不同 | 收 | 整對不能比（§4） |
| astra | 刪掉已算過的帳也算斷：「少 20、多 30」看不出 | 收 | 刪帳要換 epoch 或改給普通 stat；只搬檔不換（§4） |
| argon | measurer 的 exec 與 req 用詞不一致，違反 base call.md | 收 | 兩邊同詞（§6）；fable 異議：call.md 允許物件後直接接動作，`<domain>` 不是必要。opus 看 call.md：fable 對，「同詞」才是重點，不影響設計 |
| argon | 「每欄一個數字」跟 label 字串、物件值矛盾 | 收 | 值照格式：label 字串、其他數字；物件值另成 D 題（§2、§5） |
| argon | `sub` 與 `diff` 參數順序相反 | 收 | 一律（earlier, later）（§2、§8） |
| argon | 說 lib 不讀寫檔，但 `ops` 要跑程式 | 收 | 「除了 ops」（§8） |
| argon、sol7 | 現在的帳列沒有 `calls`、eca 記的是 `cpu_sec` | 收 | 寫明要先投影，未知 token 留 null、不當 0（§3、§9） |
| argon、sol7 | `limit_reading` 說不清做什麼，kind 對不上 `per` | 收 | 只挑一個數；`per` 規則留在各 validator，遷移不改行為（§8、§9） |
| sol7 | 宣稱只能放數字，裝不下他說的「aos 物件」資源 | 收 | 新增 D 題 |
| sol7 | 活的 `readings` 沒說自己提供哪些格式，兩邊對不上 | 收 | 每行帶 format，無參數時全列（§3、§7） |
| sol7 | attention `check` 不是同形狀，只是乾跑的前例 | 收 | 改措辭（§5） |
| sol7 | measurer 的對象怎麼給、exit 3 之後結果從哪來、誰打的分 | 收 | subject 走 stdin；之後怎麼拿照各自的方式；人打分時 by 是人（§6） |
| sol7 | `add` 加的是差量還是快照沒說 | 收 | 加的是相鄰時段的量；兩個 gauge 快照相加不是用量（§2） |
| sol7 | eca `--again` 重算的是帳，不是 cgroup 計數器 | 收 | 兩條 series；跑完前的最後讀數不算整次（§4） |
| sol7 | 用宣稱的起動記憶體做准入是政策，不是遷移 | 收 | 改成「可以」（§9） |
| sol7 | A、B、C 選項不夠公平 | 收 | A 註明只適用資料夾物件；B 改寫成兩邊各自的好處；C 註明 readings 有前例的是字，不是格式（§11） |

沒有不收的。fable 額外動的（自己說了）：`readings [<format>]` 可帶參數、`limit_reading` 拿掉 fmt、為了大小刪了 §9 幾句說明；都在 18 條的意思內。

## 待他裁

**A. 自己宣稱的那份檔叫什麼**
- **`X/cost.json`（推薦，三方都接受）**：用他自己說的「cost」，跟 `limits.json` 同一家；缺點是檔裡還有前置（needs）與特性（traits），名字只講了消耗。
- `X/exec.json`：名字說的是「exec 這件事的說明」；缺點是聽起來像怎麼啟動的設定。
- `X/profile.json`：中性；多一個新名詞。
- 不論哪個，都只適用資料夾形式的物件，單一可執行檔沒地方放。

**B. 資源自己的 `.add`／`.sub` 放哪**
- **放在格式那一夾、一次吃兩個運算元（推薦，三方都接受）**：一份程式服務所有值，值本身可以是普通 JSON；缺點是離他「資源底下有 .add/.sub」的字面遠一點。
- 放在每個值身上、吃另一個運算元：最貼他的原話，值自己管自己的行為；缺點是有自訂運算的值都得是 aos 物件，普通 JSON 就沒有自訂運算。

**C. 跟 proc 要讀數的那個詞**
- **`readings`（推薦，三方都接受）**：`limit/ways.md`、`attention/main.md` 已經用這個字；不跟 base 的 `stat` 撞。
- `stat`：他自己的字；缺點是 `aos req X D stat` 和 `aos stat X` 是兩回事卻長得像。
- 不論哪個，概念上仍叫「stat 介面」。

**D. 宣稱與 stat 能不能裝「物件形式」的值（審查新冒出的）**
- **兩種都可以（推薦）**：他說的「資源可以是 json 或 aos 物件」在宣稱裡也成立，例如 trust 的證據；不跑自訂運算的讀者把它當看不懂的一塊，跳過。
- 只能放普通 JSON：讀者都簡單；物件形式的資源只能出現在 stat 或宣稱以外的證據裡。
