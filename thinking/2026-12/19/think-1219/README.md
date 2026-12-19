12-19 他叫 fable（fsm，高思考）、astra、argon（neon）各自去想 12-18 沒裁的深聊（.decl 為主、portable／updatable 大小介面）；這夾放它們各自的一份。

# think-1219

← [12-19](../README.md)｜想的是 [decl-version-1218](../../18/decl-version-1218.md)、[portable-updatable-1218](../../18/portable-updatable-1218.md)

依據：他 12-19「掛一個fsm fable，思考程度開高，去想昨天的那些。然後astra和neon也跟着想。」三隻各想各的、不看彼此；都只攤選項，沒裁。

| 份 | 誰 | 一句話 |
|---|---|---|
| [fable](fable.md) | fable（anthropic-fable，effort high） | 規範裡已有四個慣例可先寫成 .decl 試格式；指令只在寫的時候跑；portable 是對哪種搬法的性質；八題 |
| [astra](astra.md) | astra（ChatGPT astra） | 拿信箱當例：規範與實作已對不上（不跑對方程式算不算約定）；.decl 示例；大介面＝多保證連著做；三方比對會忘記人的意思；四題 |
| [he-1219](he-1219.md) | 他 | 讀完第一份的原話（.iface 退場、指示詞也用 .decl、介面不一定是夾、include、portable 建在 read／write／exec 上、檔不進 .decl）與窗口當場的補充；第二輪照這份再想 |
| [argon](argon.md) | argon（agy neon） | 兩輪都被 eca 拒掉 agy 自己的工具（run_command、write_file）而整輪取消、回空白；這份是從 agy 對話庫裡被拒的那次 write_file 救回來的全文。要點：基底是可替換的外殼；.decl 補 implements、consts、types；組合別名；兩套「介面」搶名字、七個原語對不上三個、活 proc 邊跑邊改自己讓他觀記錄說謊；六題 |
| [fable-2](fable-2.md) | fable 第二輪 | 覆寫不用新語法，鍵的第一個字就是操作名（補 read、write、ls…）；plan9 沒有「宣告覆寫」，靠檔名慣例；portable＝Rust 的 Copy，做不到的自己給複製函數；連結器就是 `aos decl --check`；主版號進位址；指示詞讀的人跑有分帳號後的風險；六題 |
| [astra-2](astra-2.md) | astra 第二輪 | 拿覆寫讀寫的計數器試：抄到的是「某種讀法交出來的東西」，不等於重做一個我（讀 7、寫 7＝加七）；9P 把 walk 與列目錄分開；介面是一個值，從哪取是另一件事；include 給格子、實作接格子；搬走比複製多一個撤掉舊的權利；三題 |
| [brief-3](brief-3.md) | 第三輪簡報（opus 帶 sonnet 收） | 他的裁決、十月到 12-18 的舊想法、規範裡能收進 .decl 的頁、程式現況（沒有手寫的 .decl、parser 只認 exec 與 req）、第三輪的題目 |
| [fable-3](fable-3.md) | fable 第三輪 | v1 只在今天的格式上加 include 與另外六個基礎操作當鍵；介面是規範樹裡一個夾（decl.json＋頁＋程式），新意思開新夾；include 可帶 at 掛在某些字底下（ext 要）；標記是沒有呼叫的介面（portable）；真相從規範樹手寫的 decl.json 往下到 help、到跑著的 .decl，`aos decl --check` 當連結器；.iface 先退、mail 最後搬；只留一題：精簡到哪（timer 裡形狀只佔約十分之一） |
| [astra-3](astra-3.md) | astra 第三輪 | 展開一次、發佈結果：讀 X 不用建 X 的那套；介面 id 帶 @1，新意思 @2；req 不發一條空的 `req` 列（會吃掉所有字）；include ctl／ext 就算宣稱 req；json 一段當介面要明說 format；help 與發佈同一份表；試 timer；.iface 那套可以獨立退回；沒有要問他的題 |

他 12-19 下午裁：「$lua第一版先不做。」

## 他 12-19 下午對第二輪的裁決

原話：「walk是我隨手說的，實際的基礎操作仍是plan9那幾個。界面能不能指到json檔中的某一段，我覺得要看支援不支援……include？甲，如同C語言一樣。include卻沒做到其中幾項？照C的做法...反正就是自己承擔風險……portable就只標記一下就行，但可以做另一版標記……特殊物件？啥鬼？就自己定唄，界面的好處就是你隨便宣稱。改新意思就是開新版號。.iface全部退場，比對檔案佈局是其中一種實作，後續可以借用。」

- **$lua**：第一版不做。
- **基礎操作**：仍是 plan9 那幾個；不加 walk。
- **json 裡的一段當介面**（如 `common/iface.json/kkk`）：看「支援不支援」。宣稱支援這種位址的，讀的人看到 `iface.json` 是檔，就自己往 json 裡找；aos 自己的程式會實作，做到哪看方便。
- **include**：甲，像 C，include 進來就算宣稱實作。
- **include 了沒做到**：照 C，自己承擔風險；用別人的就是信他做到了，出事是信的人的問題。
- **portable**：只標記。另可有第二種標記：說明要用某支 exec、某種叫法來搬；兩種都行。特殊物件不另立規則，各自宣稱。
- **改意思**：整份介面換名字（就是開新版號）。介面是宣告＋程式＋規範三位一體，改的是這一整份，不是在程式裡逐個函數改名。他：「改新意思就是開新版號」「媽的，C語言.h裏面改了名字」「不要用這種dup,dup2，唉，那是寫程式，我們這邊是宣告+程式+規範，三位一體」。照前例就有答案，不該問。
- **版號怎麼寫**：不管、不定死。他 12-19 傍晚看了 .decl 頁說「@1 @2這個我不喜歡」「不要定死，版本這塊我們不管，人家想要-1, -1.0都可以」。新意思放到新位址，位址怎麼取、版號怎麼帶由寫介面的人自己定；fable 的 timer2、astra 的 @2 都不採為規定，.decl 也沒有版號欄位。
- **`.iface`**：全部退場；「比對檔案佈局」算其中一種實作，之後可以借用。
