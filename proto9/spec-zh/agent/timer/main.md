這份是 timer 規範的「主線」：把 timer 接上 agent；`add`、`rm`、`ls`；到點、錯過、失敗的執行；log、agent 忙時、叫醒、誰能用。

# timer：主線

← [timer](readme.md)

請求、在哪收請求、end frame、「之後要跑的程式」：見 aos規範/base/req。exec、「檔名與找法」：見 aos規範/base。proc、`ctl stop`、log：見 aos規範/proc。kernel 的 `kill`、`sleep`、`wake`、`X/kernel/procs`、`ls`：見 aos規範/proc/kernel。event id：見 aos規範/proc/hook。say、`--queue`、status、cwd、`AOS_AGENT_SELF`、`before_tool`、`started`、emit、park、「接著本體裡的東西」：見 aos規範/agent。下面的 X 是某個 agent 的根基。

每個呼叫的樣子（用法、旗標和預設）看 `X agent timer help` 印出來的。`decl.json` 放的是唯讀的檢查，用來看 X 合不合這份規範，`test/` 放的是會真的加一個 timer 再等它跑的那個檢查（見 aos規範/base/decl）。下面的條說的是這些呼叫的意思。

## 跑在哪

### 在哪收 timer 的請求

timer 是這樣叫的：`X agent timer <subcommand>`（見 aos規範/base 的「字的順序」）。`X/agent` 收的字一樣，只是少了開頭的 `agent`（`X/agent timer <subcommand>`）：是同一個呼叫，只是用 X 的 agent 面向夾的路徑來寫（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。規範和範例都寫 `X agent timer …`。全部放在 `X/agent/timer/` 底下；清單怎麼存由實作決定。

### timer proc

timer 是 agent 自己的一部分，不是另一個根基，自己沒有 `ctl`、`state` 或 log。它要不要跑在自己的 proc 裡，由實作決定。

- 不要記在 kernel 裡：它不在 `X/kernel/procs` 或 kernel 的 `ls` 裡，kernel 的起、睡、醒、kill 都不管它。
- agent 用自己的 end frame 回 timer 的請求，不管是送到 X 還是 `X/agent`，也不用等閒下來。agent 怎麼找到 timer 由實作決定；其他路徑不保證。

## 接上 agent

### timer 算接著的設定

timer 照 agent 的「接著本體裡的東西」：留著清單、編號、每個 timer 的排程和排程格、錯過時的做法（`--missed`），還有上次的返回碼。還沒叫的一次性 timer 也要留著。再起時，錯過的照「錯過的」處理。

### agent 起停時的 timer

- agent 停的時候（`ctl stop`、kernel kill、sleep），先停 timer：不再有新的到點，進行中的呼叫要殺掉。整個停的過程照 aos規範/proc 的「停之前先回完手上的呼叫」和 kernel 的 kill（最多 5 秒）。
- 每次起，第一次起也算，送出 `started` 之前不能開始任何執行。
- timer 還沒準備好時收到的 `X agent timer …` 請求（例如從 `started` hook 來的）先擱著，等 timer 準備好再回。

### timer proc 當掉

timer 跑不起來時，`X agent timer …` 返回非 0，並在 stdout 用英文說明，agent 的 status 帶一個警告。什麼時候不再試由實作決定。

### agent 沒了

agent 沒了（例如 `kill -9` 之後），timer 不再叫任何東西，也不留任何還在跑的東西。

## 子指令

### timer add

`add` 每次到點就跑一次 `<target> [argv...]`（exec）；這個字串照 aos規範/base/req 的「之後要跑的程式」來寫。把 add 的 stdin 存起來，每次跑都原樣當 stdin 傳進去。返回碼 0 表示加好了。

- `--every D`：每隔 D 叫一次，第一次在 D 之後。`--after D`：D 之後叫一次。`--at T`：在 T 叫一次；跟 `--every D` 一起用時，從 T 開始每隔 D 叫一次。
- 跑得比 `-t` 允許的還久，就殺掉，算失敗。
- 名字照 event id 的規則。沒給名字就配 `t1`、`t2`、…，一路接下去，不重用。名字撞了就失敗。

D、T 和 `<target>` 見細項。

### timer rm 與 ls

- `rm <name>`：把 timer 移掉，進行中的呼叫不殺。名字不存在就返回非 0，並在 stdout 用英文說明。
- `ls`：各欄放什麼見細項。

## 到點、錯過、失敗

### 到點

timer 最多晚 1 秒跑。

- 一次性 timer 一叫就從清單移掉，不等 target 跑完。如果 target 還在跑時 agent 停了，這次就丟了，不補。
- 如果 timer 到點時上一次呼叫還沒完，就跳過這次。不同的 timer 各跑各的，不互等。
- target 在 agent 現在的 cwd 跑，env 多加 `AOS_AGENT_SELF`（跟工具一樣）和 `AOS_TIMER`=名字。
- 不留 target 的 stdout。只看返回碼判斷成不成功：0 是成功；其他都是失敗。
- 到點的呼叫不經過 `before_tool`。要擋就擋 add。

### 錯過的

到點時 timer 沒在跑（agent 停了或睡著、機器睡了、時鐘被調回去），照給 add 的 `--missed` 做：

- `once`：回來時補跑一次，不管錯過幾次。然後下一次照原本的排程格排。
- `skip`：不補跑；下一次照原本的排程格排。
- 一次性 timer 不管 `--missed`：不管過期多久，都補跑一次，然後移掉。

要每次 agent 起來都叫一次，用 `started` 的 hook，不要用 timer。晚多久算錯過，由實作定義。

### 失敗

失敗時（返回碼非 0、叫不起來、逾時）不重試；等下一次排程。「叫不起來」見 aos規範/base/req 的「叫不起來與跑了失敗」。用 emit 送出 `timer_failed`，內容是 JSON：`"agent"`、`"name"`、`"target"`、`"exit"` 和 `"output"`（stdout 的最後幾行）。`"target"` 印沒換過的形式，跟 `ls` 的 target 欄一樣。叫不起來時，`"exit"` 是 null，`"output"` 用英文說明原因。

## log、agent 忙時、叫醒、誰能用

### timer 的 log

timer 自己沒有 log：它的行寫進 agent 的 `X/log`，照 aos規範/proc 的 log 的「格式」。target 的輸出和存下來的 add stdin 不放進 log。

### agent 忙時照叫

agent 忙或暫停時，timer 照樣叫。say 呼叫照 agent 的「一輪收幾句」：在下次 llm 呼叫前把訊息加進去。要分開回，就在 argv 裡加 `--queue`。

有擱著的輪時，到點 timer 的 say 照 agent 的 park 規則開新的一輪，不併進擱著的那一輪。

### 叫不醒自己

agent 停了或睡著時，它的 timer 也停了，叫不醒它。要在指定時間叫醒它，就在管它的 agent 上加 timer（範例見細項）。

如果管它的不是 agent（它在最上面，或在不是 agent 的 kernel 底下），aos 裡沒有東西能照時間叫醒它。

### 誰能用 timer

誰能對這個 agent say，誰就能用 timer，跟 agent 的 emit 一樣。
