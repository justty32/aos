這份是 eca 規範的主線：eca 的 llm 是一支 CLI 轉接，畫面裡跑的是同一支 CLI、同一段對話。

# eca：主線

← [eca](readme.md)

llm 的「stdin」「stdout」「返回碼」見 aos規範/llm，`"media"` 與「不准偷偷丟掉圖」見 aos規範/llm 的支線 media；say、ask、history、status、`ctl cancel`、沒問成、`AOS_AGENT_SELF`、`X agent tools`、`before_tool`、`tool` 見 aos規範/agent；`X agent compact` 見 aos規範/agent/compact；llm-self 見 aos規範/agent/llm-self；`X agent tools call` 見 aos規範/agent/tools-call；aos-mcp 見 aos規範/agent/aos-mcp；信箱見 aos規範/agent/mail。畫面、open、close、「畫面不在了」見 [main-screen.md](main-screen.md)；哪一隻是 eca 見支線 [as-eca.md](as-eca.md)。下面的 X 是一隻 eca 的根基。

## CLI 轉接

eca 的 llm（`X agent llm` 印的那個）是一支 CLI 轉接：照 aos規範/llm 的「stdin」「stdout」「返回碼」被叫，把這一次交給 CLI（例如 Claude Code）做完才回。

- CLI 自己叫工具，所以回覆不帶 calls，text 是 CLI 這次最後的回答。
- stdin 的 tools 那幾支，CLI 要用時經 aos-mcp 叫，aos-mcp 再經 `X agent tools call` 叫。
- env 有 `AOS_ECA_KERNEL` 時，轉接每起一個 CLI 之前先向 eca kernel 拿一個名額，佔到那個 CLI 結束：一輪的那一次、compact 那一次、同一次裡再起一次的 CLI 都是（見 aos規範/agent/eca/kernel）。拿不到名額（被拒、被 drop、eca kernel 正在停或連不上）就不起 CLI：算一次沒問成，返回碼非 0（不用 3），stdout 寫 `no eca slot:` 與原因。沒有這個變數就什麼都不問。

### CLI 轉接收圖

eca 那隻 agent 帶了擴充 image（見 aos規範/agent/image）才收得到圖。這一輪要交給 CLI 的話帶 `"media"` 時，把每張圖的 path 寫在那句話後面，一張一行（帶 mime 與原檔名），由 CLI 用它自己的讀檔工具去讀。有圖沒有話的句子照樣交。那幾行怎麼寫、哪幾種 CLI 收圖，是實作。

- 交之前先查每張圖讀不讀得到。有一張讀不到，或這種 CLI 不收圖，照 aos規範/llm 的「不准偷偷丟掉圖」整次不交：返回碼 2，stdout 用英文寫出哪一則、哪一張、為什麼。
- 這一步在看畫面開著沒之前：不算「畫面開著時擋掉」，畫面不在了也不照「畫面不在了」自動重跑。查得過的，畫面關著照上面交，開著照「畫面開著時擋掉」。
- 只交這一輪的話帶的圖：history 裡更早的不再交（CLI 在同一個對話裡）。同一輪重跑照樣再寫一次，CLI 可能讀到兩次。
- CLI 讀放圖那個夾的權限，由轉接在起 CLI、開畫面時安排，是實作。CLI 拿到路徑卻沒讀到：轉接查得出來的，返回碼非 0（不用 3）；查不出來的不管。

## 同一個對話

畫面裡跑的就是這支 CLI，跟 llm 那條路是同一個對話。畫面關著時，話照樣要答（say、ask 照 agent）。

- 怎麼接同一個對話、轉接怎麼對上 history，是實作。
- 還沒有對話時就 open：畫面上那段算不算同一個對話是實作；從 llm 那條路的第一輪起，才保證是同一個對話。

### 畫面開著時擋掉

畫面開著時，llm 那條路直接擋掉，不另起 CLI：返回碼非 0（不用 3，見 aos規範/llm 的「返回碼」），stdout 一句英文說明畫面開著。agent 那邊就是一次沒問成：那一輪停下、話留著。信照樣收進信箱。

- 畫面開著：open 印的那個畫面 xxx 還在。有沒有人接上不管。
- eca 的擴充可以在擋掉之前先把話接進開著的畫面，照那個擴充的規範；接不進去才照這條擋掉。

## 中途接進正在跑的一輪

一輪在畫面外問 CLI 轉接、還在跑時，這時說的話可以接進這一次：轉接把它交給 CLI，CLI 在它下一次問模型之前把它收進同一輪。這就是 aos規範/agent 的「一輪收幾句話」：對 CLI 轉接來說，CLI 下一次問模型就是下一次問模型。

- 只有沒帶 `--queue`、沒帶圖、不是 `/` 開頭的話可以接進去。`ctl retry` 重跑的那一輪不接；`ctl pause` 還沒停下來的這段時間說的話也不接（暫停前已交出去的，CLI 收進去了照樣算這一輪的）。
- CLI 真的收進去了才算收進這一輪，交給它的那一刻不算。從那時起它就屬於這一輪，跟兩次問模型之間收進來的話一樣：跟這一輪共用一個回答，取消時跟著這一輪丟掉，沒問成時跟著這一輪留著。
- CLI 沒收進去的話留著等，跟下一輪一起送。不會有一句話被答兩次。
- 已經交給 CLI 的話收不回來，CLI 還沒收進去也一樣。`ask` 的 `-t` 時間到時，它也不撤回：`ask` 返回碼 3，跟已經收進這一輪的話一樣。對它下 `ctl cancel <id>` 照任何還沒收進一輪的話拒絕（返回碼非 0，什麼都不改），所以擋不住 CLI 把它收進去。
- CLI 在同一次裡另開一輪答它時，轉接還是只回一次：照順序放各輪的回答，用量加起來。
- `before_received` 照常對它跑。`before_llm` 不再問一次：沒有多問一次模型。
- 哪些 CLI 做得到、怎麼做，是實作。別的 CLI 上，話都等下一輪。

## 不管的三樣

下面三樣不管：

- 人在畫面上自己打的：不算一輪，status、history、事件都不反映。例外：擴充把一輪的話接進了畫面（見「畫面開著時擋掉」）時，人在畫面上停下 CLI 正在答這一輪的那一輪，這一輪就結束，照 `ctl cancel` 丟掉。
- CLI 自己的工具（例如 Bash、Write）：不經 agent，不驗參數，不發 `before_tool`、`tool`；要擋，用 CLI 自己的 hook；eca 自己的護欄擋 Bash 的三種失手（護欄）。
- CLI 自己動了它的對話（例如自己壓、人打 `/clear`、`/compact`）：history 不跟著改。

## history rm、set、summarize 拒絕

eca 的對話在 CLI 那邊，aos 不改它。所以在 eca 上，`X agent history rm`、`set`、`summarize` 不管參數與 stdin 是什麼，都什麼也不改：返回碼 2，stdout 一行英文說為什麼、沒改任何東西、改用什麼。`ls`、`append` 照任何 agent。

- 宣告了 eca 的 agent 都這樣，不管它的 llm 跑哪支 CLI，llm 暫時不是 CLI 轉接時也一樣。跑 CLI 轉接卻沒宣告 eca 的 agent 不是 eca，不拒。
- `X agent compact` 與 `ctl cancel` 照任何 agent 改 history：compact 把較早的換成一則摘要，`ctl cancel` 丟掉不要的一輪。

## 轉接靠 AOS_AGENT_SELF

CLI 轉接從 env 的 `AOS_AGENT_SELF` 知道自己替哪隻 agent 做事（擴充 llm-self 給的）。
