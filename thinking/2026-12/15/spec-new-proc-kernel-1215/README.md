這夾是 proc、kernel（含 as-kernel）從 `proto9/iface/other/proc`、`proto9/iface/kernel` 搬進 `proto9/spec-new/proc/` 的紀錄入口：新檔樹、四塊怎麼分、抽了哪三樣共通的拆掉 proc 與 kernel 的圈、刪改幾處、還留著的提到後面、新名字、一處對不上；逐條對照與清單在分檔（已施工，沒 commit）。

# proc、kernel 搬進 spec-new（12-15 晚）

← [2026-12-15](../README.md)｜fable 規劃兼施工，另派一隻逐句審；日索引那一列沒加（窗口加）

## 依據（使用者 12-15 晚，家機；窗口轉來的原文）

- 「接下來應該是proc和kernel。幫我歸在proc/底下」
- 互相需要：「有互相需要的，那就將共通的東西提取出來，就像是寫java的時候那樣」；之後改成「盡量」不要互相引用。

寫法照 `proto9/spec-new/writing.md`，擺法照 `structure.md`；條文重寫、意思不動。前幾輪在 [spec-new-base-1215](../spec-new-base-1215/README.md)、[spec-new-req-1215](../spec-new-req-1215/README.md)、[spec-new-ext-home-hook-1215](../spec-new-ext-home-hook-1215/README.md)。

## 結論

1. proc 是頂層規範 `proto9/spec-new/proc/`，排在 base 後面；kernel 是它的子領域 `proc/kernel/`。`spec-new/readme.md` 加了 proc/ 一列，第一行跟著改。
2. 舊的 62 條（proc 19、kernel 40、as-kernel 3）都搬了，一條一個標題，沒有併條、沒有掉條。
3. proc 與 kernel 的圈拆掉了：抽三樣共通的放進 proc，proc 的條文不再出現 kernel、agent。proc 舊檔頭「需要 agent・原始碼」也一起解掉。
4. 刪 18 處（版號、來歷、提到後面的舉例），改寫 16 處，規則都沒變。
5. 還留著的提到後面：kernel 單向提到 agent（as-kernel 支線與四處細項）、proc 主線提到自己的支線 log 一處。沒有兩份互相點名的地方。
6. 舊條文自己對不上的一處（as-kernel 收請求的第三種路徑），照 kernel 現行的寫；推薦不用他裁。

## 新檔樹（bytes）

```
proto9/spec-new/
├── readme.md                 加一列 proc/、改第一行            1149
└── proc/
    ├── readme.md             簡介、夾裡有什麼                   1507
    ├── main.md               主線九個標題                       3469
    ├── main-detail.md        主線三條的邊角                     1022
    ├── pause.md              支線：ctl pause、ctl resume         617
    ├── cwd.md                支線：cwd、cwd set（含細項）         605
    ├── log.md                支線：log 十條（含細項）           6324
    └── kernel/
        ├── readme.md         簡介、夾裡有什麼                   1928
        ├── main.md           主線：收請求、exec、kill、共通、add、rm、ls、procs、本體   4521
        ├── main-restart.md   主線：停了再起、收拾、kernel 底下的 kernel   3996
        ├── main-detail.md    主線兩檔的邊角                     5422
        ├── exec.md           支線：exec --cwd、--name、--env     3775
        ├── log.md            支線：log、exec --log              5082
        ├── rename.md         支線：rename                       3238
        ├── registry.md       支線：名單存檔的開關               1670
        ├── ls.md             支線：ls 分頁與 -j                 1517
        └── askernel.md       支線：as-kernel                    3665
```

十六個新檔共 48 KB，都在上限內（readme 4 KB、其他 8 KB）。舊夾 `proto9/iface/other/proc/README.md`、`proto9/iface/kernel/README.md`、`proto9/iface/kernel/as-kernel.md` 第一行補了「已搬到…，這裡凍結。」

## 四塊

- proc：必答的幾條是主線（連同抽出來的兩個標題與一句話的 `src`）；可選的 pause／resume、cwd、log 是三條支線。
- kernel：舊分件 01、02 扣掉 log 與 `--cwd` 是主線，切成 main.md 與 main-restart.md 兩檔；exec 的旗標、log、rename、名單存檔的開關、ls 分頁與 -j、as-kernel 是六條支線。
- 細項：主線的在 main-detail.md，支線的在各自檔尾。

## 抽了什麼共通的（都放 proc）

| 抽什麼 | 放哪 | 效果 |
|---|---|---|
| 「起它的那一方」與 target | proc/main.md | proc 只寫那一方該做什麼（接 log、收拾留下的 state、等它停），kernel 開頭說自己就是那一方 |
| 絕對路徑怎麼認 | proc/main.md | 從舊 kernel 第9條搬來；proc 的 `cwd set` 與 kernel 的 `exec`、`add`、`--cwd` 都指這條 |
| log 找檔的名字與順序 | proc/log.md「找檔」 | 不再指 agent・原始碼；agent 搬進來時反過來指 proc |

proc 原句裡 kernel 專屬的那半（5 秒、`exec --log`、`AOS_PROC_SELF`、start／sleep／wake）都在 kernel 那邊，多數本來就有，補了三句。逐句在 [02-抽共通](02-抽共通.md)。

## 要他裁的

沒有。一處對不上（as-kernel 第三種收請求路徑）推薦照 kernel 現行的兩種，已照這樣寫，細節在 [04](04-互相提到與新名字.md)。

## 新名字（交審）

- 夾：`proc/`、`proc/kernel/`（他指定）。
- 檔：`pause.md`、`cwd.md`、`log.md`（proc）；`main-restart.md`、`exec.md`、`log.md`、`rename.md`、`registry.md`、`ls.md`、`askernel.md`（kernel）。除了 `restart`、`askernel` 都是指令或鍵本來的字。
- 詞：「起它的那一方」（舊 proc 就有的說法，升成標題）、P（kernel 規範裡 proc 的本體）、「帶了 kernel 領域的 agent」（舊文的「帶擴充as-kernel的agent」）。

來由與備選在 [04](04-互相提到與新名字.md)。

## 審查

另派一隻逐句對舊 62 條與新檔（只讀）。結果：條都對得到，數字與返回碼沒抄錯，X 與 P 沒弄反，標題沒重名，細項的鍵都對得上，沒有條號、版號、跳兩層的連結。

必修 2 筆，已改：

- proc/log.md 細項「誰開檔」：原本一點看「有沒有人起」、一點看「有沒有人開」，手動跑起來再 add 進 kernel 的 proc 兩點都中。改成都看「有沒有人替它接好」；怎麼知道已經接好由那一方的規範寫（kernel 是 env 有 `AOS_PROC_SELF`）。
- proc/main.md「有 sock 的 proc 也收 state 與 log」：`X log` 的 stdout 原本寫「是 X 的 log」，會被讀成整份，改成「最後一段」。

建議 12 筆，都照改了：補回一個半句、幾句從不相干的清單底下移出來、`ls -l` 的例子把 TAB 寫出字、幾處指路與用字。紀錄 01、02、03 的四處小錯也改了。

## 還沒跟上的（這次不動）

- install、speccheck 仍讀舊夾。
- base/req 上一輪留的四處「proc 規範」可以補成 `aos規範/proc`；base 另一隻在改，沒動。
- 別的舊規範引用「kernel 第N條」「proc 第N條」的地方，等它們搬。
- agent 搬進來時：再看 askernel.md 的「停與再起的順序多一步」要不要搬去 agent 那邊；舊 as-kernel 檔頭那句「agent 第27條講的是沒帶 kernel 領域的 agent」寫進 agent 那一條。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-逐條對照](01-逐條對照.md) | 舊條 → 新檔與新標題；「關掉時」各句去哪；換了的寫法 |
| [02-抽共通](02-抽共通.md) | 抽出來的三樣；proc 裡點名 kernel、agent 的 16 句各怎麼處理 |
| [03-刪改](03-刪改.md) | 刪的 18 處、改寫的 16 處 |
| [04-互相提到與新名字](04-互相提到與新名字.md) | 先後、還留著的提到後面、對不上的一處、新名字表、自己定的 |
