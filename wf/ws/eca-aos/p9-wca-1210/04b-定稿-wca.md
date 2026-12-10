線 p9-wca-1210 第四站（細化）的定稿：wca（webchat agent）規範 0.1.0 全文（照第 350 段改名、題 1 甲、題 2 乙），後面附細化改了什麼、agent 規範逐條對照表、原始碼夾、iface-check 的種類檔、原型怎麼做、出處與拿不準；規範線照它搬成 `proto9/spec/aos/wca.md` 與 `map/wca.md`。

← [04-細化](04-細化.md)｜上一份 [04a 定稿-webchat介面](04a-定稿-webchat介面.md)｜下一份 [04c 施工計劃](04c-施工計劃.md)｜草案 [03b](03b-草案-wca.md)

依據：原話第 344 段（符合 agent 規範、不是 eca）、第 346～349 段（續同一段、只送新的；對不上就開新的整段貼；舊的不留；超過上限強制 compact、再超過截前面的）、第 350 段（名字、題 1 甲、題 2 乙、其餘照推薦）、第 189 段的前例（agent 的事都在 aos 這邊做，對方只出一輪字）。下面兩條分隔線之間是要搬進規範夾的全文；`X`＝一隻 wca，`W`＝它用的 webchat proc（webchat介面）。

---

這份是 aos wca agent 規範的現在全文：wca＝webchat agent，一隻腦在網頁聊天頁面上的agent，承繼agent規範，把webchat proc上的一段對話當llm接口用；出處看 [map/wca.md](map/wca.md)。

aos wca agent 0.1.0（需要 基礎通用規範 ≥ 0.1.0、擴充通用規範 ≥ 0.7.0、agent・執行中的本體 ≥ 0.2.0、proc ≥ 0.2.0、llm介面 ≥ 0.1.0、webchat介面 ≥ 0.1.0；擴充 compact ≥ 0.1.0、llm-self ≥ 0.1.0；另一份，專門給wca，領域爲wca；承繼agent規範，第一版：把webchat proc上的一段對話當llm接口用）：
    這是一隻腦在網頁聊天頁面上的agent：它問模型，就是往一隻webchat proc（W）上自己的那一段對話送一句、等頁面答完。
    切法：X wca <子指令>。wca自己的東西放 X/wca/ 底下。
    wca承繼agent規範：agent規範每一條在wca上照舊，不換讀法；只有第10條是agent・執行中的本體第16條（不自動重試）的例外，那裡寫明。這份只加wca自己的。
    agent該做的（收話、記history、狀態、hook、信、timer、叫工具）都在aos這邊做，頁面只負責一輪出字。前文留在頁面那邊、aos看不到頁面記得的全部，是wca接受的前提。
    wca不是eca（external coding agent）：沒有畫面、沒有CLI；頁面叫不到aos的工具，工具由轉接把頁面回的字讀成calls（第3條）。

## llm：webchat轉接

    1.wca的llm（X agent llm印的那個）是一支webchat轉接（webchat-llm）：照llm介面第3～5條被叫，把這一次交給W上的一段對話（webchat介面第5條的send），頁面答完才回。
        X agent llm 印的是：轉接的路徑、W的絕對路徑、帶的參數（例如 --model）。換W、換模型就是 X agent llm set 同一支轉接換參數（agent・執行中的本體第14條）。
        轉接是自己執行的（基礎通用規範・呼叫第2條），直接叫W，不經llm kernel；往頁面送話的排隊由W管（webchat介面第8條），要擋誰能用，hook掛在W（webchat介面第12條）。
    2.轉接從env的 AOS_AGENT_SELF 知道自己替哪隻agent做事（擴充llm-self），照它找到這隻wca對著的那一段對話（第4條）。
        沒有AOS_AGENT_SELF時（沒帶擴充llm-self、原始碼的一次性 agent ask、轉接被擺在llm kernel後面〔擴充llm-self第1條：交給對方執行拿不到env〕）：轉接不知道替誰做事，每次都開一段新的對話、整段貼（第6條），不接著誰；答完就把那一段刪掉（同第8條），轉接帶 --keep 的才留。
            這是可以用的另一種做法，不是wca主要的；這樣用的agent不算wca（第15條）。
    3.工具：頁面叫不到aos的工具（走不了擴充aos-mcp）。轉接把stdin的tools寫成一段說明，跟整段貼一起貼給頁面（第6條），約好頁面要叫工具時回一段固定格式的字。
        轉接讀得出來，就回 {"text", "calls"}（llm介面第4條），calls的id由轉接編；讀不出來的，整段當最後的回答。
        之後照agent規範原樣走：驗inputSchema、before_tool、執行、tool事件（agent・執行中的本體第17、22、24條）。工具的結果在下一次問模型時，轉接當成新的一句送進同一段對話（第4條）。
        約定的格式是實作。頁面照不照約定回，這版不保證。

## 對上頁面上的那一段對話

    4.一隻wca對著W上的一段對話。平常每次問模型只送新的：history接在上次送過、答過的那幾則後面多出來的——這一輪的話、停著沒答到的話、工具的結果、append進來的user；前文是頁面自己記得的。
        話帶了from（agent・執行中的本體第37條）的，轉接把它寫在那一句前面。
        對的是哪一段，記在本體 X/wca/ 底下（怎麼存是實作）；agent・執行中的本體第26條「接著的設定」加這一項：停了再起，接著同一段。
        X wca conv：印出現在對的是哪一段，一行：W的根基 TAB 對話id。還沒有就不印，返回碼0。-j：印一行JSON {"webchat", "conv"}。
    5.對不上就換一段：轉接每次被叫，拿這次的system、tools、history跟「那一段對話是照什麼送出來的」比；對不上，就開一段新的對話、整段貼一次（第6條），之後續新的那一段。
        對得上＝送過的每一則都還原樣在history的最前面、頁面答的每一則也原樣在、system與tools沒變、W與模型沒換。送到哪、回了什麼，轉接在送之前與答到之後各記一次。
        照第11條截過才送出去的，記成照整份送的：截斷不算對不上。
        所以下面這些都從下一次問模型起換一段（agent・執行中的本體第13條的「從它下一次問模型起生效」、第9條cancel的「等於這一輪沒發生過」，在wca上靠這條成立）：
            history rm、set、summarize，或append了一則assistant；system set；tools add、rm；擴充compact換過對話。
            ctl cancel丟掉了一輪（那幾句已經送進頁面）。
            上一次送進去了卻沒拿到回答（webchat介面第6條的3、轉接被收掉、agent被停）：頁面那一段多了aos這邊沒有的東西。
            X agent llm set 換了W或模型。
            X wca new（第7條）。
        那一段在頁面上不在了（webchat介面第6條的4）：當場換一段、當場整段貼，這一次問模型不算失敗。
        還沒有對話（第一次問模型）也照這條：開一段、整段貼。
        怎麼比是實作。比錯只准往「換一段」那邊錯：拿不準就換。
    6.整段貼：一句話裡依序放system、工具的說明（第3條）、整份history（含這一輪的話），讓新的那一段從頭知道前文。怎麼排、每則前面標什麼是實作。
    7.X wca new：從下一次問模型起換一段新的對話（照第5條整段貼）。返回碼0表示記下了，不等它問。給人用：那一段被自己打亂了，或想讓它重新讀一次前文。
    8.舊的不留：換了一段之後，舊的那一段從頁面上刪掉（webchat介面第4條的rm）。新的那一段第一次答到之後才刪。
        刪不掉（W沒有rm、刪失敗）：不影響這一輪。警告一行寫進status（agent・執行中的本體第8條）；那一段留在頁面上，W照舊認得（W webchat ls看得到），wca不再管它。
    9.不算一輪的問模型（stdin沒有round：擴充compact寫摘要的那一次）：另開一段新的對話、整段貼，不動這隻wca對著的那一段；答完就把那一段刪掉（同第8條），轉接帶 --keep 的才留。

## 太長

    10.要送的那一包（整段貼的，或只送新的那幾句）超過W的上限（webchat介面第9條的limit）：強制壓。
        轉接不送，返回碼6（第12條）；這一輪照agent・執行中的本體第14條停下。wca接著自己做：帶了擴充compact的先 X agent compact，做完不管成不成，再對那一輪 ctl retry（agent・執行中的本體第31條）；沒帶的直接ctl retry。
            這是agent・執行中的本體第16條「agent不自動重試」的例外，只在返回碼6這一種；別的返回碼照第16條。
        所以正在ask的人會先拿到返回碼3（agent・執行中的本體第14條：已收下，不要重送），答案之後用listen拿；加-k的照樣等到被答到。
        一輪只壓一次：同一輪（含後來併進來的話）重跑時還是超過，照第11條截，不再回6。
    11.強制截斷前面的：要送的那一包超過上限、又不能再壓時，從最舊的那一頭截掉，留最近的，截到放得下。用在三處：
            第9條compact寫摘要的那一包超過上限：截掉的那些不在摘要裡，壓完之後history裡也就沒有了。
            第10條重跑還是超過（含沒帶擴充compact、沒壓就重跑的）：只截送出去的那一份，history不動。
            第2條沒有AOS_AGENT_SELF的（沒有wca替它壓）：直接截，不回6。
        system與工具的說明不截；光這兩樣就超過上限：不送，返回碼5（第12條）。
        截掉的地方放一行英文，讓頁面知道前面有東西被截掉了。
        強制壓與截斷都要讓人知道：各往agent的stderr印一行英文（進 X/log，只寫字數與則數，不寫內容；proc 第11、14、15條），並在status第二行之後留一行警告（agent・執行中的本體第8條）。

## 轉接的返回碼

    12.轉接照llm介面第5條：0表示回了；非0表示這次沒問成，原因在stdout（英文）。非0再分（agent的llm_failed事件帶得到這個數，agent・執行中的本體第16條）：
            1：晚點再試可能會好。webchat介面第6條的1（沒送進去），與3（送進去了沒拿到回答；下一次照第5條換一段）；W叫不動、沒收尾也算。
            2：叫法不對（轉接的argv、stdin不對）。
            5：再試也沒用，要人來（webchat介面第6條的5；第11條放不下）。
            6：要送的超過上限，要先壓（第10條）。
        不用3：llm介面的3有固定意思。webchat介面的3在這裡變成1。

## 這版不管的、這版沒有的

    13.這版不管下面三樣，以後有需要另開規範：
        人在那一段對話裡自己打的、按重新生成、編輯前面的句子：不算一輪，status、history、事件都不反映，wca也不去查。要重來，用 X wca new。
        站上自己的工具（聯網、深度研究、畫布、記憶…）：不經agent，不驗參數，不發before_tool、tool。
        平台自己動了那一段（截短、自己做摘要）：history不跟著改。整段不見了的照第5條換一段。
    14.這版沒有：
        用量：頁面不給token數，轉接的回覆不帶usage；X agent tokens 照agent・執行中的本體第38～40條印不知道。所以看用量的自動壓（擴充compact第8條說的那種hook）不會觸發，太長靠第10條。
        畫面：沒有eca的open、close、watch、peek。要看，自己在瀏覽器打開那一段。
        把送進去了卻沒拿到的回答撈回來：不撈，照第5條換一段。
        擴充aos-mcp：wca用不到（第3條）。

## 哪一隻是 wca

    15.是不是wca以實際為準，不是純看清單（擴充通用規範第7條）：llm是webchat轉接（第1條）、而且帶了擴充llm-self的agent就算wca，原始碼夾最上層清單沒寫wca也算，起來後照實際登記。
        要它起來就是wca，就把wca寫進原始碼夾的最上層清單（擴充通用規範第5條），跟agent同一套；本體的清單是登記。
        清單寫了wca、llm卻不是webchat轉接或沒帶llm-self：不算wca、不登記，警告一行。對不是wca的agent叫 X wca …，返回碼非0。

## wca 被停

    16.wca被停（agent・執行中的本體第44條那幾種）時，正在問模型的那一次不等頁面答完：轉接被收掉，W替它按頁面上的停止（webchat介面第7條）。
        那一輪照agent・執行中的本體第26條留著，再起後跟下一句一起送；那時照第5條換一段（頁面那一段多了半截）。
        頁面上那一段不因爲wca被停而刪；換了一段之後才照第8條刪。

## 帶哪些 wca 的擴充

    17.wca那一級照擴充通用規範接上ext：X wca ext ls、X wca ext add <名字>。這版wca自己還沒有擴充（ls不印東西）。
        一開始帶哪些，寫在wca那一級自己的meta：S/wca/.aosm 指出它在哪（擴充通用規範第5條）。agent的擴充寫在agent那一級的。
        wca要靠agent的兩個擴充：llm-self（第2、15條）、compact（第10條）。沒帶compact的照第10條不壓直接重跑、照第11條截，起來時警告一行。

---

## 細化改了什麼（對 03b 草案）

1. **改名**（第 350 段）：wca 全名 website chat agent → webchat agent；「聊天頁轉接」→「webchat轉接（webchat-llm）」；「門口」→「W」「webchat proc」；`chat介面` → `webchat介面`；`X wca conv -j` 的鍵改 `{"webchat", "conv"}`；開頭補 eca 全名 external coding agent。
2. **題 2 乙**（第 350 段）：第2、9條一次性開的對話答完就刪，轉接帶 `--keep` 才留；草案第9條「等使用者裁」那句拿掉。`--keep` 是轉接的參數（寫在 `X agent llm` 那一行），不是 wca 的子指令：一次性 agent ask 沒有本體，只能從 llm 那一行帶。
3. **第1條**：題 1 甲寫進條文（不經 llm kernel、排隊歸 W、要擋誰掛 hook 在 W）。
4. **檔頭的需要改了四處**：agent・執行中的本體 0.6.0 → 0.2.0（條文引的第8、13、14、16、26、29、31、37、44條 0.2.0 全文〔`8c4f3e70d`〕就有，第61條只在對照表裡）；擴充通用規範 0.8.0 → 0.7.0（第7條 0.7.0 就有〔`c4b3e09f8`〕，跟 eca 一致）；擴充 compact 0.2.0 → 0.1.0（0.2.0 只多了 argv 怎麼分）；拿掉 agent・原始碼（第2條的一次性 agent ask、第17條都是指路，eca 也沒列）。
5. **第4條「新的」改寫**：草案寫「這一輪的話與工具結果」。對照 `agentround.py`，history 裡多出來的還有停著沒答的話（agent 第14、26條併進下一輪的）與 append 進來的 user；只送 round 會漏。改成「接在送過的後面多出來的」。
6. **第5條補「截過的算對得上」**：草案把它列在拿不準第 5 項；不補的話第11條截過一次以後每次都重貼、每次都超過，會一直截。
7. **第5條的 cancel 引錯條**：草案寫 agent「第7條 cancel」，現行第7條是 `X agent ctl` 總述，「等於這一輪沒發生過」在第9條。改成第9條。
8. **第10條寫明是 agent 第16條的例外**：第16條明寫「agent不自動重試」，wca 卻自己 compact＋retry；草案對照表寫「照字面」是錯的。照第 349 段（他要的是強制壓）保留做法，改成寫明例外、只限返回碼 6。
9. **第10條「只壓一次」的單位**：草案說「重跑的那一次」；實際上停著的輪在下一句話來時會併進下一輪（agent 第14條），所以改成「同一輪（含後來併進來的話）」。
10. **第17條沒帶 compact**：草案說「直接照第11條截」，但轉接不知道 agent 帶了什麼。改成照樣回 6、wca 不壓直接重跑、重跑時截。結果一樣，轉接只要一種規則。
11. **第15條加「帶了 llm-self」**：沒有 AOS_AGENT_SELF 的轉接每次開新的、第4～8條都不成立，算 wca 就名不副實；草案拿不準第 9 項（擺在 llm kernel 後面不算 wca）也是同一個理由。
12. **第12條**：補「W 叫不動、沒收尾也算 1」（草案沒寫 webchat 回 125 時怎麼辦）。

## agent 規範逐條在 wca 上怎麼成立（核過第三站那張）

「照字面」＝條文一個字不用改就成立。條號照現行 `agent/01`～`05`（0.6.0）。

| agent・執行中的本體 | 在 wca 上 | 靠什麼、要注意的 |
|---|---|---|
| 1～6 say、ask、listen、chat、成敗 | 照字面 | 都在 aos 這邊。一輪比較慢（排隊加頁面出字）；ask 預設等 600 秒照舊 |
| 7、9～11 ctl、ctl cancel、被丟掉的話 | 照字面 | history 那邊照拿掉；轉接被收掉、W 按停（webchat介面第7條）；頁面多出來的那幾句靠 wca 第5條換一段 |
| 8 status、12 pause／resume | 照字面 | 強制壓、截斷、刪不掉的警告寫在第二行之後（wca 第8、11條） |
| 13 history、system 改了下次生效 | 照字面 | wca 第5條（第 348 段） |
| 14、15 llm、llm set、沒問成、多帶的鍵 | 照字面 | wca 第1、12條；換 W 或模型＝換一段 |
| 16 不自動重試、llm_failed 的 exit | **例外一處** | 返回碼 6 時 wca 自己 compact＋retry（wca 第10條）；其他返回碼照字面 |
| 17～18、22～24 tools、before_tool、tool | 照字面 | wca 第3條：轉接回 calls，之後全在 aos 這邊。頁面回不回得出合格式的字，這版不保證 |
| 19～21、25 hook、emit、started、叫不起來 | 照字面 | aos 這邊 |
| 26、34 停了再起 | 照字面 | wca 第4條（對哪一段存本體）、第16條 |
| 28 cwd | 照字面 | |
| 29、33 round、ids | 照字面 | 轉接靠 round 分「一輪」與「compact 那一趟」（wca 第9條）；ids 用在「一輪只壓一次」（wca 第10條） |
| 30～32 擱著、ctl retry | 照字面 | 轉接不回 3，不會擱著。retry 重跑：上次沒送進去的續同一段；送進去沒答到的換一段，不會在同一段重複送 |
| 35～37 --from | 照字面 | wca 第4條 |
| 38～42 用量、tokens、llm 事件 | 照字面，數字永遠是不知道 | wca 第14條；agent 第38條准「沒帶就是不知道」 |
| 43～50 被停時還在等的 | 照字面 | wca 第16條；agent 不等頁面 |
| 51～60 timer、mail | 照字面 | aos 這邊；信的通知 hook 對自己 say，就是再送一句進頁面 |
| 61 ext 兩級 | 照字面，多一級 | wca 第17條（X wca ext） |
| 擴充 goal | 照字面 | goal_done 是工具，走 wca 第3條；`goal set` 會改工具清單 → 換一段（拿不準第 1 項） |
| 擴充 compact | 照字面 | 寫摘要那次另開一段（wca 第9條）；壓完下一次換一段；它的自動壓 hook 不觸發，改靠 wca 第10條 |
| 擴充 llm-self | 要帶 | wca 第2、15條 |
| 擴充 tools-call、as-kernel | 照字面 | 跟頁面無關 |
| 擴充 aos-mcp | 用不到 | 頁面不是 MCP 用戶端 |
| agent・原始碼 1～7 | 照字面 | 一次性的 agent ask 沒有本體，照 wca 第2條每次另開一段、答完刪 |

這版明寫不做的：wca 第13條三樣、第14條四樣。

## 原始碼夾長什麼樣（照 `499453fd9` 之後的寫法）

```
S/.aosm              {"lookup": "shallow", "meta": "meta.json"}
S/meta.json          {"ext": ["agent", "wca"]}
S/agent/.aosm        {"meta": "meta.json"}
S/agent/meta.json    {"ext": ["llm-self", "compact", "goal"]}
S/agent/llm          <webchat-llm 的絕對路徑> <W 的絕對路徑> --model "<模型名>"
S/agent/system       （系統提示）
S/agent/tools/       （工具，照 tooldef）
S/wca/.aosm          {"meta": "meta.json"}
S/wca/meta.json      {"ext": []}
```

- 最上層清單寫全（agent、wca 都寫），跟 eca 一樣；清單是登記，有沒有 wca 看實際（第15條）。
- 起來之後本體多出：`X/wca/.aosm`、`X/wca/meta.json`（四個鍵照擴充通用規範第6條）、`X/wca/conv.json`、`X/wca/new`（見下面原型）。W 是另一隻 proc，自己有原始碼夾（`src/webchat-maigpt`），不在 S 裡面。
- 出廠不帶 wca 的原始碼夾（要 W 的絕對路徑，每台不同）；`webchat-maigpt` 的 README 附這一份當範本。

## iface-check 的種類（`proto9/py/kinds/` 一種一個檔，不改檢查程式本體）

`kinds/wca.json`：

```json
{
  "how": "Looks at TARGET/.aosm and the meta its \"meta\" points to: wca in that meta's \"ext\" list is a wca agent, nothing called. Otherwise (no .aosm, no meta, not readable, not listed) calls TARGET wca ext ls: exit 0 is a wca agent; nothing there answering it or another exit is not.",
  "ext": "wca",
  "calls": [["wca", "ext", "ls"]]
}
```

`kinds/webchat.json`（沒有 `"ext"`：webchat proc 這版不接 ext，只看實際）：

```json
{
  "how": "Calls TARGET webchat status: exit 0 with a first line of offline, idle, busy or stopping is a webchat proc; nothing there answering it, another exit or another first line is not.",
  "calls": [["webchat", "status"]],
  "first-line": ["offline", "idle", "busy", "stopping"]
}
```

`proto9/py/test.sh` 跟著改三處：第 144 行 `DEF` 多兩行 `wca ext ls`、`webchat status`（照種類名排：agent、eca、kernel、wca、webchat）；第 153 行 kind ls 變 `"agent eca kernel wca webchat "`；第 156 行錯誤訊息列出五種。另加測試項：8.14 wca 看登記不叫、8.15 webchat 叫 status 認得、8.16 第一行不對不算（用假的可執行檔，不起真的 webchat proc）。

## 原型怎麼做（不進規範；第五站照這個做）

**轉接 `webchat-llm`**（`proto9/experiments/agent-1207/webchat-llm`，拆 `wcllm*.py` 保每檔 ≤300 行）：

- argv：`webchat-llm <W> [--model M] [--effort E] [-t S] [--keep]`。`-t` 預設 240 秒，是這一次被叫的總預算，跨好幾次叫 W 共用（agent 的 llm 上限 `LLM_TIMEOUT` 是 300）。
- 哪一種：env 沒有 `AOS_AGENT_SELF` → 一次性；stdin 沒有 `round` → compact 那一趟；兩種都開新的一段、整段貼、答完 `rm`（`--keep` 不刪），不碰記錄檔。其餘 → 接著同一段。
- 記錄檔 `X/wca/conv.json`（暫存檔再改名）：`{"webchat": W, "model", "effort", "conv": "c7", "state": "answered"|"pending", "sys": 指紋, "tools": 指紋, "fp": [每則的指紋…], "over": [ids] 或 null}`。
  - 正規化一則：`role`、`text`；assistant 的 `calls` 只取 `id`、`name`、`args`；tool 取 `id`；user 取 `from`。不看 `ids`、`ok`、`name`（tool 那則的）。指紋＝sha256（JSON 照鍵排序）；tools 先照名字排。
  - 對得上＝`state` 是 answered、W／model／effort 一樣、sys 與 tools 指紋一樣、`fp` 是這次 history 指紋的開頭、多出來的那幾則裡沒有 assistant、`X/wca/new` 不在。
  - 送之前寫 pending；W 回 1、2、5 改回原樣；回 0 寫 answered 並把答到的 assistant 那則的指紋加進 `fp`（照它會存進 history 的樣子算：`{"role": "assistant", "text": 原樣, "calls": …}`）；回 3、125、被收掉就留著 pending（下次自然對不上）。
- `X wca new` 寫一個空檔 `X/wca/new`；轉接換新的一段時拿掉。用兩個檔是為了 agent 與轉接不搶寫同一個檔。
- 換一段時：先開新的、整段貼、答到；再 `W webchat rm <舊的>`（自己的短逾時 15 秒，算在總預算裡）；刪不掉加一筆警告。
- 太長：每次先 `W webchat limit`。超過時：有 `over` 而且這次 round 的 ids 包住 `over` → 截；否則把 `over` 記成這次 round 的 ids、回 6。截法：從最舊的整則開始拿掉，開頭加一行 `[aos: N earlier messages cut to fit the page limit]`；最後一則還放不下就截它的開頭留結尾；system＋工具說明本身就放不下 → 回 5。
- 字元照 UTF-16 算（同 04a）。
- 整段貼的格式沿用 12-09 `maigpt-llm` 的 `flatten()`：`[aos]` 說明、`[system]`、`[user from …]`、`[assistant]`、`[tool result <id> <name>]`，結尾接一段說明；只送新的那幾則用同一種標頭。
- 工具約定：說明裡要頁面「要叫工具時只回一段 ` ```aos-calls ` 圍起來的 JSON 清單 `[{"name": …, "args": {…}}]`」。讀得出來就回 `{"text": 圍起來以外的字, "calls": [{"id": "w1", …}]}`（id 由轉接編，`w` 開頭加記錄檔裡的流水號）；JSON 壞了或名字不在 tools 裡 → 整段當回答。
- 回覆多帶 `"warnings": ["…"]`（llm介面第6、7條准多帶鍵）：強制截了幾則、舊的那段刪不掉。
- 返回碼對應：webchat 0 → 0；1 → 1；2 → 2；3 → 1（記 pending）；4 → 當場開新的一段整段貼（這次不算失敗）；5 → 5；125、叫不動、W 的 status 檔不在 → 1。

**agent 這邊 `agentwca.py`**（`WcaMixin`，加進 `Agent` 的 mixin 清單）：

- `agentext.py` 加一行：`register('wca', (), here=lambda a: a.wca_llm() is not None, absent='its llm is not webchat-llm with llm-self')`。`wca_llm()`：llm 第一個字的檔名是 `webchat-llm`、而且帶了 llm-self 才回 `(W, 參數)`（認法收在這一處，第 336 段）。
- `agentcalls.py` 照 eca 那行加 `if head == 'wca': return self.h_wca(rest, …)`：`conv`、`conv -j`、`new`；`ext` 走現成的子領域 ext。
- `agentround.py`：llm 回 0 時，是 wca 就把 `reply.get('warnings')` 逐條 `self.warn()`、往 stderr 印一行；llm 回 6 而且是 wca → 照現有沒問成的路走完（llm_failed 照發），再排一件「有 compact 就 compact，然後 ctl retry 那幾個 ids」。
- 沒帶 compact 的 wca 起來時 `warn('wca carries no compact: an over-long turn is cut, not compacted')`。

## 出處與拿不準

| 條 | 依據 | 備註 |
|---|---|---|
| 檔頭、開頭五行 | 第 344 段（符合 agent 規範、不是 eca）；第 350 段（wca＝webchat agent、eca＝external coding agent）；寫法比照 `eca.md` 檔頭 | 「agent 該做的都在 aos 這邊」是第 189 段的前例 |
| 第1條 llm 是 webchat轉接 | agent・執行中的本體第14條要求 llm 照 llm介面；比照 eca 第5條；名字第 350 段 | |
| 第1條 不經 llm kernel | 第 350 段題 1 甲 | 跟第 228 段「流量交 llm kernel 管」不同，他選了甲 |
| 第2條 AOS_AGENT_SELF | 比照 eca 第8條、擴充llm-self第1條 | 沒有時整段貼＝第 346、347 段說的「另一種可以用的做法」 |
| 第2、9條 答完就刪、--keep | 第 349 段（舊的不留）、第 350 段題 2 乙 | 第 250 段的「留不留要能選」靠 --keep |
| 第3條 工具走文字約定 | 第 228 段第 5 題（看它回的 json 合不合要求） | 推的，暫定 |
| 第4條 只送新的、續同一段 | 第 346、347 段 | 「新的」的範圍、`X wca conv` 是推的 |
| 第5條 對不上就換一段 | 第 348 段 | 列的各種情況、「截過算對得上」是推的 |
| 第6條 整段貼 | 第 348 段；原型 `maigpt-llm` 的 flatten | |
| 第7條 X wca new | 推的，第 350 段照推薦 | |
| 第8條 舊的不留 | 第 349 段 | 「答到之後才刪」「刪不掉就警告、不擋」是推的 |
| 第9條 compact 那一趟另開一段 | 第 349 段的精神；第 350 段題 2 乙 | 推的 |
| 第10條 超過上限強制壓 | 第 349 段 | 「回 6 → compact → retry」、agent 第16條的例外、一輪只壓一次是推的 |
| 第11條 截斷前面的 | 第 349 段（連 compact 那一包都超過就截前面的） | 第二、三種用法與「system 不截」是推的 |
| 第12條 返回碼 | 比照 llm kernel 第5、17條的 1、2、5 | 6 是新的 |
| 第13、14條 | 比照 eca 第7條；agent・執行中的本體第38條 | 推的 |
| 第15條 哪一隻是 wca | 第 340、342、343 段；擴充通用規範第7條；比照 eca 第9條 | 「要帶 llm-self」是推的，暫定 |
| 第16條 被停 | 比照 eca 第10條；proc 第5條 | 推的 |
| 第17條 ext | 第 338、339 段；比照 eca 第11條 | |

**拿不準的**（規範線照這份寫進 `map/wca.md`，洞號接著編）：

1. **「對不上」的判法太勤**（第5條）：工具清單一變就整段重貼（`goal set` 會加一支工具）。整段貼一次就是一大包，又佔額度。
2. **刪不掉舊的那一段**（第8條）：他沒說。這裡是警告、不擋、不再重試；頁面上會留下 wca 不管的對話。
3. **強制壓時 ask 先拿到 3**（第10條）：照現有機制最省事，代價是不加 `-k` 的 ask 要再 listen 一次。另一種是在同一輪裡壓完再問，ask 不斷，但跟 agent 第14、16條離得更遠。
4. **agent 第16條的例外**（第10條）：他說「強制 compact」，這裡讀成 wca 自己做；也可以讀成出廠掛一支 llm_failed 的 hook（照第16條的路），但 hook 可以被拿掉，就不「強制」了。
5. **壓過還超過時只截送出去的那一份**（第11條）：他說的截斷是針對 compact 那一包；這一種是照樣推的。history 不動，aos 這邊看得到的比頁面多。
6. **檔頭只列 compact、llm-self 兩個擴充**：eca 列了五個（第 207 段）。wca 自己的條文只用到這兩個。
7. **llm 中途換成或換掉 webchat轉接時算不算 wca**（第15條動態的那一面）：eca 也沒寫，這裡不寫。
8. **原型認 wca 看檔名 `webchat-llm`**（比規範窄）：同 eca 看 `eca-llm`；認法收在登記那一處。
9. **擺在 llm kernel 後面、沒帶 llm-self 的不算 wca**（第2、15條）：那是一隻用了「網頁當模型」的普通 agent（12-09 的原型就是這樣）。

**檔頭的需要**：基礎通用規範 ≥ 0.1.0（第1條「自己執行」，呼叫第2條）；擴充通用規範 ≥ 0.7.0（第15、17條；第7條 0.7.0 起）；agent・執行中的本體 ≥ 0.2.0（開頭「承繼」與第4、5、8、10、11、12、14、16條引的條文）；proc ≥ 0.2.0（第11條 log）；llm介面 ≥ 0.1.0（第1、3、12條）；webchat介面 ≥ 0.1.0（第1、5、8、10、12、16條）；擴充 compact ≥ 0.1.0（第9、10條）、llm-self ≥ 0.1.0（第2、15條）。沒列的：eca、llm kernel、agent・原始碼、擴充 aos-mcp（都是比較、指路或說明用不到）。
