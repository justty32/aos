這份是 agent 規範的主線（停了再起）：再起時接著本體裡的東西、停時沒答完的話、被切斷，與被停時還在等的 listen、ask、chat 怎麼回。

# agent：主線（停了再起）

← [agent](readme.md)

`ctl stop`、「停之前先回完手上的呼叫」見 aos規範/proc；start、wake、sleep、kill、`AOS_KERNEL` 見 aos規範/proc/kernel；本體放在 `X/agent/` 底下見 aos規範/base/req 的「根基的頂層建議包好」。一輪、返回碼 3、listen、ask、chat 見 [main.md](main.md)；沒問成見 [main-llm.md](main-llm.md)。下面的 X 是一隻 agent 的根基。

## 停了再起

### 接著本體裡的東西

被 kernel 再起（start、wake）時，接著原本體裡的 history 與設定：system、llm、tools、hook，與 cwd。不從原始碼重來。

- 所以 agent 要把這些存進自己的本體，放在 `X/agent/` 底下；怎麼存、什麼格式是實作。
- `cwd set` 換過的 cwd 照接著用；這裡說的 cwd 就是這個 proc 的 cwd。
- 別的條說「算接著的設定」的，也照這條存、照這條接著用。

### 話的 id 接著編

再起之後，話的 id 接著編，不跟停之前的重複。

### 停時沒答完的話

停的時候還沒答完的話，照「沒問成」那樣留在 history 裡，等下一輪一起送。再起之後是 idle，不是 paused。

- 停時還沒收進那一輪的話（在等下次問模型的，包括 `--queue` 排隊的）也一樣：再起後一律跟下一句一起送，不再各自一輪。

### 停著的輪與答案也存

停著的輪跟話的 id 一起存進本體；再起之後 `listen <id>` 照樣接得上。

停之前已經答完、還沒人來拿的答案也存，再起後 `listen <id>` 照樣拿得到。

### 被切斷

被切斷（例如被 `kill -9`，沒機會收尾）也照這幾條：當成停在最後一次存進本體的那一刻。

- 那時正在跑的那一輪也存：再起後它是停著的輪，原因寫 `the agent was cut off`；在 `X/log` 寫一行明講。
- agent 不自己重跑它，跑到一半的工具也不再跑。

### 起別的 proc

agent 要起別的 proc，就用 `AOS_KERNEL` 請管它的 kernel 起，起出來的跟它平放，不掛在它底下。只有 X 這一級也帶了 kernel 領域時不同，見 aos規範/proc/kernel 的 askernel。

## 被停時還在等的

agent 被停，指 `ctl stop`，或被 kernel 收掉時讓它自己停（kernel 的 `kill`、`sleep`、kernel 停時）。下面幾條都照 aos規範/proc 的「停之前先回完手上的呼叫」：馬上回、送完收尾再停。

### 被停時的 listen

`ctl stop` 時：還在等回答的 `listen` 馬上回，返回碼 1，stdout 用英文說明 agent 停了（例如 `agent stopped`），送完收尾再停。

### 被停時的 ask

agent 被停時：還在等回答的 ask 馬上回，返回碼 3，送完收尾再停。

- 照返回碼 3 的意思：這句已經收下，不要重送。照「停時沒答完的話」它留著，再起後會答。
- stdout 用英文說明 agent 停了、這句還留著、再起後會答、之後用 `listen <id>` 拿，最後一行是這句的 id（例子見細項）。
- 還在排隊、沒收進一輪的也一樣回 3：停的時候還沒答完的話都留著，不像 ask 的 `-t` 逾時那樣退回。
- 加 `-k` 的也回 3：`-k` 是等到被答到或 `-t` 逾時，可是停的時候還在等的呼叫要馬上回。
- 被硬收掉（例如 kernel 等滿 5 秒之後的 SIGKILL，見 aos規範/proc/kernel 的「kill 先讓它自己停」）的 agent 回不了，這條管不到；呼叫的人拿到的照 aos規範/base/req 的「返回碼與框」。

### 被停時的 chat

agent 被停時，chat 正在等回答的那一句照「被停時的 ask」的樣子回：chat 不再讀下一句，馬上以返回碼 3 結束，送完收尾再停。

- 這句還在排隊、沒收進一輪的，與 chat 加 `-k` 的，也回 3。
- stdout 跟「被停時的 ask」一樣。
- 被硬收掉的 agent 回不了，同「被停時的 ask」。

### 被停時 chat 結束的返回碼

照「被停時的 chat」結束的 chat 一律回 3；前面有被拒或失敗的句子（返回碼 1）也回 3，同「chat 結束時 1 與 3 並存」。

stdout 最後一行是被停時正在等的那句的 id。前面還有別的句子停在沒問成的輪的，那些照「停時沒答完的話」留著，最後一行照樣是正在等的那句。
