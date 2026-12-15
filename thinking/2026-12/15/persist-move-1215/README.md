把網頁聊天那隻 proc（W）的原始碼夾從 `~/webchat-maigpt` 搬到 `~/aos9/persist/src/webchat-maigpt` 的步驟單（線 persist-move-1215；16:17 起在暫存區小樹照抄演練：**五步、重開樹、退回、退路做法都實跑過**，標在各步後面；假 W 沒接真分頁，status 是 `offline`）。

# W 的原始碼夾搬進 persist（12-15）

依據：使用者 12-15「不要在~/底下亂放東西，他媽的」「webchat-maigpt也搬進persist，換版後一起做」。

## 結論

- **總共 5 步，樹不用停**，換版後窗口在活樹起著時做，W 停約 10 秒。
- **會不會丟東西**：原始碼夾整夾搬，conf 跟著走，不丟。W 的根（`run/…/procs/webchat-maigpt`）會被 `kernel rm --kill` 刪掉再重建：**丟的是 `sessions.json`**（W 記的段）。所以第 1 步先確認段數是 0；不是 0 就不走主線，改走退路做法（樹停著時改名單）。現在（16:15 看）是 0 段、`idle`。
- **為什麼選這個當主線**：kernel 沒有「改 target」的請求。手改 `registry.json` 要整棵樹停著（跑著時會被 kernel 記憶裡的蓋回去），九隻 eca 和畫面全斷。`rm --kill` 再同名 `exec --name` W 做過四次（`wf/ws/cmain/p9-wca-1214/14`、`26`、`27`）。

## W 的狀態存在哪（只列檔名）

| 在哪 | 有什麼 | 搬夾的影響 |
|---|---|---|
| 原始碼夾 `~/webchat-maigpt/` | `.exec`：連結，**絕對路徑**指 `~/aos9/home/lib/agent-1207/webchat`；`webchat/conf.json`：設定（鍵：features、gap、limit、max_sends、port、running、timeout、token_file） | 整夾搬，`.exec` 絕對不會斷；`token_file` null；`port` 寫死，重起同埠 |
| W 的根 `~/aos9/run/root/kernel/procs/webchat-maigpt/` | `.sock`、`state`、`webchat/` 的 `.sock`、`limit`、`port`、`status`（起來重寫）、`sessions.json`（段，**唯一要留意的**） | 原始碼夾裡**沒有** W 自己寫的狀態檔；W 不寫 log（登記時沒帶 `--log`） |
| 名單 `~/aos9/run/root/kernel/registry.json` | `webchat-maigpt` 一筆：kind、target（舊絕對路徑）、cwd、log、status、pid | 要換成新路徑 |

`rm --kill`（`kerncalls.py` `c_rm`）：exec 起的 proc 會先停、再 **`rmtree` 整個根**。`kill` 再 `start` 留根但換不了 target。

## 指令（窗口在活樹裡，換版之後）

```bash
K=~/aos9/run/root; W=$K/kernel/procs/webchat-maigpt; OLD=~/webchat-maigpt; NEW=~/aos9/persist/src/webchat-maigpt
# 1. 前提：W idle、0 段、新位置沒東西
aos req $W webchat status | head -1; aos req $W webchat ls | wc -l; ls -d $NEW 2>&1
```
看到什麼算對：`idle`；`0`；`No such file or directory`。段數不是 0 → 停，改走下面「退路做法」。（實跑過；暫存區沒分頁，第一行是 `offline`）

```bash
# 2. 先備一份夾（只放暫存區，不放 ~/）
mkdir -p ~/.aos/scratch/persist-move-1215 && cp -a $OLD ~/.aos/scratch/persist-move-1215/webchat-maigpt.bak
```
看到什麼算對：沒有輸出；`cmp $OLD/webchat/conf.json ~/.aos/scratch/persist-move-1215/webchat-maigpt.bak/webchat/conf.json` 不出聲。（實跑過）

```bash
# 3. 停 W 並移出名單（根會刪掉，裡面只有 0 段）
aos req $K kernel rm --kill webchat-maigpt; aos req $K kernel ls | grep -c '^webchat-maigpt$'
```
看到什麼算對：第一句沒有輸出；`0`。（實跑過：根整個不見、W 的行程結束、埠放掉）

```bash
# 4. 搬夾、再用同名字起（不帶 --log，跟原本一樣）
mkdir -p ~/aos9/persist/src && mv $OLD $NEW && aos req $K kernel exec --name webchat-maigpt $NEW
```
看到什麼算對：最後一行印 `webchat-maigpt`。（實跑過）

```bash
# 5. 驗
sleep 5; aos req $W webchat status | head -1
aos req $K kernel ls -l | grep '^webchat-maigpt'
readlink $NEW/.exec; ls $NEW/webchat/conf.json; ls -d $OLD 2>&1
```
看到什麼算對：`idle`（剛起 `offline`，分頁接上後 `idle`；一直 `offline`＝分頁沒接上）；那行 `running` 且 target 是 `$NEW`；`.exec` 指 `~/aos9/home/lib/agent-1207/webchat`；conf 在；舊夾 `No such file`。
（實跑過，除了 `idle`：沒分頁一直 `offline`；`registry.json` 的 target 也換成 `$NEW`、0600 留著；`.exec` 是夾裡唯一一條連結，沒斷）
重開樹（模擬下次換版）：`aos-shutdown $K; aos-boot $K` 後 `kernel ls -l` 那行 `running`、target 是 `$NEW`，W 行程從新路徑起（實跑過）。
**W 沒有 `src` 這個請求**（實跑 `aos req $W src` 回 `unknown call "src"`、退出碼 2），所以看新路徑用 `kernel ls -l`。活樹裡寫著舊路徑的只有 `registry.json` 跟 log（唯讀 grep 過），沒有 `mnt` 或連結指舊夾。**不送話**：真頁面每次送話都要使用者當場放行。

## 退回

- 第 3 步之前失敗：什麼都沒動。
- 第 4 步之後要退（`mv` 或 `exec` 失敗、或起來了但不對）：`aos req $K kernel rm --kill webchat-maigpt; [ -d $NEW ] && mv $NEW $OLD; aos req $K kernel exec --name webchat-maigpt $OLD`（實跑過：target 回 `$OLD`、W 從舊路徑起；`exec` 已失敗、名單裡沒有它時 `rm` 那句會報錯，照樣往下）。回到原樣，只差段清空。
- 夾壞了：`cp -a ~/.aos/scratch/persist-move-1215/webchat-maigpt.bak $OLD` 再照上一行 exec（實跑過抄回，conf 一樣）。
- 不會多出 `webchat-maigpt-2`：名字被佔時 `exec --name` 直接拒絕、什麼都不起（實跑過）。

**有段時照主線會怎樣**（用假分頁開了 1 段實跑）：第 3、4 步照樣成功，但起來後 `webchat ls` 是空的、`sessions.json` 歸零——段就丟了。所以第 1 步那個 `0` 要守。

**退路做法（段數不是 0、或主線行不通時）**：要整棵樹停著（使用者本人停／起，跟換版一樣）。停後 `mv $OLD $NEW`，把 `registry.json` 裡 `webchat-maigpt` 的 `target` 一個值改成新路徑（只改這個值、保留 0600；用 python 讀進來改那一鍵再寫回原檔，權限不變），再起（實跑過，方向是 `$NEW` 搬回 `$OLD`、帶 1 段：起來後 target 是新值、那 1 段還在）。

## 沒驗到的（照實）

- 演練用的是暫存區小樹與假 W（conf 是自己寫的假值、`port` 0）：真頁面、真分頁沒接。
- 分頁重接：前例裡 W 重起後分頁 5 秒內接上，這次沒看（`idle` 只在假分頁連著時看到）。
- 埠：活樹 W 的 conf 寫死埠號，重起後同埠；暫存區用 0（任選），「同埠重開」沒驗。

## 給 home-ref 線（`~/aos9` 改名 `~/aos` 那天）

事實：搬完後，名單 `registry.json` 裡 W 的 target 記的是展開後的絕對路徑 `/home/guanyu/aos9/persist/src/webchat-maigpt`；夾裡 `.exec` 也是絕對的 `/home/guanyu/aos9/home/lib/agent-1207/webchat`。`$AOS_HOME/…` 的寫法管不到這兩種。之後的 `wca-maigpt`、`eca-agy` 也一樣（它們的 `.exec` 是用 `$AOS_HOME` 展開後建的絕對連結）。
改名那天要多加的步驟（樹停著時做，改名本來就要停）：①`persist/src/*/.exec` 逐條重建成新路徑（`ln -sfn`）；②各層 `registry.json`（root 與巢狀 kernel 的）裡 target、cwd 以舊前綴開頭的值，換成新前綴，再起；③起來後 `kernel ls -l` 每隻 running、target 是新路徑。agent `llm set` 參數裡 W 的根等絕對值也要盤。

## 順帶：另兩隻直接起在 `~/aos9/persist/src/`

- **wca-maigpt**（`wf/ws/cmain/p9-wca-1214/28a`）：已寫成 `S=~/aos9/persist/src/$N`。它前提④要改 W 的 conf，搬完後路徑是 `$NEW/webchat/conf.json`，不是 `~/webchat-maigpt/…`，那行要跟著改；W 的根路徑不變。
- **eca-agy**（`thinking/2026-12/15/eca-agy-1215/03`）：`E=~/aos9/persist/src/eca-agy`，`.exec` 用絕對路徑，改名那天跟上面一起重建。
- 實跑過（暫存區）：`persist/src/` 下抄出廠 `src/human`，`.exec` 絕對連到 `$H/lib/agent-1207/agent-src`、`agent/llm` 寫絕對的 `human-llm --mode ack`（出廠那行是相對路徑，搬出去會斷，要改），`kernel exec` 起得來、`src` 印新路徑、`agent ask` 有回；停起樹、刪 home 同路徑重裝再起，都照樣 running、會回。
