這份是 `aos-boot`、`aos-shutdown` 的規劃入口：現況、兩支的介面、`conf/*.env` 拿掉後東西各去哪、過渡、要不要進規範、施工順序與驗法（只寫計畫，沒施工）。

# aos-boot 與 aos-shutdown 規劃（12-14 晚）

← [2026-12-14](../README.md)｜線 aosboot-plan-1214 寫計畫；施工是線 aosboot-1214（[04](04-施工與驗證.md)）；日索引那一列沒加

> 以後應該會用aos-boot和aos-shutdown取代

> 然後既然以後是直接aos-boot固定起一個root kernel，那conf/xxx.env這套也不需要了。

> $AOS_HOME/bin/aos-boot yyy，這就是起一個最初始的kernel，yyy就是這個kernel的所在

同一晚已定、這裡照著走的：換版四行（shutdown → pull → 刪掉重裝 → boot）、讀不懂舊樹就停下說一句不覆寫不遷移、安裝不查誰在用、log 要 `--log` 才寫、registry 預設開（見 [換版與更新](../換版與更新-1214/README.md)、[log與registry](../log與registry預設不寫-1214/README.md)）。

## 結論

1. **兩支都很薄，零件 kernel 都有。** 起＝`kernel [--log 名] yyy` 丟到背景；停＝`aos req yyy ctl stop`；記住誰在跑、下次叫醒，是 kernel 自己做的（第24條），兩支都不碰名單。暫存夾實測（假 HOME、HEAD 的程式）：起 0.09 秒；三隻（含一個巢狀 kernel 與它底下一隻）停 0.07 秒，再起全醒。
2. **`conf/*.env` 整套可以丟，沒有東西要搬。** 家機 `~/aos9/conf/` 只有一份空的 `root.env`；公司機照 12-14 的紀錄也是。它管的事各有現成的去處（下表）。
3. **aos-boot 要等 kernel 先補兩處**，不然做不到他定的「讀不懂就停、不覆寫」。HEAD 實測：名單不是 JSON 會被當成空的，下一次 exec 就把舊檔蓋掉；名單少一個鍵時 kernel 一聲不吭就結束，前景跑也不印字。
4. **實測挖到兩個坑**（細節在 [01](01-現況與實測.md)）：
   - 同一個 yyy 再起第二個 kernel：第二個搶走 sock；第一個還活著、帶著它的 proc，卻再也叫不到，`ctl stop` 只停到第二個。
   - 收到 SIGTERM 五秒內不結束的 proc 掛在巢狀 kernel 底下：停完它還活著，下次起它不會醒，沒有 log 就沒有任何一句話。家機的 main 正在這個位置（root → repo-aos → main）；eca 收尾要幾秒沒量。
   所以 aos-shutdown 停完一定要看有沒有留下的行程。第一個坑要 kernel 自己擋（拍板第 1 題）。
5. **不寫進規範。** 規範已經有的夠用：最上層 kernel 的起法（kernel 第29、38條）、`ctl stop` 與 `state`（proc 必答）、執行中的東西不放 `AOS_HOME`（佈局第11條）。丟到背景、清環境、補 PATH、等幾秒，是我們這套基礎實作的做法；別人的實作怎麼起停都可以。
6. **做好就能換，不用等改名。** 兩台現在的樹直接 `aos-boot ~/aos9/run/root` 就接得上（樹的格式沒變，`conf/` 沒人讀了）。

## 兩支的介面

```
aos-boot [--log <name>] <root>      exit 0 up, or up already | 1 did not come up | 2 bad use
aos-shutdown <root>                 exit 0 down, or down already | 1 not clean | 2 bad use
```

輸出一行英文，錯誤以 `error: aos-boot: …` 開頭。逐狀況與字句在 [02](02-兩支的介面.md)。

| aos-boot 遇到 | 怎樣 |
|---|---|
| yyy 不存在、是空夾 | 建好、起、`up: <root> (pid N)` |
| yyy 是樹（有 `kernel/`） | 起；kernel 照名單自己叫醒（registry 關著就一隻都不醒，不另外說） |
| 已經在跑 | 不動它，`up already`，退 0 |
| 名單讀不懂 | kernel 停下、說是哪個檔；轉述那一句，退 1，檔不動 |
| yyy 在 `AOS_HOME` 裡、不是空的又不是樹、是檔、`-` 開頭 | 退 2，什麼都不建 |
| 上一輪留下的 proc 還活著 | 照起（kernel 不會起第二隻），多印一行 note 與 pid |

| aos-shutdown 遇到 | 怎樣 |
|---|---|
| 在跑 | `ctl stop`，等 30 秒；kernel 把在跑的收掉、記 sleeping |
| 叫不到但 kernel 行程還在 | 改送 SIGTERM（效果同 `ctl stop`，實測）；不送 SIGKILL |
| 30 秒沒停 | 說一句與 pid，退 1，不殺 |
| 停了還有 proc 活著 | 列 pid，退 1，不殺（p9ft 掛載不算） |
| 已經停了 | `down already`，退 0（有留下的照列、退 1） |
| yyy 不是樹 | 退 2 |

**環境**：`AOS_HOME` 要在環境裡（佈局第1條），而且要是這支 aos-boot 自己所在的那份安裝，不是就退 2（改名那陣子兩份安裝並存，擋混用）。kernel 拿到的是下指令那個殼的環境，去掉 `AOS_HOME` 以外的 `AOS_*`，PATH 最前面補 `$AOS_HOME/bin`（給 agent 讀的說明教它們直接打 `aos req …`）。

**不做的**：不起 eca（那是他的第二句）、不讀任何設定檔、不管掛載、不關 eca 沒關的畫面、不做開機自動起。

## conf/*.env 裡的東西各去哪

| 原本 | 以後 |
|---|---|
| 哪些 kernel 要起（一份 `<名>.env` 起一個） | 不要了。固定一個 root；其他 kernel 是 root 底下 `kernel exec --name <名> $AOS_HOME/src/kernel` 起的 proc，名單記著，boot 時自己醒 |
| 每個 kernel 自己的環境變數（例：第二個帳號的設定夾） | `kernel exec --env NAME=VALUE`（kernel 第36條）：跟著那隻 proc、往下傳，值存在名單（0600） |
| 整棵樹共用的環境變數 | 下 `aos-boot` 那個殼的環境。換一個殼起，整棵樹的環境就跟著換；要固定的用上一列 |
| 第一隻 eca 的工作夾（`AOS9_CWD`） | 他第二句的 `--cwd` |
| 樹放哪（`AOS9_ROOT`、`AOS9_RUN`） | yyy 這個參數 |
| 成員範本 `conf/<kernel>/<範本>` 與 `.from`、`.hire`（窗口員工那套） | 兩台現在都沒有。自己的原始碼夾放自己的夾（佈局第13條），位置自己定；重抄範本是 `aos9-switch` 的事，跟著它刪 |
| 窗口員工的名單 | 就是 kernel 的名單（`yyy/kernel/registry.json` 與各層的）；沒有另一份 |
| llm 設定（模型、金鑰檔路徑） | 本來就不在 `conf/`：在 llm 原始碼夾的 `llm/conf.json`；自己的那份照安裝說明放 `AOS_HOME` 外面 |

## 要他拍板（只問方向）

1. **kernel 自己擋「同一個根起第二個」，並在 `yyy/kernel/pid` 記 pid，好嗎？** （出處更正：12-13「pid 檔不要了」是窗口自己加的，不是他定的；`yyy/kernel/pid` 在 kernel 自己的夾，合請求規範第9條、kernel 第26條，不相衝，見 [04](04-施工與驗證.md)。）要：結論 4 的第一個坑擋得住，兩支不用從行程表的命令列認 kernel（`--log` 那次三支腳本就為這個改過）。不要：照舊從命令列認，手動 `kernel yyy` 撞上跑著的那個時照樣搶 sock。推薦：要。
2. **做好之後不等改名，兩台直接在現在的樹上改用這兩支；兩台都換過就刪 `aos9-up`、`aos9-down`、`aos9-switch`、`aos9-switch-p9ft`，好嗎？** 好處是沒有兩套並存的日子，改名那次要改的東西少四支。公司機要多做一次：`home` 現在是連結，要換成真的夾。推薦：好。

## 新名字（照規矩先審再做）

`aos-boot`、`aos-shutdown`、yyy、`--log` 是他的字。新的只有兩個：`aos-boot --log <name>`（原樣交給 `kernel --log`）、`yyy/kernel/pid`（第 1 題）。程式放 `proto9/aos/`，裝到 `lib/aos/`、連進 `bin/`，不多新夾名。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-現況與實測](01-現況與實測.md) | 現在怎麼起停、`conf/` 管了什麼、接手與丟掉的、暫存夾實測 |
| [02-兩支的介面](02-兩支的介面.md) | 逐狀況、字句、背景常駐、環境、kernel 要補的 |
| [03-過渡與施工](03-過渡與施工.md) | 兩台怎麼換、什麼時候刪、為什麼不進規範、`aos-mount`、施工順序、驗法 |
| [04-施工與驗證](04-施工與驗證.md) | 施工、驗證、`run/user` 實查、沒照做的 |

## 他的回答（12-14 晚）

「兩題都按照推薦。」——kernel 自己擋同一個根起第二個、pid 記在 `yyy/kernel/pid`；做好後兩台直接換用，都換過就刪 `aos9-*`。
