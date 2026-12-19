這份是 fable 第二輪：照他 12-19 中午的回應（he-1219）往下想七件事，只攤做法與選項，不裁。

# think-1219／fable（二）

讀了 he-1219、astra 第一份，補讀 base 的 main-metatable、main-detail、cmd/main。沒跑東西。

## 結論先講

1. **覆寫不用新語法**：鍵的第一個字本來就是操作名，`exec` 只是七個裡的一個，補上 `read`、`write`、`ls` 等六個就是了。C++ 的 `operator[]` 在 .h 裡也只是名字保留的普通函數。
2. **plan9 沒有「宣告覆寫」**：它的慣例按檔名（`ctl`、`clone`、`data`），說明在 man。aos 的 `req` 就是 ctl 那一型，所以特殊的檔是以「慣例」進鍵，跟「檔不進 .decl」不衝突。
3. **portable＝Rust 的 `Copy`**：`cp -a` 過去就能用；做不到的自己給複製的函數（`Clone`、C++ copy constructor）。他問的「是不是一支 exec」是第二種。
4. **連結器已經有**：`aos decl --check`。include 之後多查一件：併進來的鍵 X 真的有。
5. **版本**：主版號放進介面的位址；一次呼叫裡沒地方帶版本，同一個字要改意思就換新字（`dup`、`dup2`、`dup3`）。

## 一、指示詞

- 樣子：節點 `{"$lua": "return …"}` 換成那支程式印的 JSON。指示詞＝展開時叫的工具，stdin 進 JSON、stdout 出 JSON。`$include` 是第一個（只讀檔、不跑程式），`$lua` 是第二個，就像 req 是第一個自定義慣例。
- 它自己的宣告，一條 `exec` 就夠：

```json
{"decl": 1, "calls": {"exec": {
  "help": "run the text as lua, print the JSON it returns",
  "stdin": {"type": "json"}, "stdout": {"type": "json"},
  "changes": false}}}
```

- 怎麼找：甲、固定一處（`$AOS_HOME/directive/lua`，像 `/usr/include`）；乙、檔頭寫 `"directives": {"lua": "<位址>"}`，讀的人先看這張表就知道會跑誰。
- 不認得的指示詞不能照「不認得的鍵不看」，會默默少幾條。C 也分兩種：不認得的 `#pragma` 略過，找不到的 `#include` 是錯。
- 何時跑，C 兩種都有：`config.h.in` 經 configure 變 `config.h`（裝時跑一次）；`#ifdef` 是每個讀的人自己跑。本體起來時、安裝時已經用程式寫 `.decl`，第一種等於在做了；指示詞用得上的是手寫的 .decl 與介面檔。

## 二、介面是位址，不必是夾

介面＝一個 .decl 格式的 JSON 物件，放哪都行：一個檔，或 `iface.json#/timer`。會變的：

- base 現在寫「物件是檔或夾」。`#/…` 要算物件，七個操作都要有意思（read 取值、write 設值、ls 列鍵）。這就是 lua 的 table，也是 **walk 的第一個覆寫**；但檔沒有 metatable，得由 base 內建，或由掛載把 json 攤成樹。
- `#` 是合法檔名字元：先當真檔名找，找不到才切。
- json 裡的物件沒有自己的權限、mtime，連結指不到，`cat` 讀不到；只有懂 aos 的程式看得見。

## 三、include 與連結器

- `"$include": ["$AOS_HOME/iface/agent.json#/timer/1"]`：把那份的 `calls` 併進來，只是宣告。自己再寫同一鍵＝C 的重複宣告：相容（多寫 `cost`、`example`）可以；`args` 不同就是 conflicting types，檢查時報。現行「同鍵就當沒宣告」要為這個讓一步。
- 介面 include 介面＝介面的繼承；同一位址只算一次（include guard）。
- 連結器查：`req` 的鍵，X 的 `help` 有（X 要跑著，像動態連結）；`exec` 與操作的鍵，那支 metatable 在、可執行（不用跑）。沒查的叫到時退 2，就是 lazy binding。
- C 的另一半：**連結器查的是用的人引用的符號**，.h 有、.a 沒有，沒人用就不報。對應：用的人（藍圖、工具）列「我要 X 有哪幾鍵」，用前查。兩邊可並存。

## 四、鍵與覆寫

```json
"calls": {
  "ls": {"help": "procs running now, not the files here"},
  "write": {"help": "one command a line: stop | wake",
            "stdin": {"type": "text"}, "changes": true},
  "remove <name>": {"help": "kills that proc"},
  "exec say": {}, "req say": {}
}
```

- 有這鍵＝X 覆寫了這個操作（有那支 metatable）；沒寫＝預設，或沒說。舊讀法是「非 exec、req 開頭的不看」，加了不破壞。
- 「exec 就是 aos inst 那套」我讀成：argv 加 stdin，即現有的 `exec <字>` 與 `args`，不用動。讀錯請說。
- 前例都是「保留的名字＝哪個操作」：FUSE 的 `fuse_operations`、Linux 的 `file_operations` 是一個函數指標的 struct，空的＝不支援；lua 是 `__index`、`__newindex`、`__call`，`rawget` 繞過。
- walk：base 現在寫「walk 歸使用者」，不能覆寫。別人取的名字，鍵裡的 `<name>` 已寫得出；要不要第八個操作，看「二」。

## 五、portable

覆寫分兩層：

- **metatable 層**：`cp` 不走它，抄到真的檔，覆寫的程式一起抄走；程式在 X 裡或寫 `$AOS_HOME/…` 就不妨礙搬。反過來用 `aos read` 再 `aos write` 抄，抄到的是「看起來的樣子」，而 metatable 用叫的人的 env（`AOS_MTPP`），兩個人抄出來可以不同。所以 **cp 要定成不經覆寫的那種**。
- **檔案系統層**（掛載、p9ft）：`cp` 繞不過，抄到死的快照；合成的樹可能列不完或繞圈。

read 再 write 抄得成的前提：像普通變數，寫進去的讀得回來、寫沒別的效果。ctl 型不是（把讀到的狀態寫回去＝下指令）。不是位元組的也抄不了：sock、FIFO、跑著的行程、外面指進來的（kernel 名單、別人信裡的地址）、寫死的自己的絕對路徑。現成例子：`.git` 抄得走；python venv 抄不走（shebang 是絕對路徑）；git worktree 要 `git worktree move`。

怎麼「符合」：

| | 像 | 做法 |
|---|---|---|
| 甲 標記 | Rust `Copy` | 宣稱「停著時 `cp -a` 就行」，沒有可叫的。多半推得出來：沒 sock、連結都在裡面、底下每個也是 |
| 乙 函數 | `Clone`、`pg_dump` | 宣告一條 `exec` 複製／搬走，搬的人一律叫它 |
| 丙 預設＋覆寫 | C++ copy constructor | 沒宣告就 `cp`，宣告了用它的 |

`aos mv` 已有丙的影子：跨夾時兩邊的夾有 remove／create／wstat 的 metatable 就拒絕、不代做。外面指進來的那一半 X 宣稱不了，是搬的人的事；astra 提的「抄完又有人投進舊夾」也屬這一半。

## 六、版本

- **主版號進位址**（`timer.1.json` 或 `#/timer/1`）：同一主版號只加不改，不相容就開新的、舊的並排留著。現在全是 0＝不保證，不違反「轉正前不編號」。
- **符號版本照搬不了**：glibc 讓 `memcpy@2.2.5` 與 `@2.14` 同名並存，靠連結時記下版本；aos 的請求只帶 argv 與 stdin。

## 只說一次的風險

指示詞若留在 .decl 由讀的人跑：agent 的 `aos_decl` 工具、`aos call` 選邊都讀宣告；誰往 `X/.decl/` 放一個帶 `$lua` 的檔，之後每個讀 X 的人都用自己的身分跑它。現在同帳號沒差，分帳號之後就有差。

## 留給他的

1. **指示詞何時展開**：甲 來源與成品分開（`.decl.in`→`.decl`）｜乙 留在 .decl，讀的人跑｜丙 留著但預設不跑，`--expand` 才跑。
2. **json 內尋址做到哪**：甲 只當 include 的位址，base 不動｜乙 進 base，七個操作都通｜丙 交給掛載攤成樹。
3. **include 了沒做**：甲 檢查就錯（像純虛）｜乙 照 C，叫到才錯｜丙 介面裡可標選配（weak symbol）。
4. **portable 怎麼符合**：甲｜乙｜丙（上表）。
5. **同一個字改意思**：甲 換新字｜乙 字裡帶版本（`add@2`）｜丙 開新主版號整份換（同一個 X 就不能兩版都答）。
6. **`.iface` 退到哪**：甲 只退用程式判的那幾條，「比佈局」留（檔的形狀只剩這裡能寫）｜乙 `base/iface` 整個退。
