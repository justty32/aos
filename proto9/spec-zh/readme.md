這夾（spec-zh）是規範的中文版：規範怎麼分、怎麼擺、怎麼寫見 spec/；base（與它底下的 req、ext、home）、proc（與它底下的 hook、kernel、ns）、llm、webchat、agent、other（與它底下的 peer）都在這裡；「怎麼讀」說從哪裡讀起、哪些檔要讀。

# spec-zh

版本：0.1.0。整個 spec 一個版本，各份規範不寫自己的版號，也不寫需要別份幾版以上。

這夾是中文版；主版是英文的 `proto9/spec`，以它為準，只改主版。這裡的 `.md` 檔由 `wf/tools/spec-zh` 叫模型從主版產出，夾都一樣，不手改；哪頁從主版哪個檔哪一版產的記在 `.gen`。只有本檔（最上層的 readme.md）手寫。程式、`decl.json` 與 `test/` 只在主版。

## 怎麼讀

- 每個規範夾先讀 `readme.md`。它最多 4 KB，最後是 `## 夾裡有什麼`（一檔一列，一句話），或一行指到 `index.md`。小的規範整份就在 `readme.md`。`main/` 沒有 readme：它的檔列在上一層。
- 其他檔最多 8 KB，任何一檔都能整份讀。
- 夾裡固定幾種檔。`main.md` 或 `main/` 是主線，先讀。`<字>.md` 是一條支線，用到才讀。`<名>-detail.md`（太長時切成 `<名>-detail-<字>.md`）、`main/detail.md` 或檔尾的 `## 細項` 補一條到能照著做：格式、旗標、返回碼、出錯時。`impl.md` 放我們的實作選的，規範不要求。
- 領域名就是夾名：`eca` 就是 `agent/eca/` 那個夾。幾個夾同名時，從頂上寫路徑：`kernel` 是 `proc/kernel/`、`llm/kernel/` 或 `agent/eca/kernel/`。
- 標題就是一條的名字。動作字多半就是標題：`say`、`ask`、`timer add`、`exec`、`ctl stop`。一份規範裡，條的標題不重名。
- 同一個標題在一份規範裡最多出現在三個檔：主線或支線裡是規則，細項裡同名的是補充，`impl.md` 裡是我們的選擇。在那份規範的夾裡搜一次標題，三處都到。
- `aos規範/<路徑> 的「<標題>」` 是這棵樹裡 `<路徑>` 那個夾的那個標題。連結只連上一層與下一層，所以一層一層往下走。
- 規範的先後照下面那張表：base、proc、llm、webchat、agent、other，最後 impl。後面的用前面的詞：讀到沒解釋的詞，往前面找，最常在 base。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| [spec/](spec/readme.md) | 這夾裡的規範怎麼分、怎麼擺、怎麼寫：四塊與先後順序、檔名與大小、用字與版面 |
| [base/](base/readme.md) | 基礎通用規範；底下的子領域依序是 req、ext、home |
| [proc/](proc/readme.md) | proc 規範：跑著的東西共通要答的呼叫；底下的子領域依序是 hook、kernel、ns |
| [llm/](llm/readme.md) | llm 介面：叫一個 llm 時 argv、stdin、stdout、返回碼怎麼寫；支線有給圖、生圖、tooldef，子領域是 llm kernel |
| [webchat/](webchat/readme.md) | webchat 介面：把一個網頁聊天頁面包成一隻可以叫的 proc；`send` 送一句等它答完、對話、排隊與上限、去留；支線有必備與可有可無、hook |
| [agent/](agent/readme.md) | agent 規範：一隻跑著的 agent 怎麼對話、控制、問模型、用工具、掛 hook、停了再起；底下有它的擴充與 timer、mail |
| [other/](other/readme.md) | 不屬於上面任何一個領域的規範：peer，一個代表另一台機器的港口，在兩台機器的樹之間運信 |
| [impl/](impl/readme.md) | 實作規範：實作 aos 的程式碼怎麼擺、多大、怎麼取名、怎麼檢查；各語言共通的規矩，底下有 py、cpp；底下的 std 放我們的標準實作怎麼選 |
| `.gen` | 工具產頁的紀錄：一頁一列，從主版哪個檔、哪一版（blob、commit）、哪天產的；工具寫，不手改 |
