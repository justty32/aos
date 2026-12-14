這份是「kernel、agent 預設不寫 log；registry 照舊預設開、設定才關」的施工計畫與做完的紀錄（使用者 12-14 晚；12-14 晚審查後照改、施工完）。

> 我看了一下現有的~/aos9/run/，發現kernel和agent都會默認寫log。希望他們預設不寫，要用的話得用--log log.txt那樣。然後kernel吃registry，我希望也是預設不寫不讀，有需要的話要用req的方式請他在stdout輸出，然後我們自己dump，至於如果proc太多的話，還可以設定要一次產幾個，第幾個分頁。

重啟那題他先說：「預設應該是重啓後找不回。有要找回的話，那就在設定中選擇registry要有」，又提到之後的 portable：「未來會有一個規範，用於說自身保証能夠在關閉後重新找回，也就是portable」。**最後改口**：「算了，registry還是預設開，好了。」

分檔：[01-規範逐條](01-規範逐條.md)（審查前擬的原句→新句，留作對照）｜[02-程式與驗證](02-程式與驗證.md)（逐檔改點、驗法，已照審查改）｜[03-關掉時](03-關掉時.md)（registry 是什麼、誰靠它、關掉時會怎樣）。

## 結論（定案）

1. **log 預設不寫，`--log` 才寫。** 開 log 的只有 kernel：沒給 `--log`，target 的 stdout、stderr 接到 `/dev/null`。`kernel exec --log log.txt <target>` 寫進那隻本體頂層的 `log.txt`；最上層寫成 `kernel --log log.txt K`（`--log` 放在 K 前面，名字從 K 算）。`--log` 只收根基頂層的一個檔名：不帶 `/`、不收絕對路徑，拒絕時印一行英文；開時不經連結。
2. **registry 預設開**：照舊寫、照舊讀。只有 `K/kernel/conf.json` 寫 `{"registry": "off"}` 才關；沒檔、沒鍵、寫錯的值都算開。conf 只在 kernel 起來時讀一次。
3. **dump 走擴充 `ls`**：`ls [-l|-j] [-c K [-p P]]`。`-j` 一隻一行 JSON，env 只列名字；`-c` 一頁幾個、`-p` 第幾頁（從 1 算）；超過最後一頁不印、返回 0。由用的人自己 `> 檔`。
4. **portable** 只留下面「之後」一節，現在不設計。

## 設定放哪：`K/kernel/conf.json`

- **exec 參數不行**：kernel 第1條規定 exec 不帶 argv。被 exec 起的 kernel 和帶 as-kernel 的 agent 都收不到參數。
- **meta 不行**：`X/meta.json` 是擴充的登記（擴充通用規範第6條）；以後 portable 多半也登記在那裡。
- **原始碼夾不夠**：最上層 kernel 沒有原始碼夾；找不找得回是這棵樹的事，不是範本的事。
- **不放 `~/aos9/conf`**：那是 aos9 這套安裝的設定（`aos9-up` 讀的 `<name>.env`），規範裡沒有它。kernel 規範要在任何根基上都成立：一個 kernel 不知道自己是不是被 aos9-up 起的；被 exec 起的 kernel、帶 as-kernel 的 agent 更不在 `~/aos9/conf` 的名單裡。開關要跟著根基走、活過重啟，所以放在根基裡。
- **`K/kernel/` 剛好合用**：名單本來就放在這裡（kernel 第26條、請求規範第9條）。三種 kernel（最上層、被 exec 起的、帶 as-kernel 的 agent 的 `X/kernel/conf.json`）用同一個寫法。

## 之後：portable

registry 是 kernel 替 proc 記住，portable 是 proc 自己保證找得回，兩條並存。現在的做法不擋它：值用字串（以後可加第三種）；開關放 kernel 自己的夾，不碰 proc 的 `meta.json`；不用 portable、restore 這類字；關掉時碟上留下的舊本體夾不刪也不改，留給以後認領。怎麼接到時候再定。

## 審查後改（12-14 晚）

- **跟著「registry 預設開」翻過來**：條文第18、24、26、34、36、37條與 as-kernel 第1、3條原句照留，只加「關掉時……」；`install/install` 不動；`aos9-up`、`aos9-switch` 照舊，只補關掉時的處理；驗法的開與關對調（見 02）。原本的拍板第 1 題（活樹要不要開 registry）刪掉，第 2 題（要不要 `-j`）照做。
- **`--log`**：只收一個檔名、不跟連結；名單存使用者給的名字，每次起來對當下的根基解析，所以 rename 之後照舊；`kernreg.KEPT` 加 `log`。
- **proc 第10條**寫準：`X log` 只找 `log` 和 `log.*`，別的名字找不到；根基裡有舊的 `X/log` 時先找到舊檔。proc 第11條加一句「各規範說進 X/log 的，指有 log 時」，其他規範不一份一份改。
- **版號**：kernel 0.11.0、proc 0.7.0、as-kernel 0.3.1、請求規範 0.1.1；proc、as-kernel 的「需要」改成 kernel ≥ 0.11.0。
- **as-kernel 拿掉再帶回來**：`agentext.py` 留住原本的 Kernel 物件（`kernel_kept`），名單不丟。
- **分頁旗標**用 `-c`、`-p`，不用 `-n`（mail、history 的 `ls -n K` 是「最後 K 個」）。
- **起來就結束又沒 `--log`**：說明裡只有結束碼，叫人加 `--log` 再起一次。

## 做完（12-14 晚）

- **改的檔**：41 個。規範 16 個（條文 11、`map/` 5；新檔 `kernel/06-log-registry-ls分頁.md`），程式與腳本 17 個，說明 4 個，本計畫 4 份（新檔 `03-關掉時.md`）。
- **審查有一處沒說對**：審查說 `--log` 放在 K 前面，aos9 那三支腳本認 kernel 行程的寫法就不用改。實測不成立：命令列最後兩項變成 `<名字> K`，舊腳本認不得（舊版 `aos9-switch` 的掃描還會把它列成「kernel 以外的行程」）。所以三支腳本的 `kpid` 與 `aos9-switch` 的掃描都改成多認 `<home>/bin/kernel --log <名字> K`。
- **驗證**：在暫存區起 kernel 與 agent，V1～V8 加審查補的各條全過（細目在 02 的「驗證」）。舊版用 `git archive` 抄一份對照：舊版預設會寫 `K/log` 與每隻的 `X/log`，新版一個都沒有。
- **speccheck**：前後都是 6 個錯（都是這次之前就有的）；警告 78 → 79，多的一個是 `experiments/agent-1207/README.md` 那格舊版號引用（`kernel 0.10.0 第37條`，歷史紀錄，照留）。
