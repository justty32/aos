把網頁聊天那隻 proc（W）的原始碼夾從 `~/webchat-maigpt` 搬到 `~/aos9/persist/src/webchat-maigpt` 的步驟單（線 persist-move-1215；因時間提前，**全部是讀程式與前例推的，暫存區沒有實跑**）。

# W 的原始碼夾搬進 persist（12-15）

依據：使用者 12-15「不要在~/底下亂放東西，他媽的」「webchat-maigpt也搬進persist，換版後一起做」。

## 結論

- **總共 5 步，樹不用停**，換版之後由窗口在活樹起著時做，W 停約 10 秒。
- **會不會丟東西**：原始碼夾整夾搬，conf 跟著走，不丟。W 的根（`run/…/procs/webchat-maigpt`）會被 `kernel rm --kill` 刪掉再重建：**丟的是 `sessions.json`**（W 記的段）。所以第 1 步先確認段數是 0；不是 0 就不走主線，改走退路做法（樹停著時改名單）。現在（16:15 看）是 0 段、`idle`。
- **為什麼選這個當主線**：kernel 沒有「改 target」的請求（`proto9/iface/kernel/` 01～06 都沒有；05 的 rename 只換名字，target 照舊）。名單 `registry.json` 只在 kernel 起來時讀，跑著時手改會被 kernel 記憶裡的那份蓋回去，所以手改一定要整棵樹停著，代價是九隻 eca 和開著的畫面全斷。`rm --kill` 再 `exec --name` 同名字是 W 已經做過四次的做法（`wf/ws/cmain/p9-wca-1214/14`、`26`、`27`），每次起來都是 `idle`。

## W 的狀態存在哪（只列檔名）

| 在哪 | 有什麼 | 搬夾的影響 |
|---|---|---|
| 原始碼夾 `~/webchat-maigpt/` | `.exec`：連結，**絕對路徑**指 `~/aos9/home/lib/agent-1207/webchat`；`webchat/conf.json`：設定（鍵：features、gap、limit、max_sends、port、running、timeout、token_file） | 整夾搬，`.exec` 是絕對的不會斷。`token_file` 是 null，沒有指到夾內的相對路徑。`port` 是寫死的埠號，重起後還是同一個埠，分頁照埠接 |
| W 的根 `~/aos9/run/root/kernel/procs/webchat-maigpt/` | `.sock`、`state`、`webchat/.sock`、`webchat/limit`、`webchat/port`、`webchat/status`（這幾個 W 起來時重寫）、`webchat/sessions.json`（段的對應，**唯一要留意的**） | 原始碼夾裡**沒有** W 自己寫的狀態檔；W 不寫 log（登記時沒帶 `--log`） |
| 名單 `~/aos9/run/root/kernel/registry.json` | `webchat-maigpt` 一筆：kind exec、target（舊的絕對路徑）、cwd null、log null、status | 要換成新路徑 |

`rm --kill`（`kerncalls.py` `c_rm`）：exec 起的 proc 會先停、再 **`rmtree` 整個根**。不帶 `--kill` 的 `rm` 對 exec 起的一律拒絕。`kill` 再 `start` 留根，但 start 用的是原 target，換不了路徑。

## 指令（窗口在活樹裡，換版之後）

```bash
K=~/aos9/run/root; W=$K/kernel/procs/webchat-maigpt; OLD=~/webchat-maigpt; NEW=~/aos9/persist/src/webchat-maigpt
# 1. 前提：W idle、0 段、新位置沒東西
aos req $W webchat status | head -1; aos req $W webchat ls | wc -l; ls -d $NEW 2>&1
```
看到什麼算對：`idle`；`0`；`No such file or directory`。段數不是 0 → 停，改走下面「退路做法」。

```bash
# 2. 先備一份夾（只放暫存區，不放 ~/）
mkdir -p ~/.aos/scratch/persist-move-1215 && cp -a $OLD ~/.aos/scratch/persist-move-1215/webchat-maigpt.bak
```
看到什麼算對：沒有輸出；`cmp $OLD/webchat/conf.json ~/.aos/scratch/persist-move-1215/webchat-maigpt.bak/webchat/conf.json` 不出聲。

```bash
# 3. 停 W 並移出名單（根會刪掉，裡面只有 0 段）
aos req $K kernel rm --kill webchat-maigpt; aos req $K kernel ls | grep -c '^webchat-maigpt$'
```
看到什麼算對：第一句沒有輸出；`0`。

```bash
# 4. 搬夾、再用同名字起（不帶 --log，跟原本一樣）
mkdir -p ~/aos9/persist/src && mv $OLD $NEW && aos req $K kernel exec --name webchat-maigpt $NEW
```
看到什麼算對：最後一行印 `webchat-maigpt`。

```bash
# 5. 驗
sleep 5; aos req $W webchat status | head -1
aos req $K kernel ls -l | grep '^webchat-maigpt'
readlink $NEW/.exec; ls $NEW/webchat/conf.json; ls -d $OLD 2>&1
```
看到什麼算對：`idle`（剛起先 `offline`，分頁接上後 `idle`，前例 5 秒內；一直 `offline` 就是分頁沒接上，見沒驗到的）；那行 `running` 且 target 是 `$NEW`；`.exec` 指 `~/aos9/home/lib/agent-1207/webchat`；conf 在；舊夾 `No such file`。
**W 沒有 `src` 這個請求**（`webchat` 程式沒有），所以看新路徑用 `kernel ls -l`。**不送話**：真頁面每次送話都要使用者當場放行。

## 退回

- 第 3 步之前失敗：什麼都沒動。
- 第 4 步 `mv` 或 `exec` 失敗：`[ -d $NEW ] && mv $NEW $OLD; aos req $K kernel exec --name webchat-maigpt $OLD`，回到原樣（只差 0 段的空 `sessions.json`）。
- 夾壞了：`cp -a ~/.aos/scratch/persist-move-1215/webchat-maigpt.bak $OLD` 再照上一行 exec。
- 名單裡多出 `webchat-maigpt-2` 之類：`aos req $K kernel rm --kill <那個>`。

**退路做法（段數不是 0、或主線行不通時）**：要整棵樹停著（使用者本人停／起，跟換版一樣）。停後 `mv $OLD $NEW`，把 `registry.json` 裡 `webchat-maigpt` 的 `target` 一個值改成新路徑（只改這個值、保留 0600），再起。kernel 起來時讀名單（`kernreg.py` `load`），只檢查 kind、target、cwd、status 的形狀，不比對 `.exec` 或別的檔，所以應會照新 target 叫醒 W、根與 `sessions.json` 全留。**這條沒驗**。

## 沒驗到的（照實）

- **暫存區沒有實跑**：時間從 16:35 提前到 16:20，小樹沒起；上面五步全是讀 `kerncalls.py`、`kernreg.py`、`webchat`、`wcconf.py` 與 cmain 14／26／27 的前例推的。
- 分頁重接：前例裡 W 重起後分頁 5 秒內接上，但這次沒看。
- 退路做法（手改名單）沒在任何樹上試過。

## 給 home-ref 線（`~/aos9` 改名 `~/aos` 那天）

事實：搬完後，名單 `registry.json` 裡 W 的 target 記的是展開後的絕對路徑 `/home/guanyu/aos9/persist/src/webchat-maigpt`；夾裡 `.exec` 也是絕對的 `/home/guanyu/aos9/home/lib/agent-1207/webchat`。`$AOS_HOME/…` 的寫法管不到這兩種。之後的 `wca-maigpt`、`eca-agy` 也一樣（它們的 `.exec` 是用 `$AOS_HOME` 展開後建的絕對連結）。
改名那天要多加的步驟（樹停著時做，改名本來就要停）：①`persist/src/*/.exec` 逐條重建成新路徑（`ln -sfn`）；②各層 `registry.json`（root 與巢狀 kernel 的）裡 target、cwd 以舊前綴開頭的值，換成新前綴，再起；③起來後 `kernel ls -l` 每隻 running、target 是新路徑。其他指 `~/aos9` 的絕對值（例如 agent 的 `llm set` 參數裡 W 的根）也要一起盤。

## 順帶：另兩隻直接起在 `~/aos9/persist/src/`

- **wca-maigpt**（`wf/ws/cmain/p9-wca-1214/28a`）：已寫成 `S=~/aos9/persist/src/$N`。它前提④要改 W 的 conf，搬完後路徑是 `$NEW/webchat/conf.json`，不是 `~/webchat-maigpt/…`，那行要跟著改；W 的根路徑不變。
- **eca-agy**（`thinking/2026-12/15/eca-agy-1215/03`）：原始碼夾放 `$AOS_HOME` 外面的做法照用，`E=~/aos9/persist/src/eca-agy`；`.exec` 照它寫的用絕對路徑，改名那天跟上面一起重建。
