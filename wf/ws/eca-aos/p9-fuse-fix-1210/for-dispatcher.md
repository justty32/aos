線 p9-fuse-fix-1210 的回報：p9ft（FUSE 掛樹原型）檢視出的九項與順手的小項都修了、連測試一起補，怎麼修、怎麼驗、替使用者定了什麼、他現在怎麼試。

# 線 p9-fuse-fix-1210 回報：p9ft 九項修好

← [eca-aos 工作夾](../README.md)｜上一條線 [p9-fuse-tree-1209](../p9-fuse-tree-1209/for-dispatcher.md)｜依據：使用者 12-10 第 354 段「都按推薦。」

**DONE**：九項全修，每項先用舊碼在假樹上重現過（數字見第 1 節），修完都有測試。`proto9/tool/p9ft/test.sh` 66 → **107 PASS、0 FAIL**（約 20 秒，連跑三次都綠）；`proto9/tool/test.sh` 照舊 **113 PASS、0 FAIL**，最後多一段縮排的「# 6. p9ft」，自己的數字（107／0）分開印，不進那個 113。都在 `git archive HEAD`（8bf3966c6）的乾淨複本上跑過，搬進工作樹後又從 repo 跑了一次 p9ft 的測試（107／0）。只動了 `proto9/tool/p9ft/` 與 `proto9/tool/test.sh` 最後一段；沒碰 py、experiments、install、spec。掛載與行程都收乾淨了（第 6 節）。

**要 eca-aos 接手的一件**：`proto9/tool/README.md` 第 85～99 行那一節（不在這條線的領地）有三處過時——「66 PASS」「不算進下面 `test.sh` 的數字」、沒說 `@real` 過去寫了就是真的寫。建議改成一兩句加一個連結指到新的 `proto9/tool/p9ft/README.md`（細節都在那裡）。

## 1. 九項：怎麼重現、怎麼修、怎麼驗

重現都在 `~/.aos/scratch/pff/r/` 的假樹上，用沒改過的那份 p9ft（`git archive` 抄出來的）。

1. **proc 連結指回掛載點本身，整個掛載卡死**。重現：掛上後 `ln -s <掛載點>/normals/a K/kernel/procs/a/kernel/procs/self`（等於在掛載裡打 `kernel add $PWD`），`ls` 卡住、`timeout` 都收不掉（`ls` 進了 D 狀態），要 `kill -9` 那隻 p9ft 才解開。**修法**：新檔 `disk.py` 的 `real()` 自己一步步跟連結：每一步先比對文字前綴是不是掛載點或在它裡面，是就停（當作不在），不是才 `lstat`／`readlink`，**完全不經作業系統去解路徑**。任務書寫的是「只比對連結文字的前綴」；我做成每一跳都比，因為只比第一跳的話，「連到一個掛載外的連結、它再連進掛載」或 `X/kernel` 本身是連進去的連結，照樣會卡。讀 `.aosm`、meta、`@state`、列 `kernel/procs` 全部經它。被跳過的 log 記一行 `warning: left out …: it leads into this mount`（同一個只記一次）。**驗**：`test-more.sh`「links into the mount itself」四項：直接連進去、經另一個連結連進去、meta 指進掛載裡，都不列、不卡，掛載照常回應，log 有那行。每個會卡的動作都包在 `TT`（`timeout -k 2 10`，逾時就 `kill -9` 自己起的那隻 p9ft）。拿舊碼試過這個保護：12 秒收掉、看門行程把掛載卸掉、沒有殘留。
2. **經 `@state` 寫得進真的本體**。重現：`echo hacked > mnt/normals/a/@state` 之後真的 `K/…/a/state` 變成 `hacked`。**修法**：`@state` 不再是連結，是伺服器自己給的唯讀檔（`fuselow.py` 加 OPEN、READ、RELEASE；開檔時把內容讀進來、`direct_io`；寫入一律 `EROFS`）。`@real` 照舊是連結（它就是要讓人過去），`--help` 與新的 `p9ft/README.md` 寫明「`cd @real` 之後就是真的本體，在那裡寫就是真的寫」。**驗**：`@state` 是普通檔不是連結、`cat` 得到 running；`echo stop >`、`echo more >>` 都失敗、真的 `X/state` 沒變；`@real` 還是連結。
3. **大目錄很慢、慢時整個掛載一起卡**。重現：1000 個 proc，`ls -l normals/a` **76 秒**。原因是每個 LOOKUP 都把整層重算一次（1000 項 × 1000 項）。**修法**：`tree.py` 每個節點的子清單（含它的祖先集合）按「(規則, 路徑)」快取，預設 1 秒，`--cache 秒` 調（0＝每次讀碟；收 0～3600）；樹變了最慢一個快取時間後看得到，`view` 換規則是當場（規則不同就是不同的快取鍵）。**修完 1000 個 0.33 秒**。**驗**：300 個假 proc（都有登記）在 normals、agents 兩夾 `ls -l` 要 5 秒內（實測約 110 毫秒）；新 proc 在快取時間內出現；`--cache 0` 新的馬上出現；`--cache x` 回 2；原本「馬上看得到」的五項改成「1 秒多內看得到」。
4. **`normals` 遇到繞圈的連結無限往下**。重現：`lp/kernel/procs/back → lp`，`find -maxdepth 40` 列出 124 項（不限深度就停不下來）。**修法**：每個節點記住從根一路走來的真位置（含往上提時穿過的被篩掉節點），子節點的真位置是其中之一就不列；同一個夾裡同一個真位置只出現一次（原本就有）。**驗**：`back → lp`、`top → 根` 都不列；`find` 整個掛載停得下來（逾時保護）。
5. **「有沒有某個領域」只看夾、不讀登記**。重現：一個只有登記（`.aosm`＋meta 的 `"ext": ["agent"]`）、沒有 `agent/` 夾的 proc 不出現在 `agents/`。**修法**：`disk.py` 的 `fits()` 先看登記、沒登記再看夾（現在的判法），不發任何呼叫；名字一律照傳進來的字比，沒寫死任何種類。快取（第 3 項）之後做，所以多讀的 JSON 一秒最多一次。**驗**：有登記沒夾算有、絕對路徑的 meta 也算、沒登記有夾算有、兩者都沒有算沒有、meta 不是 JSON 退回看夾、`"meta"` 不是字串又沒夾算沒有、`have=webchat`（p9ft 哪裡都沒寫這個名字）照登記認得；外加一項「跟 `proto9/py/ifacekind.registered()` 在每個假 proc、agent／webchat／kernel 三個名字上答案都一樣」（找不到 `proto9/py/ifacekind.py` 時印 SKIP 不算數）。
6. **撞名時被改名的是本來就在這層的那個**。重現：頂層有 `x`（agent）、`k`（kernel 不是 agent）底下也有 `x`；`agents/` 裡出現 `x`（提上來的）和 `x@K`（本來那個被改名）。**修法**：這層本來的先排、保留原名；提上來的撞名才叫 `名字@P`，P 是它原本在底下的那個 proc（再撞就 `名字@P2`…）。**驗**：`agents/x/@real` 指本來那個、`agents/x@k/@real` 指 `k` 底下那個。
7. **p9ft 和看門行程一起被砍後掛載點殘留、再跑時訊息講錯**。重現：`kill -9` 兩個之後再跑，印 `must be an empty folder`。**修法**：`p9ft` 先 `stat` 掛載點，`ENOTCONN` 就印 `error: … is a mount left behind by a p9ft that was killed (Transport endpoint is not connected); take it away first: fusermount3 -u <掛載點>`、回 1；掛載點上已經有活的 p9ft 也另外說。`p9ft.sh` 的 `status`、`up` 同樣認得殘留、印同一行；`down` 也拿得掉它。**驗**：測試只砍自己起的 p9ft 與它的看門行程（pid 從 `/proc/<p9ft pid>/task/<pid>/children` 讀），直接跑與經 `p9ft.sh` 各驗一次，再用那一行收乾淨。
8. **已掛著再 `up` 帶新選項被默默丟掉、還回 0**。**修法**：已掛著又帶選項就回 1，印 `error: already up …; these options were not used: …`，下一行叫他先 `p9ft.sh down` 再 `up`，或用 `p9ft.sh view` 換頂層夾；不帶選項照舊 `already up`、回 0。**驗**：兩種各一項。
9. **選項打錯時看不到錯在哪**（印的是 log 最後 5 行，剛好是用法尾巴）。**修法**：記下這次起跑前 log 的長度，只看這次寫的部分，印其中最後一行 `error:`；沒有才退回印最後 5 行。**驗**：`up --have a/b` 回 1、印 `bad interface name "a/b"`、沒有 usage。

## 2. 順手的小項

- `kernel/procs` 裡的普通檔（與連到不存在的連結）不再顯示成資料夾。
- 夾名 `have=a;nohave=a`／`have=a,nohave=a` 當不存在，跟 `--have a --nohave a` 被拒一致；連同全域的 `--nohave` 算進去也一樣（`--nohave agent` 時 `have=agent` 不存在）。啟動時 `--view x=agent --nohave agent` 也回 2（以前只在掛著時 `view` 才擋）。
- 樹裡沒有任何節點符合的介面名，log 印一行 `warning: no proc under <根> fits <名> (yet)…`，不擋：啟動時查 `--have`／`--nohave`／`--view` 裡的名字，掛著時 `view x=名` 也查。規則夾名（`have=名`）沒查——那要在 `ls` 的當下掃整棵樹，留著不做。
- `<掛載點>.ctl` 在收尾一開始就拿掉（lazy 卸載走 `os._exit` 碰不到 finally，以前會留著）；測試驗了。
- `p9ft.sh` 的 pid 與 log 跟著掛載點：`<掛載點>.pid`、`<掛載點>.log`（以前固定 `~/.aos/scratch/p9ft/p9ft.pid`、`p9ft.log`）；`P9FT_MNT` 給相對路徑會補成絕對。`test.sh` 預設暫存夾改成 `~/.aos/scratch/p9ft-test`，而且只刪自己那幾個子夾（不整個 `rm -rf` 傳進來的路徑）。
- 過時的字與死碼：`fuselow.py` 檔頭不再說用 `auto_unmount`；`test.sh` 那項改叫「kill -9: p9ft's watchdog takes the mount away」；`ctl.py` 多一層的 `_handle` 拿掉。
- `--help` 與新的 `p9ft/README.md`：規則夾的逗號寫法擺前面、`;` 要加引號的提醒；`say(){ aoscall . agent say "$*"; }` 當成「可以自己貼進殼設定」的範例，只寫在說明裡，沒去改任何殼設定。
- `p9ft.sh` 本身的測試：up、status、up 兩次（不帶／帶選項）、view、down、打錯選項、根不在、被砍留下殘留。這段把 `HOME` 換到暫存夾，所以預設根 `~/aos9/run/main` 在測試裡根本不存在，萬一哪一步沒帶 `--root` 也掛不到真的樹（有一項就是驗這個）。
- `proto9/tool/test.sh` 最後叫 `p9ft/test.sh "$W/p9ft" "$PROTO"`，輸出縮排、`TOTAL` 分開；整支的結束碼＝兩邊都綠。`p9ft/test.sh` 多收第二個參數（原型夾，照原樣用），在不是 git 工作樹的複本裡改用 `cp` 抄原型。

## 3. 第 5 項跟 `ifacekind.registered()` 怎麼共用

**沒有 import，在 p9ft 內寫一份**（`disk.py` 的 `registered()`，檔頭註明「與 `proto9/py/ifacekind.py` 的 `registered()` 同義」），再加一項測試逐一比對兩邊的答案。理由：

1. **它必須經 `real()` 讀檔**。`registered()` 會照 `.aosm` 的 `"meta"` 打開任意路徑（可以是絕對路徑）；那個路徑若指進掛載本身，伺服器就會自己等自己（第 1 項同一個坑）。`ifacekind.registered()` 用的是一般的 `os.stat`／`open`，沒有地方插這道檢查。
2. import 要把 `proto9/py` 加進 `sys.path`，還會連帶載入 `ifacelayout`、`ifacecall`；p9ft 從 repo 直接跑、純標準庫、不依賴旁邊的夾，維持這樣比較乾淨。「找得到就 import、找不到用內建」兩條路徑會讓同一個程式在不同地方行為不同，也沒採。
3. 同義的部分照抄：`.aosm` 是 JSON 物件、`"meta"` 是非空字串、相對路徑從節點算、meta 是 1 MiB 內的 JSON 物件、`"ext"` 是串列且含這個名字；只開普通檔（FIFO 不開）。只看 `"ext"`，不看 `ext-added`／`ext-deleted`（ext-common 第6條：`"ext"` 是現在有的全部），跟 ifacekind 一樣。

**`ifacekind.py` 不需要配合改**。哪天它的認法變了，p9ft 那項比對測試會紅，提醒兩邊一起改。

## 4. 替使用者定的事

1. 認「有沒有某個領域」照第 354 段：先看登記，沒登記再看夾，不發呼叫；kernel 的「看夾」仍是 `X/kernel/procs/`（樹的子節點本來就從那裡來）。**登記了 kernel 但沒有 `kernel/procs/` 的**算 kernel，只是底下沒東西（是葉子）。
2. 快取預設 **1 秒**，選項叫 `--cache 秒`（0～3600，0＝不快取）；只做了選項、沒做環境變數。核心那層（FUSE 的 entry／attr 有效時間）照舊 0 秒，只在 p9ft 自己快取，所以「最慢一個快取時間後看得到」是確實的。
3. 連結的檢查做成**每一跳都比前綴**（不只第一跳），理由見第 1 節第 1 項。連進掛載的、繞圈超過 40 次的，都當不在、log 記一次。
4. 繞圈的判法：**路上的祖先（含往上提時穿過的被篩掉節點）不再列**；不是祖先、只是在別處也出現的照列（例如 `kernel add` 把 lead-a 加到 group-1 底下，normals 兩處都看得到，跟以前一樣）。
5. 撞名時提上來的改名用「它原本在底下的那個 proc」的名字（最近的那一層，不是最上面被篩掉的那層）。
6. `@state` 是唯讀檔，開檔那一刻的內容；大小每次 `stat` 都重讀。停了（沒有 `X/state`）就沒有 `@state`，跟以前一樣。
7. 殘留掛載的訊息直接印 `fusermount3 -u <掛載點>`（不加 `-z`；殘留的掛載用 `-u` 就拿得掉，試過）。
8. 已掛著再 `up` 帶選項回 **1**（不是 2：選項本身沒寫錯，是狀態不對）。
9. `p9ft.sh` 的 pid、log 放在掛載點旁邊（`<掛載點>.pid`、`.log`），跟原本的 `.ctl` 同一套。**他現在若用舊版掛著**，新的 `p9ft.sh` 找不到舊的 pid 檔（`~/.aos/scratch/p9ft/p9ft.pid`）；我 10:01 開工時看過他沒掛著。萬一有：`kill $(cat ~/.aos/scratch/p9ft/p9ft.pid)` 或 `fusermount3 -u ~/.aos/scratch/p9ft/mnt`。
10. 名字沒有任何節點符合時只**提醒**（log 一行 warning），不擋：樹裡現在沒有，等一下可能就有。
11. 新增 `p9ft/README.md`（任務書說的「README」；上一層 `proto9/tool/README.md` 不在領地，見最上面要接手的那件）。檔案拆成 `disk.py`（讀真的樹）、`rules.py`（寫法解析），`tree.py` 只管樹長什麼樣；測試拆成 `test.sh`＋被它 source 的 `test-more.sh`。每個檔都在 300 行以內（最長 `fuselow.py` 244）。

## 5. 沒做的與原因

- 掛著時當場改全域 have／nohave、進安裝、寫規範：第 354 段說先不做。
- 在節點夾裡光打 `say` 就能用的機制：任務書說不做；只在說明裡給殼函式範例。
- 規則夾名（`have=名`）的「沒有節點符合」提醒：要在 `ls` 當下掃整棵樹，代價不值得；選項與 `view` 的有提醒。
- 伺服器仍是單執行緒：快取之後一般操作是毫秒級，「慢時整個掛載一起卡」的根因（每次 LOOKUP 重算整層）已經拿掉；多執行緒要處理節點編號表與快取的同步，原型先不做。
- 節點編號不釋放（FORGET 不處理）：上一條線就列過的已知限制，這次沒動。

## 6. 卸乾淨的證明

交件前（10:2x）：`grep p9ft /proc/self/mounts` 沒有任何一行；`mount | grep -c fuse` 是 7，跟開工前一樣（`fusectl` 加 6 個 snap，都不是我的）；`pgrep -af` 找 `pff` 只有查詢指令自己，沒有殘留的 p9ft、看門行程、kernel。重現第 1 項時卡住的那隻是我自己起的（記下的 pid、`readlink /proc/<pid>/cwd` 對過），用 `kill -9` 收掉、看門行程自己卸了掛載。沒碰 `~/.aos/scratch/p9ft/`、`~/.aos/scratch/p9fr/`、`~/aos9`。暫存都在 `~/.aos/scratch/pff/`（沒刪）。

## 7. 使用者現在可以怎麼試

```sh
P=~/repo/aos/proto9/tool/p9ft
$P/p9ft.sh up                                   # 掛 ~/aos9/run/main（唯讀）到 ~/.aos/scratch/p9ft/mnt
cd ~/.aos/scratch/p9ft/mnt/normals && ls        # 照 kernel 逛；agents/ 只留 agent（先看登記、再看夾）
cd ~/.aos/scratch/p9ft/mnt/have=agent,nohave=kernel     # 規則當夾名，逗號寫法不用引號
cd ~/.aos/scratch/p9ft/mnt/'have=agent;nohave=kernel'   # 同上；; 要引號
cat <某個節點夾>/@state                           # 唯讀副本；cd @real 才是真的本體（在那裡寫就是真的寫）
$P/p9ft.sh up --cache 0.5                       # 已掛著時帶選項會回錯：先 $P/p9ft.sh down
$P/p9ft.sh view agents=kernel                   # 掛著時換頂層夾
$P/p9ft.sh status                               # up／down；殘留的掛載也會說、附要打的那行
$P/p9ft.sh down
```

- 在節點夾裡叫那隻：`aoscall . agent say "hi"`；想短一點就自己把 `say(){ aoscall . agent say "$*"; }` 貼進 `~/.zshrc`。
- **卡住時**：`$P/p9ft.sh down`；不行就 `fusermount3 -u ~/.aos/scratch/p9ft/mnt`（有殼站在裡面加 `-z`）。被砍後留下殘留時，`status`／`up` 會直接印要打的那行。log 在 `~/.aos/scratch/p9ft/mnt.log`。
- 自己跑測試：`$P/test.sh`（暫存夾 `~/.aos/scratch/p9ft-test`，不碰掛載用的那個夾）。

## 8. 檔案（行數）

| 檔 | 現在 | 這次 |
|---|---|---|
| `proto9/tool/p9ft/p9ft` | 182 | +51 −18 |
| `proto9/tool/p9ft/p9ft.sh` | 59 | +27 −9 |
| `proto9/tool/p9ft/fuselow.py` | 244 | +31 −7 |
| `proto9/tool/p9ft/tree.py` | 184 | +127 −149（寫法解析搬去 rules.py） |
| `proto9/tool/p9ft/ctl.py` | 129 | +18 −13 |
| `proto9/tool/p9ft/disk.py` | 140 | 新 |
| `proto9/tool/p9ft/rules.py` | 60 | 新 |
| `proto9/tool/p9ft/test.sh` | 174 | +40 −20 |
| `proto9/tool/p9ft/test-more.sh` | 98 | 新 |
| `proto9/tool/p9ft/README.md` | 81 | 新 |
| `proto9/tool/test.sh` | 249 | +7 −1（只動最後一段） |
