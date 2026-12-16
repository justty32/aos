這份是 12-16「看著一個物件不知道能叫它什麼」的規劃入口：推薦做法、兩個替代、要使用者裁的題；還沒裁，規範與程式都還沒動。

# help-plan-1216：一個通用的 help

← [12-16](../README.md)

依據：使用者 12-16（公司）：「有時候我看著一個物件，我會不知道我可以exec/req他的啥。是否有一個通用的，呃，man？tldr？help？可以列出他能用的指令？盡量簡短列出，就是一行用法，後面接短短的敘述，有需要深看，那就再help xxx這樣。」

| 份 | 一句話 |
|---|---|
| [01-現況與缺口](01-現況與缺口.md) | 現在已經有什麼、實際打下去得到什麼、缺的六樣 |
| [02-推薦做法](02-推薦做法.md) | `aos help` 看什麼、問誰、印成什麼樣、返回碼、不跑什麼、邊緣狀況 |
| [03-要動哪與替代](03-要動哪與替代.md) | 規範與程式要動的地方、兩個替代方案、我先定的小地方 |

## 結論

推薦加一個入口 `aos help <物件> [字…]`，原則一句：

> 不知道能對它做什麼，就把 `req`／`exec` 換成 `help`。要深看，把字接在後面。

```
$ aos help .                  （. 是一隻跑著的 eca agent）
# aos req .
ctl stop	stop this agent
state	this proc's state
agent	talk to it, steer it, its history, model, tools, hooks, timer, mail
eca	the CLI screen: open, close, watch, peek
# aos exec .
eca	a program attached here; ask: aos help . eca

$ aos help . eca              （深一級）
# aos req . eca
open [--wait [S]]	open the screen; the last line is its name
close	close the screen, keeping the conversation
# aos exec . eca
open -a	open the screen and put this terminal on it

$ aos help . agent mail send  （深到一個動作：第一行同上，下面多幾行）
# aos req . agent mail send
send --to <root> | --re <n> --status S [title...]	send a letter, the text on stdin
  --to <root>   the receiving agent's root
  stdin         the text of the letter
  example       echo hi | aos req . agent mail send --to /abs/root --status info hello
```

怎麼讀：`#` 那行就是你打的那行把 `help` 換成 `req` 或 `exec`；底下每行是「用法 TAB 一句話」，把用法接在 `#` 那行後面就能照打。

它做的事（細的在 02）：

- 只看 X 一次（跟 `aos call` 一樣只看、不試），然後兩邊都問，合起來印：X 收請求就發請求 `help`；X 有 `.exec` 就帶 `help` 跑一下；X 底下掛著的程式（`X/<字>/.exec`）各列一行。
- 不會答的東西照它的樣子說一句，不亂跑：工具讀 `tooldef.json` 的描述；檔不跑；沒跑著的本體說「沒跑著」；一般的夾說「自己不能叫，裡面用 `aos ls` 看」。
- 不為了問而把東西起起來；最多一個請求加一支很快結束的程式。
- 各級自己的 `help` 照舊（今天已裁、程式已寫），只補一樣：`help` 後面可以接字，往下走；走到一個動作就講那個動作。`X agent say help` 會把 help 當成一句話寄出去，所以深看一定是 `help` 寫前面。

## 現況一句話（細的在 01）

今天裁的「每一級都收 `help`」已經在 repo 的程式裡，定義夾實測會答（`aos exec $AOS_HOME/src/eca-claude help`）。但活樹上跑著的本體是早上 07:59 起的舊程式，還不認得 `help`（回「unknown call」）；照換版流程重起之後 `aos req X help` 就有了。重起補不了的缺口有六樣：要先知道該 req 還是 exec、要在叫的人這邊做的字（`open -a`）哪裡都沒列、動作沒有深看、沒跑著的本體只回 126、工具與一般夾只回 126、可執行檔不知道該不該帶 `help` 跑。

## 替代（細的在 03）

- 甲 不加入口：只教 `aos call X help`，再補 `help <字>`。最省；但不分 req／exec、`open -a` 還是看不到、工具與一般夾照舊回 126。
- 丙 靜態檔：每個物件放一份 `X/.help`（同樣的行），`aos help` 只讀檔、什麼都不跑不連。最便宜、沒跑著也看得到；但字要寫兩份（程式一份、檔一份），`ext add` 之後檔會過期，每一級都要放檔，還多一個保留的名字。

推薦乙（上面那個）：字只寫在會答的那個東西裡一份，`aos help` 只負責選邊、合併、替不會答的說一句。

## 要使用者裁的題

1. 入口叫什麼？
   - a `aos help <物件> [字…]`；不帶物件的 `aos help` 照舊列 aos 自己的子指令。（推薦）
   - b 另取一個字（`aos man`、`aos what`）。
   - c 不加入口，只教 `aos call X help`（方案甲）。
2. 深看怎麼寫？
   - a `help` 後面接字、一路往下：`aos help X agent mail send`；對物件來說是 `X help agent mail send`，跟 `X agent mail help send` 一樣。（推薦）
   - b 只能在那一級問：`X agent mail help send`，`aos help` 不能一次寫到底。
   - c 動作不做深看，只有各級的清單。
3. 印成什麼樣？
   - a 分組：一行 `# aos req …` 或 `# aos exec …`，底下是「用法 TAB 一句話」。（推薦）
   - b 每行三格：`req` 或 `exec`、用法、一句話。好 grep，但動作的細節那幾行不好套。
   - c 不標 req／exec，只印「用法 TAB 一句話」。
4. 有 `.exec` 的夾（定義夾、掛著的程式）要不要帶 `help` 跑一下？
   - a 跑；規範加一句「被跑的夾收到單一個字 `help`，只印它收什麼、不做事」。工具（有 `tooldef.json`）只讀描述不跑；檔一律不跑。（推薦）
   - b 一律不跑，只有跑著的本體答得出來，其他靠靜態檔（方案丙）。
   - c 連可執行檔也帶 `help` 跑。不推薦：工具、hook、llm 的檔各有各的叫法，帶字跑不知道會做什麼。
5. 掛著的程式（`X/eca/.exec`）收到 `help` 印什麼？
   - a 只印它自己在叫的人這邊做的字（`open -a`）；其他字照舊轉成請求。`aos help X eca` 會把兩邊合起來。（推薦）
   - b 照舊整個轉成請求；由 eca 自己的 `help` 在 `open -a` 那行註明要用 `aos exec`。
6. 自己不能叫的夾（一般夾、工具箱、沒跑著的本體）印什麼？
   - a stderr 說一句它是什麼；底下掛著的字（`X/<字>/.exec`，例如工具箱裡的每個工具）各列一行；其餘請 `aos ls`。（推薦）
   - b 只說一句，不列。
   - c 連底下跑著的本體也列。不推薦：那是 `aos ls` 與 `kernel ls` 的事。
7. agent 那邊怎麼知道？
   - a `doc/agent.md` 加一行「不知道能叫什麼：`aos help <路徑> [字…]`」，不另做工具。（推薦；基礎工具裡本來就沒有發請求的工具，沒殼的 agent 知道了也叫不了）
   - b 再加一個基礎工具（名字待定）包 `aos help`。

新名字都是提案，要使用者定：`aos help <物件>`（子指令多一種用法）、`#` 開頭的標頭行、`help <字>`（help 開始收字）。

未決：上面七題。裁了之後規範兩棵樹與程式才動（現在另一條線正在改規範，這份沒碰 `proto9/spec-new`、`proto9/spec-zh`）。

## 使用者裁定（12-16 15:05）

- 入口 `aos help <物件> [字…]`（不帶物件照舊）。
- 深看：`help` 後接字一路往下，走到動作講動作；印法：分組，標頭 `# aos req …`／`# aos exec …`，底下「用法 TAB 一句話」。
- 有 `.exec` 的夾帶 `help` 跑，規範加「被跑的夾只收到 help 時只印不做事」；工具只讀 tooldef.json、檔不跑；掛著的 `X/<字>/.exec` 只印自己在叫的人這邊做的字。
- 自己不能叫的夾：stderr 說一句它是什麼、底下掛著的各列一行（工具箱列每個工具）、回 1；doc/agent.md 加一行，不另做工具。
- 03 裡 fable 先定的小地方照它的。
