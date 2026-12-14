這份是「kernel、agent 預設不寫 log，kernel 預設不寫不讀 registry」的施工計畫（使用者 12-14 晚；只擬，沒動規範與程式）。

> 我看了一下現有的~/aos9/run/，發現kernel和agent都會默認寫log。希望他們預設不寫，要用的話得用--log log.txt那樣。然後kernel吃registry，我希望也是預設不寫不讀，有需要的話要用req的方式請他在stdout輸出，然後我們自己dump，至於如果proc太多的話，還可以設定要一次產幾個，第幾個分頁。

重啟那題他已經定了：「預設應該是重啓後找不回。有要找回的話，那就在設定中選擇registry要有」。之後還會有 portable 規範：「未來會有一個規範，用於說自身保証能夠在關閉後重新找回，也就是portable」。

分檔：[01-規範逐條](01-規範逐條.md)（原句→新句）｜[02-程式與驗證](02-程式與驗證.md)（逐檔改點、跟另一條線撞到的檔、驗法）。

## 結論

1. **log 只有一個開的人，就是 kernel。** agent 自己不開檔，只往 stderr 印；檔是 kernel exec 時開的（`kernlib.launch`），最上層 kernel 的 `K/log` 是它自己開的（`kernel` 第 27 行）。所以只要改 kernel，預設就不寫了：沒給 `--log`，stdout、stderr 接到 `/dev/null`。例外有兩支程式直接寫 `X/log`：`eca-llm`、`builtin/mail_gate`，改成檔已經在才附加，不建新檔。
2. **`--log <路徑>` 在 exec 時給**（`kernel exec --log log.txt <target>`；最上層用 `kernel K --log log.txt`）。相對路徑從那隻的根基算，所以 `log.txt` 就是 `X/log.txt`，`X log` 照 proc 第 10 條找得到。這個設定跟著那隻 proc 走，start、wake 都沿用；起了之後不能改。
3. **registry 預設關**：名單只放在記憶體，不寫檔也不讀檔，kernel 重啟後找不回原本的 proc。要找回，就在 `K/kernel/conf.json` 寫 `{"registry": "on"}`，開了才寫、才讀，做法跟現在一樣。
4. **dump 走擴充 `ls`，不另開新操作**：加 `-n K -p P` 分頁，加 `-j` 讓每隻 proc 印成一行 JSON。由用的人自己 `> 檔`，kernel 不存。
5. 改 **33 個檔**：規範 15、程式 14、說明 4。其中 **6 個跟 aosm-default-1214 撞**，排在它後面施工。

## 現況證據（`~/aos9/run`，只讀）

6 個檔，都是 0600：4 份 log（`root/`、`eca-claude/`、`repo-aos/`、`repo-aos/…/main/`），內容是 `kernel: starting`、`agent: up`、`timer: started` 這類行；2 份 registry.json（root、repo-aos），記每隻 proc 的 kind、target、cwd、status、pid，有的還有 ns、env（存的是值）。

## registry 是什麼、誰靠它

`K/kernel/registry.json`（`kernreg.py`）：每次 exec、add、rm、狀態變了就整份重寫，kernel 起來時讀一次。旁邊還有 `rename.json`，是 rename 做到一半當掉時拿來補完或退回的紀錄。

| 誰 | 靠它做什麼 |
|---|---|
| kernel 自己 | 重啟後叫醒記 sleeping 的 proc，被 kill -9 時記 running 的也一起叫醒（第 24 條）；stopped 的照樣能 start、能 `rm --kill`；記得 `--cwd`、`--env`；rename 中途當掉時補完或退回 |
| `mailput.py` | 收件人沒有 door 時，讀 registry 的 `ns` 判斷它是不是關在 namespace 裡 |
| `install/aos9-up` | registry 是空的就當成第一次起 |
| `install/aos9-switch` | 換版時改寫 registry 裡的路徑；換完靠「有 registry.json」找出每個 kernel，再核對成員 |
| p9ft、aos 工具、lualib | 不靠它（p9ft 直接讀碟） |

### 拿掉以後會失去什麼（關著時）

1. kernel 重啟（ctl stop 後再起、kill -9、重開機）後名單是空的：sleeping 的不會醒，stopped 的不能 start、不能 `rm --kill`，`ls` 也看不到。本體夾、信、對話、`save.json` 都還在碟上，只是 kernel 不認得它們。
2. 一層層往下全斷：root 不記得 repo-aos，repo-aos 就不會起，它底下的 main 也不會。帶 as-kernel 的 agent 重起後，它的子 agent 一樣找不回來。
3. 同名被擋：`exec --name main` 會因為碟上還留著舊的 `procs/main` 而失敗（第 35 條），要人去處理那個舊夾。
4. **換版重起後，窗口那幾隻員工不會回來**，除非活樹開了 registry。aos9-switch 那套「重起後每隻成員都要在 running」的核對也就沒有依據了。
5. `mailput` 判斷不了收件人是否關在 namespace 裡，會當成沒關；被關的一定有 door，缺口很窄。
6. 好處：`--env` 的值（可能是密鑰）預設不再落到碟上。

## 「設定」放哪：推薦 `K/kernel/conf.json`

- **exec 參數不行**：kernel 第 1 條規定 exec 不帶 argv。被 exec 起的 kernel（repo-aos）和帶 as-kernel 的 agent 都收不到參數；只有最上層那一個能吃 argv，等於要做兩套。而且下 exec 的人不一定知道子 proc 是不是 kernel。
- **meta 不行**：`X/meta.json` 是擴充的登記（擴充通用規範第 6 條），另一條線正在改；以後 portable 多半也登記在那裡（見下節）。
- **原始碼夾 `S/kernel/conf.json` 不夠**：最上層 kernel 沒有 S；找不找得回是這棵樹的事，不是範本的事。
- **`K/kernel/` 剛好合用**：kernel 起來第一件事就要知道該不該讀名單，所以這個開關得跟名單一樣跟著根基走、活過重啟。名單本來就放在 `K/kernel/`（第 26 條、請求規範第 9 條）。最上層 kernel、被 exec 起的 kernel、帶 as-kernel 的 agent（`X/kernel/conf.json`）三種都用同一個寫法。
- 起來時讀一次、每次寫名單前再讀一次：跑著時打開，最晚 kernel 停時就存下來。關著時舊的 registry.json 不讀也不刪。

## 之後：portable

- **怎麼接**：registry 是 kernel 替 proc 記住，portable 是 proc 自己保證找得回，兩條路並存，不互相取代。以後 kernel 起來時，就算 registry 關著，也可以認領碟上自稱 portable 的本體；registry 開著時以名單為準。也可以給 `"registry"` 多一種值，例如只記 portable 的那些。這些到時候再定。
- **不擋到它的四個做法**：① `"registry"` 的值用字串 `"on"`、`"off"`，不用 true/false，以後要加第三種值有位置；② 開關放在 kernel 自己的夾裡，不碰 proc 本體的 `meta.json`，因為 portable 是 proc 的性質，以後應該登記在那裡，兩邊不搶同一個檔、同一個鍵；③ 不用 portable、restore、recover 這類以後 portable 可能要用的字，`registry` 只指 kernel 的名單；④ 關著時碟上留下的舊本體夾不刪也不改，留給 portable 以後認領。

## 新 req 提案（名字都待審）

`K kernel ls [-l|-j] [-n K [-p P]]`。照 proc id 排序，一頁 K 個，印第 P 頁，P 從 1 起算，不給就是 1。

- 頁數超過最後一頁：什麼都不印，返回碼 0。K 或 P 不是正整數、或只給 `-p` 沒給 `-n`：返回碼非 0。
- 不印總數（`ls | wc -l`）；兩次呼叫之間名單變了，頁會錯開。
- `-j`：一隻 proc 一行 JSON，有 `id`、`kind`、`status`、`target`，有才出現的 `cwd`、`log`、`ns`、`env`。`env` 只列名字、不列值（第 36 條）。

為什麼擴充 `ls`：它本來就是「列出底下的 proc」（第 12、20 條），第 6 條允許加參數；另開 dump 照搬 registry 就得印 env 的值，違反第 36 條。`-l` 的欄位不動，因為 aos9-switch 用 awk 讀它。`-n` 跟 mail `ls -n` 同一個字母，但意思是「一頁幾個」，不是「最後幾個」。

## 要他拍板（只問方向）

1. **家機活樹要不要開 registry？** 推薦：root、repo-aos 兩個 kernel 都開。不開的話，每次換版或重開機，窗口那幾隻員工都要重新 exec，對話和信還在碟上，但要人手接回去。
2. **dump 要給全部欄位（`-j`），還是 `ls -l` 那三、四欄就夠？** 推薦給 `-j`：cwd、log、env 名字只有它看得到；不要的話少一個新旗標。
