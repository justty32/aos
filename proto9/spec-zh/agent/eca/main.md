這份是 eca 規範的「主線」：eca 的 llm 是一個 CLI 轉接，畫面在同一個對話裡跑同一個 CLI。

# eca：主線

← [eca](readme.md)

llm 的 「stdin」、「stdout」和「返回碼」：見 aos規範/llm。`"media"` 和「不准偷偷丟掉圖」：見 aos規範/llm 的 media 支線。say、ask、history、status、`ctl cancel`、失敗的 llm 呼叫、`AOS_AGENT_SELF`、`X agent tools`、`before_tool`、`tool`：見 aos規範/agent。`X agent compact`：見 aos規範/agent/compact。llm-self：見 aos規範/agent/llm-self。`X agent tools call`：見 aos規範/agent/tools-call。aos-mcp：見 aos規範/agent/aos-mcp。信箱：見 aos規範/agent/mail。畫面、open、close 和「畫面不在了」：見 [main-screen.md](main-screen.md)。哪個 agent 是 eca：見支線 [as-eca.md](as-eca.md)。下面的 X 是一個 eca 的根基。

## CLI 轉接

eca 的 llm（`X agent llm` 印出來的那個）是一個 CLI 轉接：它依 aos規範/llm 的「stdin」、「stdout」和「返回碼」被叫，把這次呼叫交給 CLI（例如 Claude Code），等 CLI 做完才回覆。

- CLI 自己叫工具，所以回覆裡不帶呼叫；文字是 CLI 對這次呼叫的最後答案。
- 要用 stdin 裡的工具，CLI 透過 aos-mcp 叫它，aos-mcp 再透過 `X agent tools call` 叫。
- eca 的 llm 那一行若指名一個 eca kernel，轉接在每次起 CLI 之前，先向這個 eca kernel 拿一個位子，一直拿到那個 CLI 結束：一輪的 turn、compact 呼叫、同一次呼叫裡再起的 CLI（見 aos規範/agent/eca/kernel）。沒拿到位子（被拒、被丟掉、eca kernel 停了或連不上），就不起 CLI：這是一次失敗的 llm 呼叫，返回碼非 0（不是 3），stdout 寫 `no eca slot:` 和原因。沒指名的那行就不要位子。

### CLI 轉接收圖

eca agent 要裝了圖片擴充才收得到圖（見 aos規範/agent/image）。這一輪的信息帶有 `"media"` 時，在每句話後面寫出每張圖的路徑，一行一張（連同它的 mime 和原檔名）。CLI 用自己的讀檔工具讀圖。有圖沒字的信息，一樣交給 CLI。行的格式、哪些 CLI 收圖，由實作決定。

- 把信息交給 CLI 之前，先檢查每張圖都讀得到。只要有一張讀不到，或這種 CLI 不收圖，就什麼都不交，照 aos規範/llm 的「不准偷偷丟掉圖」：返回碼 2，stdout 用英文說明是哪一句、哪一張圖、為什麼。
- 這個檢查排在看畫面開不開之前：它不算「畫面開著時擋掉」，「畫面不在了」也不會自動再跑一次。檢查過了，畫面關著就照上面交信息；畫面開著就照「畫面開著時擋掉」。
- 只交這一輪信息帶的圖，不交 history 裡以前的圖（CLI 在同一個對話裡）。同一輪再跑一次會再寫一遍，所以 CLI 可能讀兩次。
- 轉接在起 CLI 或開畫面時，安排好 CLI 讀圖片夾的權限；怎麼做由實作決定。CLI 拿到路徑卻沒讀圖，轉接若偵測得到，就返回非 0 的返回碼（不是 3）；偵測不到就不管。

## 同一個對話

畫面跑同一個 CLI，和透過 llm 的呼叫在同一個對話裡。畫面關著時，信息還是要有人回（say 和 ask 照 agent）。

- 對話怎麼共用、轉接怎麼對上 history，由實作決定。
- 還沒有對話就先跑 open，畫面的對話算不算同一個，由實作決定。從第一輪透過 llm 跑起才保證。

### 畫面開著時擋掉

畫面開著時，透過 llm 的呼叫立刻被擋掉，不另起 CLI：返回非 0 的返回碼（不是 3；見 aos規範/llm 的「返回碼」），stdout 用一句英文說畫面開著。對 agent 來說，這是一次失敗的 llm 呼叫：這一輪停下，信息留著。信還是會進信箱。

- open 印出來的 screen xxx 還在，畫面就算開著。有沒有人接上去不管。
- eca 擴充可以先把信息放進開著的畫面，照那個擴充的規範。放不進去，這條才擋這次呼叫。

## 中途接進正在跑的一輪

一輪的呼叫在沒有畫面下跑著時，這中間說的一句話可以接進這次呼叫：轉接把它交給 CLI，CLI 在下一次模型請求之前，把它收進同一個 turn。這就是 aos規範/agent 的「一輪收幾句」：對 CLI 轉接，CLI 的下一次模型請求就是下一次模型呼叫。

- 只有不帶 `--queue`、不帶圖、也不是 `/` 開頭的信息可以接進來。被 `ctl retry` 放回去的一輪，沒有信息能接進來；`ctl pause` 還沒生效時說的也不行（在它之前交出去的，仍照下面算收進）。
- CLI 收進去才算收進，不是交出去就算。從那時起，它就和兩次模型呼叫之間收進的信息一樣屬於這一輪：共用這一輪的一個答案，cancel 會連同這一輪一起丟掉，失敗的 llm 呼叫會把它和這一輪一起留著。
- CLI 沒收進去的信息就等著，跟下一輪走。沒有信息會被答兩次。
- 已經交給 CLI 的信息收不回來，就算 CLI 還沒收進去也一樣。`ask` 的 `-t` 在它身上逾時時，不會撤回：`ask` 返回碼 3，和已收進的信息一樣。對它下 `ctl cancel <id>`，和對任何還沒收進的信息一樣被拒（返回碼非 0，什麼都不變），所以擋不了 CLI 把它收進去。
- CLI 在同一次呼叫裡用自己的 turn 答了一句話時，轉接還是只回覆一次：依序把答案接起來，用量加總。
- `before_received` 照常為它跑。`before_llm` 不再問一次：沒有新的模型呼叫。
- 哪些 CLI 做得到、怎麼做，由實作決定。其他 CLI，信息等到下一輪。

## 不管的三樣

這三樣不管：

- 人在畫面上打的字：它不是一輪，status、history 和 events 都不反映它。例外：eca 擴充把一輪的信息放進畫面時（見「畫面開著時擋掉」），人在畫面上停掉正在答這一輪的 CLI turn，這一輪就結束，像 `ctl cancel` 一樣被丟掉。
- CLI 自己的工具（例如 Bash、Write）：它們不經過 agent，參數不檢查，`before_tool` 和 `tool` 也不觸發。要擋它們，用 CLI 自己的 hook；eca 自己的 guard 擋 Bash 的三種失誤（guard）。
- CLI 改自己的對話（例如自己 compact，或人打 `/clear`、`/compact`）：history 不跟著變。

## history rm、set、summarize 拒絕

CLI 保管 eca 的對話，aos 不去改它。在 eca 上，`X agent history rm`、`set` 和 `summarize` 什麼都不改，不管參數和 stdin 是什麼：返回碼 2，stdout 用一行英文說原因、什麼都沒改、要改用什麼。`ls` 和 `append` 和別的 agent 一樣能用。

- 每個宣告成 eca 的 agent 都是這樣，不管它的 llm 跑哪個 CLI，它的 llm 不是 CLI 轉接時也一樣。跑 CLI 轉接但沒宣告 eca 的 agent，不是 eca，不會被拒。
- `X agent compact` 和 `ctl cancel` 還是和別的 agent 一樣會改 history：compact 把前面的項目換成摘要，`ctl cancel` 丟掉不要的一輪。

## 轉接靠 AOS_AGENT_SELF

CLI 轉接從 env 裡的 `AOS_AGENT_SELF`（由 llm-self 擴充提供）知道自己替哪個 agent 做事。
