這份是把 proto9/spec-new 翻成英文時用的詞彙表：中文詞對到哪個英文、引用怎麼寫、條標題對照（翻 base/、proc/ 的 agent 照這份用詞）。

# spec-en 詞彙表

依據：使用者 12-16「直接寫成英文版吧。中文版另外放spec-zh」。英文版 `proto9/spec-new` 是主版，`proto9/spec-zh` 是中文版。

## 總規則

- 用短、平常的英文字。同一個中文詞全篇只用一個英文詞，不換同義字。
- 識別字照原樣：檔名、路徑、指令、旗標、鍵名、環境變數（`AOS_HOME`）、操作名（stat、read、exec…）、`proc`、`target`、`kernel`、`agent`、`metatable`、`aoslua`、`.aosm`。
- 標題要翻，翻好的標題就是鍵：細項裡同名的鍵、別的檔提到它，都用下面「條標題對照」那一欄一字不差的英文。新翻一個被引用的標題，先查表；表裡沒有的，加進表再用。
- 英文標題用 sentence case（只有第一個字大寫，識別字照原樣），不放雙引號（引用時要用雙引號包它）。
- 中文的「」在英文裡寫成雙引號 "…"；全形標點（，。：；（）／）換成半形。

## 引用怎麼寫

| 中文 | 英文 | 說明 |
|---|---|---|
| `aos規範/<路徑>` | `aos-spec/<path>` | 例 `aos-spec/base/req`、`aos-spec/proc/kernel` |
| 見 aos規範/base 的「exec」 | see "exec" in aos-spec/base | 標題在前、規範在後 |
| 見「返回碼與框」（同一份） | see "Exit codes and frames" | |
| 見 [structure.md](structure.md) 的「大題」 | see "Topics" in [structure.md](structure.md) | 同夾的檔照樣上連結 |
| 見支線 [log.md](log.md) 的「log 是可選的」 | see "log is optional" in the branch [log.md](log.md) | |
| 見主線「A」的「B」 | see "B" under "A" in the main block | 子標題在前 |
| 照「A」「B」 | per "A" and "B" | 兩個以上用 and 接 |
| X、Y 見 aos規範/base/req（用到的詞那段） | X and Y: see aos-spec/base/req. | |
| 下面的 X 是… | Below, X is … | |
| 各規範寫 `X a b c` | a spec writes `X a b c` | |

## 寫規範的詞（spec/ 用的）

| 中文 | 英文 | 說明 |
|---|---|---|
| 規範 | spec | 複數 specs；「一份規範」a spec |
| 塊（四塊） | block（the four blocks） | |
| 簡介 | intro | 標題不用，是 `#` 下面那段 |
| 主線 | main | 塊名；標題 `## Main`；「主線的條」rules in main |
| 支線 | branch | 標題 `## Branches`；「一條支線」a branch |
| 細項 | details | 標題 `## Details`；檔 `<name>-detail.md` 不變 |
| 由來 | why | 標題 `## Why` |
| 用到的詞 | terms used | 一段，不是標題 |
| 大題 | topic | 一組功能的名字，`##` |
| 用法一覽 | usage summary | 檔 `usage.md` |
| 夾裡有什麼 | contents | 標題 `## Contents` |
| 條（一條、條文） | rule | 不用 clause |
| 鍵（細項的鍵） | key | |
| 標題 | heading | |
| 子標題 | subheading | |
| 小題 | subtopic | |
| 從屬的條 | dependent rule | 「所屬那條」the rule it belongs to |
| 入口 | entry（entry file） | readme.md |
| 會跑的 | runnables | `.exec`、`.iface`、`.aosm` |
| 檢查器 | checker | |
| 實作 | implementation | 「基礎實作」base implementation |
| 概念 | concept | |
| 三位一體 | three-in-one | |
| 指路 | point to（pointing only） | `.aosm` 只指路：only points |
| 先後順序 | order | 「排在前面」comes earlier |
| 提到 | mention | |
| 出處 | source | |
| 過程標記（擬、待審） | process marks（draft, pending review） | |
| 一份規範（所有檔合起來） | one spec (all its files together) | |
| 往回併 | merge back | |
| 拆、切 | split | |

## 規範裡的詞（base/、proc/ 用的）

| 中文 | 英文 | 說明 |
|---|---|---|
| 領域 | domain | 領域名 domain name |
| 子領域 | subdomain | |
| 上層領域 | parent domain | |
| 平級的領域 | sibling domains | |
| 面向 | aspect | |
| 具備（某領域） | have (a domain) | 「物件具備領域」Objects have domains |
| 物件 | object | |
| 介面 | interface | |
| 資料夾、夾 | folder | 不用 directory；「子夾」subfolder |
| 檔、檔案 | file | |
| 子項 | child item | |
| unix 路徑 | unix path | |
| 保留字 | reserved name | |
| 基礎操作 | base operation | 「七個基礎操作」the seven base operations |
| 預設的做法 | default behavior | |
| 前綴 | prefix | |
| 操作字 | operation word | |
| 防遞迴 | recursion guard | |
| 登記 | record | 「清單是登記」The list is a record |
| 請求 | request | |
| 發請求 | send a request | |
| 收請求 | accept requests | 「收請求的那一方」the accepting side |
| 發起端 | caller | |
| 呼叫 | call | |
| 根基 | endpoint | 請求的入口物件；不用 root（會跟 `run/root`、檔案系統根混）、不用 base（跟 base 規範混） |
| 回覆 | reply | |
| 返回碼 | exit code | |
| 框 | frame | 框頭 frame header |
| 收尾（`x <N>` 那框） | end frame | 動詞「送完收尾」send the end frame |
| 連不上 | cannot connect | |
| 包好（頂層建議包好） | wrap | |
| 附的程式是包裝 | the bundled program is a wrapper | |
| 起它的那一方 | the starter | proc 是別人起的時，起它的那一方 |
| 帶它的那一方 | the carrier | spec-new 目前沒出現，先定好備用 |
| 起、起來 | start | 「再起」start again；「重起」restart |
| 停、停下來 | stop | |
| 收掉（強制） | kill | |
| 收拾 | cleanup / clean up | |
| 本體 | instance | 「執行期本體」runtime instance；「跑起來的本體」the running instance |
| 原始碼夾 | source folder | |
| 原始碼、原始定義 | source, source definition | |
| 一級、每一級 | level, each level | 「這一級」this level |
| 帶（領域、擴充） | carry | 「帶了哪些」what it carries |
| 帶上（ext add） | attach | 「當場帶上」attach now |
| 拿掉（ext rm） | detach | 只在 ext 的帶上／拿掉；其他地方的拿掉用 remove |
| 拿掉（一般） | remove | |
| 擴充 | extension | |
| 清單 | list | |
| 名單 | registry list | kernel 記的 proc 名單 |
| 行程 | process | |
| 跑著的東西 | running thing | |
| 跑（exec） | run | |
| 狀態 | state | |
| 事件 | event | |
| 掛上（hook） | register | 「掛 hook 的那一隻」the one that holds the hooks |
| 只通知的／擋得下的（hook） | notify-only / blocking | |
| 叫不起來 | cannot be called | |
| 特殊模式 | special mode | |
| 代發（請求） | send on behalf | |
| 轉派 | dispatch | |
| 只解釋不執行 | explain only | |
| 頂層 | top level | |
| 安裝佈局 | install layout | |
| 換版 | switch versions | |
| 改名 | rename | |
| 上限 | limit | |
| 旗標 | flag | |
| 出錯時 | on error | |
| 參數、修正 | arguments, modifiers | |
| 唯讀 | read-only | |
| 絕對路徑 | absolute path | |
| 遙控器 | handle | 中文規則「handle 寫遙控器」在英文就是 handle |
| 編譯、重新編譯 | compile, recompile | |
| 靜態連結、動態連結 | static linking, dynamic linking | |

## 條標題對照

被別的地方引用的標題（有幾處引用就是幾）與 spec/ 三份的標題。英文欄就是鍵，引用時一字不差。識別字標題（`exec`、`state`、`ls -l`、`aos exec`、`AOS_HOME`、`AOS_KERNEL`、`exec --log`…）照原樣不翻，沒列進表。

### spec/

| 中文 | 英文 |
|---|---|
| spec：規範怎麼分、怎麼擺、怎麼寫 | spec: how specs are split, laid out, and written |
| structure：規範怎麼擺 | structure: how specs are laid out |
| writing：規範怎麼寫 | writing: how specs are written |
| 怎麼分 | How to split |
| 一份規範固定四塊 | A spec has four blocks |
| 子領域不算支線 | Subdomains are not branches |
| 先後順序 | Order |
| 規範之間 | Between specs |
| 一份規範裡 | Inside one spec |
| 什麼算提到 | What counts as a mention |
| 領域自己的分法 | A domain's own split |
| 夾裡有什麼 | Contents |
| 支線與細項放哪 | Where branches and details go |
| 檔名與大小 | File names and sizes |
| 檔名 | File names |
| 大小 | Sizes |
| 什麼時候變成夾 | When it becomes a folder |
| readme.md 與 index.md | readme.md and index.md |
| 會跑的 | Runnable files |
| 標題 | Headings |
| 大題 | Topics |
| 用字 | Wording |
| 不放的 | What to leave out |
| 版面 | Layout |
| 連結 | Links |
| 用詞 | Word choice |
| 由來 | Why |
| 主線／支線／細項 | Main / Branches / Details |

### base/、proc/ 被引用的

| 中文 | 英文 | 引用數 |
|---|---|---|
| 檔名與找法 | File names and lookup | 13 |
| 返回碼與框 | Exit codes and frames | 9 |
| 發請求的兩種方式 | Two ways to send a request | 8 |
| kernel 停時與再起時 | When the kernel stops and starts again | 7 |
| 防遞迴 | Recursion guard | 5 |
| 誰開檔 | Who opens the file | 5 |
| metatable 程式誰跑 | Who runs the metatable program | 5 |
| .aosm 的 "meta" | The meta key in .aosm | 5 |
| 絕對路徑怎麼認 | How absolute paths are recognized | 4 |
| 比佈局 | Comparing layouts | 4（iface 的「五、比佈局」，引用時不帶序號） |
| 本體裡的清單 | The list in the instance | 4 |
| 找與跑 | Find and run | 4 |
| 預設的做法 | Default behavior | 3 |
| 根基的頂層建議包好 | Wrap the endpoint's top level | 3 |
| 找檔 | Finding the file | 3 |
| 名單與狀態存在哪 | Where the list and state are stored | 3 |
| 參數怎麼分 | How arguments are split | 3 |
| 停之前先回完手上的呼叫 | Answer pending calls before stopping | 3 |
| kill 先讓它自己停 | kill lets it stop itself first | 3 |
| kernel 自己沒來得及收就死了 | The kernel dies before cleaning up | 3 |
| kernel 底下的 kernel | A kernel under a kernel | 3 |
| 進出特殊模式 | Entering and leaving special mode | 2 |
| 起它的那一方 | The starter | 2 |
| 自己印的字與返回碼 | Its own output and exit code | 2 |
| 格式 | Format | 2 |
| 收請求的形狀 | Shapes that accept requests | 2 |
| 帶法 | How to carry it | 2 |
| 回覆不完整 | Incomplete reply | 2 |
| 原始碼夾裡怎麼寫 | What to write in the source folder | 2 |
| 內容從哪來 | Where the content comes from | 2 |
| 介面 | Interface | 2 |
| 領域的 meta | A domain's meta | 1 |
| 金鑰與機器的設定不放 | No keys or machine settings | 1 |
| 讀法 | How to read it | 1 |
| 請求過去的只有 argv 與 stdin | Only argv and stdin go with a request | 1 |
| 請求是什麼 | What a request is | 1 |
| 算數的條件 | What counts | 1 |
| 第一行怎麼寫 | The first line | 1 |
| 程式不往裡寫 | Programs do not write into it | 1 |
| 當場拿掉：rm | Remove now: rm | 1 |
| 當場帶上：add | Add now: add | 1 |
| 物件具備領域 | Objects have domains | 1 |
| 領域是什麼 | What a domain is | 0 |
| 照操作字解釋 | Explain by operation word | 1 |
| 清單是登記 | The list is a record | 1 |
| 沒有 metatable 時 | Without a metatable | 1 |
| 每隻 proc 的狀態 | Each proc's state | 1 |
| 每一級各管自己底下的 | Each level manages its own | 1 |
| 有 sock 的 proc 也收 state 與 log | A proc with a sock also accepts state and log | 1 |
| 收拾 | Cleanup | 1 |
| 擋得下的 | Blocking hooks | 1 |
| 拿掉 | Remove | 1 |
| 成敗 | Success and failure | 1 |
| 在哪收請求由各領域寫 | Each domain says where it accepts requests | 1 |
| 在哪收請求 | Where it accepts requests | 1 |
| 名單存檔的開關 | Switch for saving the registry list | 1 |
| 另一種寫法 | Alternative spelling | 1 |
| 停了之後留著 | Kept after stopping | 1 |
| 不認得的呼叫 | Unknown calls | 1 |
| 不替人挑邊 | No falling back between run and request | 1 |
| 上限 | Limits | 1 |
| 七個以外不算操作 | Nothing else is an operation | 1 |
| target 一起來就結束 | target exits right after start | 1 |
| proc 結束時收拾 | Cleanup when a proc ends | 1 |
| metatable 不是鎖 | A metatable is not a lock | 1 |
| ls 分頁與 -j | ls paging and -j | 1 |
| ls -l 裡 add 進來的 | Added procs in ls -l | 1 |
| log 是可選的 | log is optional | 1 |
| add 進來的本體是連結 | An added instance is a link | 1 |
| add 進來的不收拾 | Added procs are not cleaned up | 1 |
| add 與 rm | add and rm | 1 |

### base/ 全部標題（base 譯者定，12-16）

base/ 每個標題的英文（含沒被引用的），引用時一字不差。上表已有的照上表。

| 檔 | 中文 | 英文 |
|---|---|---|
| base/main | 物件與領域（大題） | Objects and domains |
| base/main | 檔案系統與物件 | The file system and objects |
| base/main | 領域是什麼 | What a domain is |
| base/main | 物件具備領域 | Objects have domains |
| base/main | 介面 | Interface |
| base/main | .aosm 與 meta（大題） | .aosm and meta |
| base/main | .aosm 是保留字 | .aosm is the reserved name |
| base/main | 跑一個資料夾 | Running a folder |
| base/main | 先讀 .aosm | Read .aosm first |
| base/main | 領域的 meta | A domain's meta |
| base/main | .aosm 的 "meta" | The meta key in .aosm |
| base/main | 基礎操作（大題） | Base operations |
| base/main | aoslua | aoslua |
| base/main | 七個基礎操作 | The seven base operations |
| base/main | 七個以外不算操作 | Nothing else is an operation |
| base/main | metatable 與 exec（大題） | metatable and exec |
| base/main | metatable | metatable |
| base/main | 預設的做法 | Default behavior |
| base/main | 檔名與找法 | File names and lookup |
| base/main | metatable 程式誰跑 | Who runs the metatable program |
| base/main | 防遞迴 | Recursion guard |
| base/main | 看的操作要輕 | Looking operations stay light |
| base/main | metatable 不是鎖 | A metatable is not a lock |
| base/main | exec | exec |
| base/main | 裝好的 aos 在哪（大題） | Where the installed aos is |
| base/main | AOS_HOME | AOS_HOME |
| base/main-detail | meta 的 "mapping" | The mapping key in meta |
| base/main-detail | AOS_MTPP | AOS_MTPP |
| base/main-detail | 算數的條件 | What counts |
| base/cmd | 子指令與印的字（大題） | Subcommands and output |
| base/cmd | 子指令 | Subcommands |
| base/cmd | 自己印的字與返回碼 | Its own output and exit code |
| base/cmd | 參數怎麼分 | How arguments are split |
| base/cmd | 照七個基礎操作轉派（大題） | Dispatch by the seven base operations |
| base/cmd | 找與跑 | Find and run |
| base/cmd | metatable 拿到的 argv | The argv a metatable gets |
| base/cmd | 沒有 metatable 時 | Without a metatable |
| base/cmd | 一次給好幾個路徑 | Several paths at once |
| base/cmd | aos mv / aos exec / aos req / aos which | 照原樣 |
| base/cmd | 代發請求（大題） | Send requests on behalf of the user |
| base/cmd | 找收請求的地方 | Find where requests are accepted |
| base/cmd | 送與收 | Send and receive |
| base/cmd | aos req 失敗時 | When aos req fails |
| base/cmd | 不改成跑 | No switching to run |
| base/cmd | 只解釋不執行（大題） | Explain only |
| base/cmd | 照操作字解釋 | Explain by operation word |
| base/cmd | -a：列出找過的位置 | -a: list the places tried |
| base/cmd | --any：這一夾有沒有 | --any: does this folder have one |
| base/cmd-shell | 進出特殊模式 | Entering and leaving special mode |
| base/cmd-shell | 特殊模式讀的設定 | Settings read in special mode |
| base/cmd-shell | 目標與提示字 | Target and prompt |
| base/cmd-shell | 蓋掉的字 | Overridden words |
| base/cmd-shell | 不轉送、不補 sock 的字 | No forwarding, no completion for sock |
| base/iface | 一、可執行檔 | (1) Executable file |
| base/iface | 二、可讀的檔 | (2) Readable file |
| base/iface | 三、可寫的檔 | (3) Writable file |
| base/iface | 四、有入口的資料夾 | (4) Folder with an entry |
| base/iface | 五、比佈局 | (5) Comparing layouts |
| base/iface | 怎麼指到 meta | How to point to the meta |
| base/iface | layout 的鍵 | The keys of layout |
| base/iface | 判的順序 | Order of checks |
| base/iface | 不合與寫錯 | Mismatches and interface errors |
| base/req | 請求是什麼 | What a request is |
| base/req | 發請求的兩種方式 | Two ways to send a request |
| base/req | sock | sock |
| base/req | 讀寫分開 | Separate write and read |
| base/req | 另一種寫法 | Alternative spelling |
| base/req | 兩種都有時 | When both exist |
| base/req | 收拾 | Cleanup |
| base/req | 連不上 | Cannot connect |
| base/req | 在哪收請求由各領域寫 | Each domain says where it accepts requests |
| base/req | 返回碼與框 | Exit codes and frames |
| base/req | 發起端怎麼收 | How the caller receives |
| base/req | 回覆不完整 | Incomplete reply |
| base/req | .in／.out 的框 | Frames over .in and .out |
| base/req | 跑與讀檔沒有框 | Running and reading files have no frames |
| base/req | 請求過去的只有 argv 與 stdin | Only argv and stdin go with a request |
| base/req | 不替人挑邊 | No falling back between run and request |
| base/req | 附的程式是包裝 | The bundled program is a wrapper |
| base/req | 第一行怎麼寫 | The first line |
| base/req | 轉發 argv | Forwarding argv |
| base/req | 開好幾個 sock 的順序 | Order of opening several socks |
| base/req | 框頭的寫法 | How frame headers are written |
| base/req | 轉發回覆 | Forwarding replies |
| base/req | 被跑的程式裡面發請求 | Requests from inside a run program |
| base/req/callable | 收請求的形狀 | Shapes that accept requests |
| base/req/callable | callable 也認收請求 | callable also counts shapes that accept requests |
| base/req/top | 根基的頂層建議包好 | Wrap the endpoint's top level |
| base/ext | 每一級各管自己底下的 | Each level manages its own |
| base/ext | 列出：ls | List: ls |
| base/ext | 當場帶上：add | Add now: add |
| base/ext | 當場拿掉：rm | Remove now: rm |
| base/ext | 原始碼夾裡怎麼寫 | What to write in the source folder |
| base/ext | 本體裡的清單 | The list in the instance |
| base/ext | 清單是登記 | The list is a record |
| base/ext/as | （檔標題）as | as |
| base/ext/as | 能被帶上的領域要寫自己被帶上時怎樣 | A domain that can be added says what happens when it is added |
| base/ext/as | 被帶上時最少寫四件 | At least four things about being added |
| base/ext/as | 寫在那個領域裡就算那一級寫了 | Written in that domain counts as written by that level |
| base/hook | hook 與事件（大題） | Hooks and events |
| base/hook | hook 是什麼 | What a hook is |
| base/hook | 哪個領域採用 | Which domain uses it |
| base/hook | 一個物件同時是 agent 和 llm kernel | One object that is both agent and llm kernel |
| base/hook | 事件 | Events |
| base/hook | 掛上、拿掉、列出（大題） | Register, remove, list |
| base/hook | 掛上：add | Register: add |
| base/hook | 拿掉：rm | Remove: rm |
| base/hook | 列出一個事件的 hook | List the hooks of one event |
| base/hook | 列出有哪些事件 | List the events |
| base/hook | 只通知與擋下（大題） | Notify and block |
| base/hook | 只通知的 | Notify-only hooks |
| base/hook | 擋得下的 | Blocking hooks |
| base/hook | 同一個事件上好幾支擋得下的 | Several blocking hooks on one event |
| base/hook | 被擋下時的理由 | The reason for a block |
| base/hook | hook 叫不起來 | A hook cannot be called |
| base/home | 各夾放什麼（大題） | What each folder holds |
| base/home | bin/、lib/、src/、tool/、iface/、doc/ | 照原樣 |
| base/home | bin/ 只放指令 | bin/ holds only commands |
| base/home | kernel 是指令 | kernel is a command |
| base/home | 工具包叫 tool | The toolkit is called tool |
| base/home | 照名字找節點介面的定義 | Finding node interface definitions by name |
| base/home | 不放進去的（大題） | What stays out |
| base/home | 執行中的東西不放 | No running things |
| base/home | 程式不往裡寫 | Programs do not write into it |
| base/home | 金鑰與機器的設定不放 | No keys or machine settings |
| base/home | 安裝與換版（大題） | Install and switch versions |
| base/home | 安裝 | Install |
| base/home | 指進來的路徑算介面 | Paths pointing in are an interface |

### proc/ 全部標題（proc 譯者定，12-16）

proc/ 每個標題的英文（含沒被引用的），引用時一字不差。上表已有的照上表；「起它的那一方」照下面 sol 審後的改法，標題是 What starts it。

| 檔 | 中文 | 英文 |
|---|---|---|
| proc/main | 起與停（大題） | Start and stop |
| proc/main | 起它的那一方 | What starts it |
| proc/main | ctl stop / state / src | 照原樣 |
| proc/main | 停之前先回完手上的呼叫 | Answer pending calls before stopping |
| proc/main | 狀態與原始碼（大題） | State and source |
| proc/main | 有 sock 的 proc 也收 state 與 log | A proc with a sock also accepts state and log |
| proc/main | 共通的規矩（大題） | Common rules |
| proc/main | 不認得的呼叫 | Unknown calls |
| proc/main | ctl 與 state 歸 proc | ctl and state belong to proc |
| proc/main | 絕對路徑怎麼認 | How absolute paths are recognized |
| proc/main | 少寫，也不要一直長 | Write little, and nothing that grows forever |
| proc/pause | ctl pause、ctl resume | ctl pause, ctl resume |
| proc/cwd | cwd 與 cwd set | cwd and cwd set |
| proc/log | 有沒有與找哪個檔（大題） | Whether it exists and which file |
| proc/log | log 是可選的 | log is optional |
| proc/log | 找檔 | Finding the file |
| proc/log | 誰往裡面寫（大題） | Who writes into it |
| proc/log | 內容從哪來 | Where the content comes from |
| proc/log | 誰開檔 | Who opens the file |
| proc/log | 上限 | Limits |
| proc/log | 寫什麼（大題） | What to write |
| proc/log | 格式 | Format |
| proc/log | 不放進 log 的 | What stays out of the log |
| proc/log | 怎麼讀（大題） | Reading |
| proc/log | 讀法 | How to read it |
| proc/log | 建議（大題） | Suggestions |
| proc/log | 子領域的 log | Logs of subdomains |
| proc/log | log 不當正本 | log is not the source of truth |
| proc/kernel/main | 收請求（大題） | Accepting requests |
| proc/kernel/main | 在哪收請求 | Where it accepts requests |
| proc/kernel/main | 成敗 | Success and failure |
| proc/kernel/main | exec 與 kill（大題） | exec and kill |
| proc/kernel/main | exec / AOS_KERNEL / kill / ls / procs | 照原樣 |
| proc/kernel/main | target 一起來就結束 | target exits right after start |
| proc/kernel/main | target 是 unix 路徑時只收絕對路徑 | Only absolute paths when target is a unix path |
| proc/kernel/main | kill 先讓它自己停 | kill lets it stop itself first |
| proc/kernel/main | 共通的規矩（大題） | Common rules |
| proc/kernel/main | 可以自己加參數 | Arguments may be added |
| proc/kernel/main | 指令不往 stderr 印 | Commands do not print to stderr |
| proc/kernel/main | 子指令不認得 | Unknown subcommands |
| proc/kernel/main | add、rm、ls、procs（大題） | add, rm, ls, procs |
| proc/kernel/main | add 與 rm | add and rm |
| proc/kernel/main | 本體放哪（大題） | Where instances live |
| proc/kernel/main | 本體在 X/kernel/procs | Instances are in X/kernel/procs |
| proc/kernel/main | add 進來的本體是連結 | An added instance is a link |
| proc/kernel/main | exec 起的本體就在這裡 | An exec-started instance lives here |
| proc/kernel/main | rm 不刪 exec 起的 | rm does not delete exec-started procs |
| proc/kernel/main-restart | 名單與狀態（大題） | Registry list and state |
| proc/kernel/main-restart | 停了之後留著 | Kept after stopping |
| proc/kernel/main-restart | 每隻 proc 的狀態 | Each proc's state |
| proc/kernel/main-restart | 名單與狀態存在哪 | Where the list and state are stored |
| proc/kernel/main-restart | ls -l / start | 照原樣 |
| proc/kernel/main-restart | ls -l 裡 add 進來的 | Added procs in ls -l |
| proc/kernel/main-restart | 再起（大題） | Starting again |
| proc/kernel/main-restart | sleep 與 wake | sleep and wake |
| proc/kernel/main-restart | start、sleep、wake 只管 exec 起的 | start, sleep, wake only for exec-started procs |
| proc/kernel/main-restart | kernel 停時與再起時 | When the kernel stops and starts again |
| proc/kernel/main-restart | 收拾（大題） | Cleanup |
| proc/kernel/main-restart | proc 結束時收拾 | Cleanup when a proc ends |
| proc/kernel/main-restart | add 進來的不收拾 | Added procs are not cleaned up |
| proc/kernel/main-restart | kernel 自己沒來得及收就死了 | The kernel dies before cleaning up |
| proc/kernel/main-restart | 多層 kernel（大題） | Nested kernels |
| proc/kernel/main-restart | kernel 底下的 kernel | A kernel under a kernel |
| proc/kernel/exec | （檔標題）exec 的旗標 | exec flags |
| proc/kernel/exec | exec --cwd / exec --name / exec --env | 照原樣 |
| proc/kernel/log | log 預設不寫 | No log by default |
| proc/kernel/log | exec --log | 照原樣 |
| proc/kernel/log | 起之前開檔 | Opening the file before start |
| proc/kernel/log | kernel 自己的 log | The kernel's own log |
| proc/kernel/rename | rename | 照原樣 |
| proc/kernel/registry | 名單存檔的開關 | Switch for saving the registry list |
| proc/kernel/ls | ls 分頁與 -j | ls paging and -j |
| proc/kernel/askernel | 帶法 | How to carry it |
| proc/kernel/askernel | 停與再起的順序多一步 | One more step when stopping and starting again |
| proc/kernel/askernel | 拿掉 | Remove |
| proc/kernel/askernel | 它起的 proc 一樣收拾 | Its procs are cleaned up the same way |

標題序號：中文的「一、二、」在英文寫成 `(1)`、`(2)` 放在標題最前面，例 `## (5) Comparing layouts`；引用時不帶。

### llm/ 全部標題（llm 譯者定，12-16）

llm/ 每個標題的英文，引用時一字不差。詞：叫的人 the caller、一則 message、給圖 images、流水帳 ledger、金鑰 key、用量 usage、叫法不對 the call is wrong、報的名字 given name。

| 檔 | 中文 | 英文 |
|---|---|---|
| llm/main | llm 是什麼 | What an llm is |
| llm/main | 叫的人 | The caller |
| llm/main | stdin / stdout | 照原樣 |
| llm/main | 返回碼 | Exit code |
| llm/main | stdin 可以多帶別的鍵 | stdin may carry other keys |
| llm/main | 回覆可以多帶別的鍵 | The reply may carry other keys |
| llm/media | （檔標題、支線名）給圖 | Images（檔標題 `llm: images`） |
| llm/media | 一則附的圖 | Images attached to a message |
| llm/media | media 不能不理 | media cannot be ignored |
| llm/media | 不准偷偷丟掉圖 | Do not drop images silently |
| llm/media | 圖怎麼交給模型 | How images are passed to the model |
| llm/kernel/main | 定位（大題） | Role |
| llm/kernel/main | llm kernel 是什麼 | What the llm kernel is |
| llm/kernel/main | L 是一隻 proc | L is a proc |
| llm/kernel/main | 在哪收請求 | Where it accepts requests |
| llm/kernel/main | llm status / llm models / preset / llm presets / llm queue | 照原樣 |
| llm/kernel/main | llm kernel 的 log | The llm kernel's log |
| llm/kernel/main | 模型名單與 preset（大題） | Model list and presets |
| llm/kernel/main | 模型名單 | Model list |
| llm/kernel/main | 模型名字 | Model names |
| llm/kernel/main | llm call（大題） | llm call |
| llm/kernel/main | llm call 問一次模型 | llm call asks the model once |
| llm/kernel/main | llm call 用哪個模型 | Which model llm call uses |
| llm/kernel/main | llm call 的旗標 | llm call flags |
| llm/kernel/main | llm call 的 --from | llm call --from |
| llm/kernel/main | llm call 帶的圖 | Images in llm call |
| llm/kernel/main | 排隊與停（大題） | Queue and stop |
| llm/kernel/main | 排隊 | Queue |
| llm/kernel/main | llm kernel 停時 | When the llm kernel stops |
| llm/kernel/main | 返回碼（大題） | Exit codes |
| llm/kernel/main | llm call 的返回碼 | llm call exit codes |
| llm/kernel/main | 非 0 時的 stdout | stdout on non-zero |
| llm/kernel/main | L 不自己重試 | L does not retry |
| llm/kernel/key | （檔標題）金鑰 | keys |
| llm/kernel/key | 金鑰只在 L 這邊 | Keys stay on L's side |
| llm/kernel/key | 金鑰不出現在哪 | Where keys never appear |
| llm/kernel/key | 金鑰遮掉 | Masking keys |
| llm/kernel/key | 金鑰給另一個 llm | Keys for another llm |
| llm/kernel/key | 金鑰只擋失手 | Keys only guard against mistakes |
| llm/kernel/tokens | （檔標題）用量 | usage |
| llm/kernel/tokens | 回覆帶的 usage | usage in the reply |
| llm/kernel/tokens | 流水帳 | Ledger |
| llm/kernel/tokens | llm tokens | 照原樣 |
| llm/kernel/tokens | 用量只記不擋 | Usage is recorded, not enforced |
| llm/kernel/hook | hook 掛在 L 的 llm 底下 | Hooks are under L's llm |
| llm/kernel/hook | before_call | 照原樣 |
| llm/kernel/hook | before_call 的事件 JSON | before_call event JSON |
| llm/kernel/hook | hook 只擋不改 | Hooks block but do not change |
| llm/kernel/hook | 被擋下 | Blocked |
| llm/kernel/hook | 用 hook 擋額度 | Blocking by quota with a hook |
| llm/kernel/hook | L 的 hook 叫不起來 | When L's hook cannot be called |

## Changes after sol's review (12-16)

sol (chatgpt-gpt-6.1-sol-high) reviewed the key terms; these override the table above:

| zh | was | now |
|---|---|---|
| 起它的那一方 | the starter | what starts it |
| 帶上／拿掉（ext） | attach / detach | add / remove |
| 會跑的 | runnables | runnable files |
| 過程標記 | process marks | status labels |
| 代發（請求） | send on behalf | send on behalf of |

Kept: 根基 → endpoint; 本體 → instance; 主線／支線／細項 → Main / Branches / Details; 由來 → Why; 用到的詞 → terms used; 大題 → topic. 帶它的那一方 stays unresolved (not used yet).

## agent/ headings and terms (agent mover, 12-16)

Every heading under agent/ (including its subdomains). Use exactly; references in "…" use the English column. Identifiers stay as-is (`say`, `ask`, `listen`, `chat`, `ctl cancel <id>`, `tools ls -j`, `llm_failed`, `cancelled`, `started`, `emit`, `--from`, `tokens`, `llm timeout`, `put`, `send`, `ls`, `status`, `mail_notify`, `new_mail`, `goal`, `goal set`, `goal remind`, `compact`, `tools call`, `timer add`, `timer proc`, `history`, `system`).

Terms: 一輪 round; 停著的輪 stopped round; 擱著 park (parked round); 沒問成 the llm call failed → heading "Failed llm call"; 收話 take in a message; 話 message; 回答 answer; 催 nudge; 提醒 reminder; 摘要 summary; 壓 compact; 信 letter; 信箱 mailbox; 投遞程式 delivery program; 寄件人 sender; 收件人 recipient; 號碼 number; 到點 due; 錯過 missed; 格子 schedule grid; 被切斷 cut off; 接著本體裡的東西 carry on from the instance; 用量 usage; 帳 ledger; 給圖 images; 附圖 attach images; 原始碼 source; 擴充 extension; 當擴充 as an extension; 語法糖 syntactic sugar.

| file | zh | en |
|---|---|---|
| main | 對話（大題） | Conversation |
| main | 一輪收幾句 | How many messages a round takes |
| main | ask 等太久 | ask waits too long |
| main | chat 結束時的返回碼 | Exit code when chat ends |
| main | chat 結束時 1 與 3 並存 | Both 1 and 3 when chat ends |
| main | 成敗（大題） | Success and failure |
| main | 成敗看返回碼 | Exit code tells success |
| main | 返回碼 3 只用在寫明的地方 | Exit code 3 only where stated |
| main-ctl | agent ctl（大題） / status（大題） / history 與 system（大題） | agent ctl / status / history and system |
| main-ctl | agent ctl 跟 proc 的 ctl 各管各的 | agent ctl and proc's ctl are separate |
| main-ctl | X ctl pause 不是 agent ctl pause | X ctl pause is not agent ctl pause |
| main-ctl | 被丟掉的話 | Cancelled messages |
| main-ctl | agent status | agent status |
| main-ctl | agent 的指令不往 stderr 印 | agent commands do not print to stderr |
| main-ctl | history 被改時 | When history is changed |
| main-llm | 模型（大題）/ 工具（大題）/ cwd（大題） | The model / Tools / cwd |
| main-llm | 呼叫 llm | Calling the llm |
| main-llm | 沒問成 | Failed llm call |
| main-llm | 沒問成時的 ask | ask on a failed llm call |
| main-llm | 沒問成時的 chat | chat on a failed llm call |
| main-llm | llm 回覆多帶的鍵 | Extra keys in the llm reply |
| main-llm | 不自動重試 | No automatic retry |
| main-llm | 叫工具 | Calling a tool |
| main-llm | agent 沒有自己的 cwd | agent has no cwd of its own |
| main-llm | agent 自身靠 AOS_AGENT_SELF | The agent itself is found by AOS_AGENT_SELF |
| main-restart | 停了再起（大題） | Starting again after a stop |
| main-restart | 接著本體裡的東西 | Carry on from the instance |
| main-restart | 話的 id 接著編 | Message ids keep counting |
| main-restart | 停時沒答完的話 | Messages unanswered at stop |
| main-restart | 停著的輪與答案也存 | Stopped rounds and answers are saved too |
| main-restart | 被切斷 | Cut off |
| main-restart | 起別的 proc | Starting other procs |
| main-restart | 被停時還在等的（大題） | Callers still waiting at stop |
| main-restart | 被停時的 listen / ask / chat | listen at stop / ask at stop / chat at stop |
| main-restart | 被停時 chat 結束的返回碼 | Exit code of chat ended at stop |
| hook | （檔）hook 與事件 | Hooks and events |
| hook | 掛 hook（大題）/ 事件（大題） | Registering hooks / Events |
| hook | hook 掛在 agent 底下 | Hooks are registered under agent |
| hook | 內建事件 | Built-in events |
| hook | before_ 保留給內建 | before_ is reserved for built-ins |
| hook | 被擋下時 | When blocked |
| hook | hook 叫不起來時放行 | A hook that cannot be called lets it pass |
| hook | emit 發的只通知 | Emitted events only notify |
| hook | emit 的名字不保留 | Emitted names are not reserved |
| hook | started 什麼時候發 / started 只通知 / started 收得到的 hook | When started fires / started only notifies / Hooks that receive started |
| hook-tool | before_tool 的 -b 能改參數 | A before_tool -b hook can change arguments |
| hook-tool | 改過的參數不再驗 | Changed arguments are not checked again |
| hook-tool | 好幾支 -b 一支接一支改 | Several -b hooks change in turn |
| hook-tool | 誰看到改過的參數 | Who sees the changed arguments |
| hook-tool | 只有 before_tool 看 stdout | Only before_tool reads stdout |
| hook-tool | before_tool 叫不起來時 | When before_tool cannot be called |
| hook-tool | 會跑指令的工具在 before_tool 擋 | Block command-running tools in before_tool |
| hook-tool | before_tool 與 tool 的事件 JSON | Event JSON of before_tool and tool |
| park | （檔）擱著與重跑 | Parking and rerunning |
| park | 呼叫 llm 時帶 round / 答完時帶 ids | round in the llm call / ids when answered |
| park | llm 回 3 時擱著 | Park when the llm returns 3 |
| park | 擱著的輪不併 | Parked rounds are not merged |
| park | 擱著時的 ask / chat | ask when parked / chat when parked |
| park | 擱著的輪也算停著 | Parked rounds count as stopped |
| park | 停了再起時擱著的 | Parked rounds after starting again |
| from | （檔）發話者 --from | Speaker --from |
| from | 沒寫就沒有 from / from 記在哪 | No --from, no from / Where from is recorded |
| tokens | （檔）用量 | Usage |
| tokens | agent 讀 usage / usage 多帶的五個鍵 / agent 記 last 與 total | agent reads usage / Five extra usage keys / agent keeps last and total |
| tokens | llm 事件 / 每一次的帳不記 | The llm event / No per-call ledger |
| image | （檔）給圖 | Images |
| image | 附圖 / 圖記在哪 / 抄的圖存在本體 | Attaching images / Where images are recorded / Copied images live in the instance |
| image | 那一則不在了圖就不留 | No entry, no image |
| image | history 碰到圖 / llm 不收圖時 | history with images / When the llm takes no images |
| timeout | （檔）llm 的上限 | The llm time limit |
| timeout | 上限從哪來 / 到了上限 / 再送時的提醒 | Where the limit comes from / When the limit is hit / Reminder when sent again |
| timeout | 別人問模型也用這個上限 | Others asking the model use the same limit |
| ext | （檔）接上 ext | Hooking up ext |
| ext | 兩級 ext / X 這一級能帶上、拿掉的 / agent 這一級的擴充 | Two levels of ext / What X's level can add and remove / Extensions at the agent level |
| source | （檔）原始碼 | Source |
| source | 起成一隻 / 原始碼不認得的呼叫 / 唯讀查預設 | Starting as an agent / Unknown calls to the source / Read-only defaults |
| source | 資料夾裡的擺法 / 原始碼沒有 cwd / 一次性的 agent ask / 原始碼帶哪些擴充 | Folder layout / The source has no cwd / One-shot agent ask / Which extensions the source carries |
| goal etc. | 當擴充（大題） | As an extension |
| goal etc. | 誰能帶 <名> / <名> 的帶上與拿掉 / <名> 的東西在哪 / X 停與再起時的 <名> | Who can add <name> / Adding and removing <name> / Where <name>'s things are / <name> when X stops and starts again |
| goal | goal 指令（大題）/ goal done 與 goal clear / 提醒怎麼數 / goal 的三個事件 | goal commands / goal done and goal clear / How reminders are counted / The three goal events |
| compact | 壓一次（大題）/ 事件與用量（大題） | Compacting once / Events and usage |
| compact | compact 先停 / 換掉哪一段 / 寫摘要 / 換成摘要 / compact 接著做 / compact 失敗 | compact pauses first / Which part is replaced / Writing the summary / Replacing with the summary / compact resumes / compact fails |
| compact | compact 的兩個事件 / 不做自動壓 / compact 的用量 | The two compact events / No automatic compacting / compact's usage |
| tools-call | tools call 的返回碼 / 返回碼 4 / 跟一輪各跑各的 / 取消 tools call / 誰能叫 tools call / 外面叫的事件與 id | Exit codes of tools call / Exit code 4 / Separate from rounds / Cancelling tools call / Who can call tools call / Events and ids of outside calls |
| llm-self | 叫 llm 時的 env / llm 發話時自己帶 from | env when calling the llm / The llm adds from itself |
| aos-mcp | 一支只替一隻 agent / 列工具 / 叫工具 / 同時叫好幾個 / 清單變了要通知 | One server per agent / Listing tools / Calling tools / Several calls at once / Notify when the list changes |
| timer | 跑在哪（大題）→ Where it runs; timer proc（條）→ The timer proc/ 接上 agent（大題）/ 子指令（大題）/ 到點、錯過、失敗（大題）/ log、agent 忙時、叫醒、誰能用（大題） | The timer proc / Hooking up to agent / Subcommands / Due, missed, failed / log, busy agent, waking, who can use it |
| timer | 在哪收 timer 的請求 / timer 算接著的設定 / agent 起停時的 timer / timer proc 當掉 / agent 沒了 | Where timer accepts requests / timer is carried on / timer when agent stops and starts / When the timer proc crashes / When the agent is gone |
| timer | timer rm 與 ls / 到點 / 錯過的 / 失敗 / timer 的 log / agent 忙時照叫 / 叫不醒自己 / 誰能用 timer | timer rm and ls / Due / Missed / Failure / timer's log / Calls go on when agent is busy / It cannot wake itself / Who can use timer |
| mail | 寄件人與收件人 / 信 / 投遞 / R 跑著與停著時 / 收 / 讀不懂的信直接刪 | Sender and recipient / Letters / Delivery / When R is running or stopped / Receiving / Unreadable letters are deleted |
| mail | 號碼 / send 的回信與 topic / send 的返回碼 / 讀完就沒 / show 與 rm | Numbers / Replies and topic in send / Exit code of send / Gone after reading / show and rm |
| mail | 事件、誰能用、log（大題）/ 接上 agent（大題） | Events, who can use it, log / Hooking up to agent |
| mail | 誰能用信箱 / mail 的 log / mail 的成敗 / 信箱主人的請求 / 投遞程式一直在 / 信箱算接著的設定 / 起來時收信 / 預設的通知 hook 放哪 / 停的時候先拿掉 sock | Who can use the mailbox / mail's log / mail's success and failure / Requests of the mailbox owner / The delivery program is always there / The mailbox is carried on / Taking in letters at start / Where the default notify hook lives / Remove socks first when stopping |

File titles: `# agent: main`, `# agent: main (ctl, status, history)`, `# agent: main (llm, tools, cwd)`, `# agent: main (starting again)`, `# agent: details`, `# agent: before_tool`, `# agent: contents`; subdomain readme `# goal: the goal extension` etc.; `# timer: the timer spec`, `# mail: the mail spec`, `# mail: main (numbers, sending, reading)`, `# mail: main (events and hooking up to agent)`. Cite subdomains as `aos-spec/agent/<name>`. llm headings: use the llm mover's English (check spec-new/llm).

## agent/eca and agent/wca headings and terms (eca/wca mover, 12-16)

Every heading under agent/eca (with eca-a2a) and agent/wca. Use exactly. Cite as `aos-spec/agent/eca`, `aos-spec/agent/eca/eca-a2a`, `aos-spec/agent/wca`. The webchat interface is not moved yet: write "the webchat interface (`proto9/iface/webchat`)".

Terms: 畫面 screen; CLI 轉接 CLI adapter; webchat 轉接 webchat adapter; 收件口 inbox; 投（進畫面） put in (into the screen); 投到了 delivered; 寄件人 sender; 頁面 page; 一段對話 a conversation; 換一段 switch (conversations); 整段貼 paste everything; 用完就丟的送法 the throwaway way; 去留 keep-or-delete; 強制壓 forced compacting; 強制截斷 forced cutting; 事件檔 event file; 用量的紀錄 usage record; 思考程度 effort; 報名字 give a name.

| file | zh | en |
|---|---|---|
| eca/readme | （檔）eca 規範 | `# eca: eca spec` |
| eca/main | CLI 轉接 / CLI 轉接收圖 / 同一個對話 / 畫面開著時擋掉 / 不管的三樣 / 轉接靠 AOS_AGENT_SELF | CLI adapter / Images to the CLI adapter / Same conversation / Blocked while the screen is open / Three things left alone / The adapter uses AOS_AGENT_SELF |
| eca/main-screen | （檔）主線（畫面）/ open / open -a / 畫面外正在跑時不開 / close / 畫面不在了 / watch / peek | `# eca: main (the screen)` / open / open -a / No open while running outside the screen / close / When the screen is gone / watch / peek |
| eca/aseca | as-eca / 哪一隻是 eca / eca 的東西在哪 / eca 被停 / 帶哪些 eca 的擴充 | as-eca / Which agent is an eca / Where eca's things are / When eca is stopped / Which eca extensions it carries |
| eca/timeout | （檔）llm 的上限 / CLI 轉接的上限 | the llm time limit / The CLI adapter's limit |
| eca/ledger | （檔）用量的紀錄 / usage.jsonl / 轉接回的 usage | the usage record / usage.jsonl / usage returned by the adapter |
| eca/restart | （檔）每一輪一段新對話 / 每一輪一段新對話 / 每一輪一段新對話的不壓 | a new conversation every round / A new conversation every round / No compacting with a new conversation every round |
| eca/events | （檔）hook 寫的事件檔 / hook 只寫有人讀的 / steps 的事件檔 / steps 事件檔的上限 | event files written by hooks / Hooks write only what is read / The steps event file / The steps event file's limit |
| eca-a2a/readme | （檔）擴充 eca-a2a | `# eca-a2a: the eca-a2a extension` |
| eca-a2a/main | 當擴充（大題）/ 誰能帶 eca-a2a / eca-a2a 的帶上與拿掉 / eca-a2a 的東西在哪 / X 停與再起時的 eca-a2a | As an extension / Who can add eca-a2a / Adding and removing eca-a2a / Where eca-a2a's things are / eca-a2a when X stops and starts again |
| eca-a2a/main | 投進畫面（大題）/ 先投進畫面 / 每一則寫明寄件人 / 投到了 / CLI 正在答時照樣投 / 投進去的話也加提醒 | Putting into the screen / Put into the screen first / Each message names its sender / Delivered / Put in even while the CLI answers / The reminder goes in too |
| eca-a2a/main | 回答（大題）/ 拿回答 / 投到了畫面就沒了 / 投進畫面的不記用量 | The answer / Getting the answer / Screen gone after delivery / No usage record for what is put in |
| eca-a2a/main | 投不進去（大題）/ 投不進去就擋掉 / 斜線開頭的句子不投 / 開關（大題）/ eca-a2a 的開關 | Cannot put in / Blocked when it cannot put in / Slash messages are not put in / The switch / The eca-a2a switch |
| eca-a2a/events | （檔）事件檔 / a2a 的事件檔 / a2a 事件檔的上限 | event file / The a2a event file / The a2a event file's limit |
| wca/readme | （檔）wca 規範 | `# wca: wca spec` |
| wca/main | webchat 轉接 / 模型與思考程度 / 對 W 送話報名字 / 轉接靠 AOS_AGENT_SELF / 沒有 AOS_AGENT_SELF 時 / 工具 / 工具的說明什麼時候貼 / 頁面回的字怎麼讀 / 叫了之後照 agent 走 | webchat adapter / Model and effort / Give a name when sending to W / The adapter uses AOS_AGENT_SELF / Without AOS_AGENT_SELF / Tools / When the tool description is sent / How the page's text is read / After the call, follow agent |
| wca/main-session | （檔）主線（對上那一段對話）/ 一隻 wca 對著一段對話 / wca session / 對不上就換一段 / 換段的四種理由 / 整段貼 / wca new / 舊的不留 / 不算一輪的問模型 | `# wca: main (matching the conversation)` / One wca, one conversation / wca session / Switch when it does not match / Four reasons to switch / Paste everything / wca new / Old conversations are not kept / Model calls that are not a round |
| wca/aswca | as-wca / 哪一隻是 wca / wca 的東西在哪 / wca 被停 / 帶哪些 wca 的擴充 | as-wca / Which agent is a wca / Where wca's things are / When wca is stopped / Which wca extensions it carries |
| wca/long | （檔）太長 / 強制壓 / 強制截斷前面的 / 壓與截都要讓人知道 | too long / Forced compacting / Forced cutting from the front / Tell people about compacting and cutting |
| wca/exit | （檔）轉接的返回碼 / 轉接的返回碼 | the adapter's exit codes / The adapter's exit codes |
| wca/scope | （檔）不管的與沒有的 / wca 不管的 / wca 沒有的 | what it leaves alone and does not have / What wca leaves alone / What wca does not have |
