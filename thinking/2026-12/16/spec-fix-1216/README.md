這份是 12-16 把實作那幾隊回報的規範疑點補進 spec-new／spec-zh 的工作筆記：四塊各改了什麼、為什麼、使用者的裁定、新加的標題、還對不上的地方。

# spec-fix-1216：照實作回報補規範

← [12-16](../README.md)

依據：使用者 12-16 的裁定（經協調者轉述）：四塊都是「規範照做得到的、照程式現在做的寫」。只改 `proto9/spec-new`（英文正本）與 `proto9/spec-zh`（中文），兩棵同改；沒動程式、沒 commit。兩支檢查都 ok（`spec/.exec proto9/spec-new`、`spec/.exec proto9/spec-zh --same-as proto9/spec-new`）。

疑點的來源：[impl-kernel-1216](../impl-kernel-1216/README.md)、[impl-eca-claude-1216](../impl-eca-claude-1216/README.md)、[impl-agent-1216](../impl-agent-1216/README.md)（含「追加：接上 eca/claude」與 webchat 那張對不上的表）。

## 1. proc/ns

| 裁定 | 改在哪 | 寫成什麼 |
|---|---|---|
| 「像不存在」改成實際給的 | main「fs: which paths can be seen」、main-detail 同名節 | 看不到＝打不開、列不出；名字可能還在（空的或打不開的項目）。Linux 那行：遮在看得到的東西底下的是打不開的空夾／空檔，其餘就是不存在 |
| hide 贏過 rw，補例子 | main 同一節 | `"hide": ["home"]` 加 `"rw": ["/home/u/work"]` 還是看不到；兩邊列同一路徑也一樣；要給就別遮包住它的 |
| 巢狀的 mem／cpu 一層算一層 | main「Only narrower」、main-detail 同名節 | 原句「不會超過自己的」拿掉，改成每個上限管設它的那一串，不保證外層管得到裡面再關的；結尾那句界線只講路徑與網路。細項寫 Linux＋systemd 的實況（碰得到工作階段的 cgroup 開在外層旁邊；碰不到的做不到；要完整就遮 `/run/user/<uid>`） |
| rest ro／open 時的 /dev、/proc | main-detail「What fs always gives」 | ro：/dev 也是給它的一份；open：外面的 /dev；/proc、/sys 照外面，寫了 `"ps": "own"` /proc 才換 |
| 沒寫 fs 也遮 X | kernel.md「The kernel itself is never given away」多一條 | 清單沒寫 `"fs"`：路徑照外面，X 底下 P 以外照樣看不到；「fs 一定給的」只在寫了 fs 時給 |
| 信門護欄 | kernel.md 新條 | 見下 |

信門護欄：筆記說規範沒寫，所以加。ns 排在 agent 前面，主文不點名 mail，寫成通則：P 底下有些程式是外面的人在自己行程裡跑的（不是請求），關著的換得掉就等於逃出去；kernel 對每一隻關著的在每次起之前自己放好，裡面讀得到、跑得了、改不了。細項才點名 `P/agent/mail/.exec`、不是 agent 的也做、放不好照「做不到就不起」。`door/` 那一層規範本來就沒有，沒寫進去。

## 2. agent/eca/claude

- compact.md「The compact item」：`-k` 從「非 0」寫死成 2。「不另留 K 則」原本就有，沒動。
- compact.md「No compacting for them while the screen is open」：返回碼寫死 1（程式是 1）；加一句「什麼都還沒開始，不算 compact 失敗：不停住 agent、不發 `compact_failed`」。
- compact.md「When there is no conversation to compact」：開頭點明是「帶了 compact、CLI 那邊還沒有對話」；回 0、`nothing to compact`、不發事件原本就有。
- session.md「A new conversation when it cannot be continued」末句：開畫面時記下的那段不在了 → 用新的識別另起、記下新的、寫 log、發事件；前情下一輪畫面外才加、只加一次。
- hook.md 事件表：`eca_stop` 多列 `"hook"`（`Stop` 或 `StopFailure`）。細項「The CLI's own tools…」多一句：`claude -p` 不等還在跑的 hook，慢的可能被收掉。

## 3. webchat

只補程式有、規範沒有的兩樣，其餘行為沒動（webchat 的 3 照舊）。

- `max_sends`：main-queue.md 新條「Limit on sends since W started」。可以限制起來之後收幾句、預設不設；進了隊伍的都算、之前被擋回的不算；到了回 5、status 多一行；每次起來從零算。hook.md「Blocked by a hook」補半句（被擋的不算）；main-detail「5 的原因」補一行「到了上限」（兩種上限）。
- `reload-page`：optional.md 新條，列進可有可無項與 `features` 的名字。`reload-page [-t 秒]`：讓頁面重新載入、等再接上；跟 send 一樣輪、但不算 max_sends、不問 hook；0（stdout 一行說現在經什麼接上）、1 沒接上或正在停、2 頁面裡的東西不會重新載入、5 載入了但 `-t` 內沒再接上。寫法不綁「腳本」這個詞（怎麼操作頁面是各 W 的事）。
- main-queue.md 原本八條、加一條變九條，照 structure.md「Topics」超過八條要分主題：加兩個主題，原本各條從 `##` 降成 `###`（標題文字沒改，引用照舊）。第一行與 readme 那一列跟著改。

## 4. base/call

- call.md「Order of words」多一條：動作字不是一級，後面還接著字也不是（例 `ctl stop`）。「help」那條「其中一級」英文補上 levels 一字。
- call-detail.md「help」多一條：收 `help` 的是物件、領域與子領域、規範寫明當一級的名字；動作字（`ctl`、`status`）不必收，它自己的規範寫了要收的除外（base/ext 的 `ext help`）。
- call-detail.md「Words that need the caller's side」多一條：附的程式當成 `X/<領域>` 的 exec metatable 跑，`AOS_OBJ` 是 `X/<領域>`，不是 X。
- call-detail.md 第一行「四條的邊角」改成「幾條」。

## 新標題

| 檔 | 英文 | 中文 | 是什麼 |
|---|---|---|---|
| proc/ns/kernel.md | `## Programs those outside run from P`（細項同名 `###`） | 外面的人從 P 跑的程式 | 規矩 |
| webchat/main-queue.md | `### Limit on sends since W started` | W 起來之後收的 send 有上限 | 規矩 |
| webchat/main-queue.md | `## Taking sends`、`## Limit and status` | 收 send、上限與狀態 | 主題，不是規矩、不能當引用鍵 |
| webchat/optional.md | `## reload-page` | reload-page | 規矩 |

舊標題一個都沒改名；main-queue.md 九條只換了層級。

## 自己定的、要人看一眼的

- 動作字「不必收 help」寫成 need not，不是「不准收」：agent 那邊現在 `ctl help`、`cwd help`、`agent llm help` 都回 0，寫成不准就變成程式不合。要嚴格的話改一個字。
- 畫面開著叫 compact 寫死 1、`-k` 寫死 2，照程式。
- mem／cpu 的「要完整就遮 `/run/user/<uid>`」是實作筆記的建議；遮了之後裡面自己的 mem／cpu 就做不到，兩句寫在同一條。
- `reload-page` 回 0 時 stdout 只寫「一行、說經什麼接上」，沒把程式的 `script <版本>` 寫死。

## 還對不上的（程式，沒動）

- `ecaclaudehook.py` 發的 `eca_stop` 沒帶 `"hook"`，只有 `eca-a2a-hook` 帶；規範現在兩邊都要帶。
- webchat 其餘那張表（help、`-t` 起算、queue 列 rm／reload-page 的 job、停時回 1 等）照裁定由程式跟規範，這次沒碰規範。
- `X ctl help` 這類要不要留，看上面第一點。

## 大小

最緊的三個：proc/ns/main-detail.md 8116、proc/ns/kernel.md 8047、base/call.md 8041（上限 8192，都是英文那份）。下次再加就要拆：ns 的 kernel.md 細項搬去 `kernel-detail.md`，main-detail.md 照 structure.md 拆 `main-detail-<字>.md`。
