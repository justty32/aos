線 p9-human-agent-1209 回報：用現成零件拼「人當一隻 agent」（沒有模型、llm 換成一支小腳本）與「只合 mail 的使用者信箱」，各走一遍，記下人要打的指令、輸出與缺的東西。

# p9-human-agent-1209：人當一隻 agent、使用者信箱

← [eca-aos](../README.md)｜範例：[example/](example/)｜出處：使用者 12-09 第 250、251、303 段（`proto9/spec/aos-原話/`），補充第 304～306 段

## 結論

**甲「合 agent 介面、裡面是人」：不改程式就做得到，而且好用。** 一個原始碼夾，`.exec` 連到 agent-src，`agent/llm` 指到一支 60 行的小腳本 `human-llm`，不叫模型。信、say／ask、發話者、停了再起都照原型走，全部實測過。人在自己的殼裡要打的（`X` 是這隻的根基，`A` 是對方）：

```sh
aoscall $X agent mail ls                                  # 有沒有信（new = 還沒看）
aoscall $X agent mail show --keep 1                       # 讀第 1 封
echo 內文 | aoscall $X agent mail send --re 1 --status DONE 標題      # 回信（寄件人自動是 X）
echo 內文 | aoscall $X agent mail send --to $A --status REQUEST 標題  # 主動寄
aoscall $A agent say --from $X 話                         # 以 X 的身分對別人說話（殼裡沒有 AOS_AGENT_SELF，要自己寫 --from）
```

寄信**不用**設 `AOS_AGENT_SELF`：寄件人一律是信箱的主人（mail 第1條）。說話要帶 `--from $X`，或在那一行前面加 `AOS_AGENT_SELF=$X`（兩種都實測，對方記的發話者都是 X）。

「llm」有兩種寫法，都實測：
- **(a) 固定回一句**（`--mode ack`）：每一輪馬上回「這是人，話收到了，回覆用信寄回」。最簡單，問的人不會卡住；真正的回覆走信。
- **(b) 擱著等人填**（`--mode park`）：腳本把這一輪寫到一個「桌面」夾、回返回碼 3，agent 照規範第30條把這一輪**擱著**（ask 馬上回 3、話留在 history）；人寫好回答、叫 `agent ctl retry <id>`，腳本再被叫時把人的字當回答。問的人用 `agent listen <id>` 拿到，`ask -k` 也接得上。小幫手 `hu` 把這兩步包成 `hu answer <id> <字>`。**規範的擱著與重跑（第29～34條）剛好就是這個用法要的東西**，停了再起也接得上。

**乙「只合 mail 的使用者信箱」：收得到、讀與寄要繞路。** 一個空夾加一個連結 `agent/mail/.exec → mail-exec`，不起任何行程、不掛 kernel，別人就寄得進來（信變成 `agent/mail/spool/` 裡一封一個 JSON 檔）。但原型的 `mail-exec` 只會收：`ls`、`show`、`send` 一律回「沒在跑，請先 kernel start」。人只能直接看夾裡的檔；要寄只能自己湊整封信的 JSON 叫對方的 `mail put`（寄件人寫成信箱的路徑，put 不驗）。都實測過，能用但不是給人打的。

**缺的（一定要改程式或加條文才有）**
1. 使用者信箱的讀與寄：要一支「只有信箱」的 `.exec`（會 `ls`／`show`／`send`，號碼自己編），或讓信箱從 agent 獨立出來（第 306 段，見乙最後一節）。
2. 人要怎麼知道「有新的」：甲有 `mail ls --new`、`agent status` 的 `parked:` 行，但都要人去看；沒有東西主動叫人（現成只有通知 hook 對自己 say 一句，那是給模型看的）。
3. eca 的畫面換成人用的小介面：**換不上**。原型只認 `eca-llm claude|codex|pi`，畫面裡跑的就是那支名字的 CLI；把畫面內容換成人的終端機，只能在 PATH 放一支冒名的 `pi`（實測可行，見第 4 題）。eca-llm 不會回 3，所以 (b) 的「擱著等人」用不上。
4. 條文：「人怎麼當一隻 agent」還沒寫。上面這些都靠現有條文，沒有一條是專為人寫的。

## 怎麼走的

- 乾淨複本：`git archive HEAD proto9`（`d19d965da`）解到 `~/.aos/scratch/p9hu/repo`，`install` 裝到 `~/.aos/scratch/p9hu/h`；kernel 根 `…/p9hu/k`（eca 那段另起 `…/p9hu/k2`）。
- 每個指令經 scratch 的 `r` → `env.sh`：先 unset 全部 `AOS_*`，再設 `AOS_HOME` 與 `PATH`（拿掉 `~/.local/bin`、`~/.nvm/*`、`~/aos9/*`）；`which claude codex pi` 都找不到。沒有叫任何模型。
- `alice` 是出廠的 `src/alice`（假模型 fake-llm：回 `echo: <話>`）。
- 下面輸出裡的路徑：`$K/kernel/procs/alice` 寫成 `A`、`$K/kernel/procs/human` 寫成 `X`。

## 1. 拼一隻「人」（甲）

原始碼夾（`make-human.sh` 會做一份）：

```
human/
├── .exec -> $AOS_HOME/lib/agent-1207/agent-src     （一定要是連結，絕對路徑）
├── .aosm                                           {"lookup": "shallow"}
├── human-llm   hu                                  （這線寫的兩支）
└── agent/
    ├── llm          /abs/human/human-llm --mode ack
    ├── system.md    A human is behind this agent. There is no model.
    └── hooks/new_mail/notify/mail_notify -> $AOS_HOME/lib/agent-1207/builtin/mail_notify
```

`aoscall $K kernel exec /abs/human` 印 `human`；`kernel ls -l` 是 `human	running	…/src/human`。換成 (b)：`aoscall $X agent llm set /abs/human/human-llm --mode park`（跑著換，不用重起）。

## 2. 實際走一遍（實測）

### alice 寄信給人

```
$ echo "please check the log" | aoscall $A agent mail send --to $X --status REQUEST "check log"
1
$ aoscall $X agent mail ls
1	in	new	REQUEST	A	2026-12-09T07:32:44Z	check log
$ aoscall $X agent mail show --keep 1
n: 1 / dir: in / id: 1 / from: A / to: X / at: … / status: REQUEST / title: check log / text: please check the log
```

- 人怎麼知道有信：`mail ls`（或 `--new`）。另外出廠的通知 hook 會對這隻自己 say 一句，所以 history 多一則 `user (from X) [mail] 1 new: #1 REQUEST from A: check log. Read: …`；(a) 時腳本馬上回那句固定的話，(b) 時**每封信都在桌面多一輪擱著的**（實測 `m8`）——對人是噪音。給人用的建議拿掉：`aoscall $X agent hook new_mail rm mail_notify`。
- 信放在哪：存在本體的 `X/agent/save.json`（跟 history 一起，原型的實作）；停著時進來的先放 `X/agent/mail/spool/`。人不用碰檔，用 `mail` 子指令。

### 人回信、主動寄信

```
$ echo "nothing odd in it" | aoscall $X agent mail send --re 1 --status DONE "log looks fine"
2
$ echo "lunch at 12?" | aoscall $X agent mail send --to $A --status REQUEST "a question"
3
$ aoscall $A agent mail ls
2	in	new	DONE	X	…	log looks fine
3	in	new	REQUEST	X	…	a question
$ aoscall $A agent history ls
1	user (from A)	[mail] 1 new: #2 DONE from X: log looks fine. Read: …
2	assistant	echo: [mail] 1 new: #2 DONE from X: …
```

- 不用設 `AOS_AGENT_SELF`；寄件人就是 X。
- **alice 會被叫起來跑一輪**：它的通知 hook 對它自己 say 一句，所以每封信一輪（上面 history 1～4）。
- alice 回信 `mail send --re 3` 回得到 X（X 的 `mail ls` 多一封 `4 in new DONE A … re: a question`）。
- 注意（mail 第10條本來就這樣）：任何殼都能打 `aoscall $X agent mail send`，信箱分不出是不是人本人按的。

### 別人對這隻 say／ask

(a) 固定回一句：

```
$ aoscall $X agent ask --from $A "what is 2+2?"
This is a human, not a model. Your message was received; the reply will come back by mail (agent mail), not here.
(rc 0)  history: 7 user (from A) what is 2+2? / 8 assistant This is a human, …
```

(b) 擱著：

```
$ aoscall $X agent ask --from $A "can you review PR 12?"
waiting for the human to answer (round m5); it stays parked until then
The model took the round with this message (id m5) but has no answer yet (it exited 3), so the round is parked: … "X agent ctl retry m5" runs the parked round again; "X agent listen m5" gets its answer then.
m5
(rc 3)
$ aoscall $X agent status
idle
parked: m5 (the model took the round, no answer yet: waiting for the human …; agent ctl retry reruns it)
$ X=$X hu wait            # 人看桌面
talk: m5
{"at": "…", "round": [{"id": "m5", "text": "can you review PR 12?", "from": "A"}]}
$ X=$X hu answer m5 "yes, after lunch"     # 寫回答＋ agent ctl retry m5
$ aoscall $X agent listen m5
yes, after lunch
```

- `ask -k -t 20` 一直等，人 3 秒後 `hu answer m7 "two hours"`，ask 印 `two hours`、rc 0。
- history 留：問的那則（帶 from）照順序；答案是那一輪最後的 assistant。亂序答時答案排在後來的話之後（實測：m6 的話在第10則、m5 的答案在第11則），對得上要看 `-j` 的 `ids`（規範第33條）。
- 不想答的：`aoscall $X agent ctl cancel m6` 回 0，那句從 history 拿掉；但腳本的桌面不知道，`pending/m6.json` 留著（範例腳本的缺點，沒修）。
- 「一輪等很久」：規範沒有 llm 的時限，原型自己定 300 秒（`agentbase.py` 的 `LLM_TIMEOUT`）。所以「腳本卡著等人打字」那種寫法超過 5 分鐘會被當沒問成（讀程式，沒實測）。用 3 擱著就沒有這個問題，ask 不必掛著，`listen` 隨時接。

### 人以這隻的身分對 alice 說話

```
$ aoscall $A agent ask "hi plain"                       → alice history: user        hi plain
$ AOS_AGENT_SELF=$X aoscall $A agent ask "hi via env"   → alice history: user (from X) hi via env
$ aoscall $A agent ask --from $X "hi via from"          → alice history: user (from X) hi via from
```

不帶就沒有發話者（規範第36條：人的殼沒有 `AOS_AGENT_SELF`）。

### 停了再起

`kernel kill human` 後：alice 寄信 → `X is not running; the letter will be read when it starts.` 號碼 6、rc 0；對它 ask → rc 127 `nothing to call at X`（停著時不能說話，只能寄信）。`kernel start human` 後：四封信都在（看過的仍是 seen）、history 在、llm 仍是 `--mode park`、擱著的 `m8` 還擱著，停著時收的信由通知 hook 合成一則又擱成 `m9`；桌面檔都在。

## 3. 拿 eca 機制給人用（實測＋讀程式）

試法：另起 kernel `k2`，PATH 前面放一支冒名的 `pi`（`example/fake-pi`：帶 `-p` 時印固定那句，不帶時當人的終端機，印一行說明後 `exec bash`）。原始碼夾 `human-eca` 的 `agent/llm` 寫 `…/bin/eca-llm pi`。

```
$ aoscall $E agent ask --from $A "screen closed: hello"
This is a human, not a model. …                       （畫面關著：走 pi -p，rc 0）
$ aoscall $E eca open -a       （不是終端機）
error: open -a attaches only from a terminal … nothing opened.   rc 2
$ aoscall $E eca open
attach: tmux -L aos-eca-60c31a8edc attach -t aos-eca-60c31a8edc
aos-eca-60c31a8edc
（畫面上：human console for …/human-eca、bash-5.2$）
$ aoscall $E agent ask -t 60 --from $A "screen open: hello"
llm failed: error: eca-llm: the eca screen is open …: no answer by this path while it is open (eca-a2a is off: pi has no inbox); close it …
m2   (rc 3)
（在畫面裡打）aoscall $A agent say from-the-screen  → alice history: user (from …/human-eca) from-the-screen
$ aoscall $E eca close; aoscall $E agent listen m2
This is a human, not a model. …                       （關掉後自動重跑）
```

哪些直接能用：
- `eca open`／`-a`／`close`／`peek status`、自己一台 `tmux -L`、停了就關畫面：都跟 CLI 是什麼無關。
- **畫面裡的殼有 `AOS_AGENT_SELF`**（eca 開畫面時設的）：人在畫面裡對別人 say，不用寫 `--from` 就帶上這隻；寄信本來就不用。這是「人的殼」比一般終端機多的好處。
- 畫面開著時擋下的那輪，關掉自動重跑（eca 第2條）。

哪些假設了對面是 Claude Code 這類 CLI：
- 是不是 eca 看 `agent/llm` 第一個字是不是 `eca-llm`、第二個字是不是 `claude|codex|pi`（`ecalib.py` `split_llm`）。人的介面要進來，只能冒名或改程式。
- 畫面關著時，eca-llm 跑 `<CLI> -p …` 拿一次回答、照 CLI 的輸出格式解析（claude 是 JSON 的 `result`），而且**不會回 3**：人的「CLI」要嘛馬上答、要嘛失敗，沒有「擱著等人」。
- eca-a2a 把話投進畫面：只有 claude 有收件口（`A2A_CLIS = ('claude',)`），靠 Claude Code 的跨 session socket 與它的 hook 回條（`eca-a2a-hook` 寫 `events.jsonl`）。人的介面要收得到，得照那套 socket 與回條做一份；做到了，「別人的話出現在人的畫面上、人打的字當回答」就是現成流程（讀程式，沒實測）。
- 開畫面時帶進去的 `--session-id`、`--append-system-prompt`、MCP 參數都是給 CLI 的；冒名的 `pi` 全部不理也沒事（實測）。

結論：**照第 303 段說的「也算 eca」，機制上是通的，但現成的 eca 是「把 CLI 當 llm」，人要進來得冒名成某支 CLI**；要正式支援，就是在 eca 規範（或擴充）承認「畫面裡是人用的小介面」這一種，eca-llm 多一種 CLI（或一種「沒有 -p、一律擱著」的模式）。甲那種（human-llm 擱著）不用畫面就已經有收件、等人、回答這三步。

## 4. 另一條路（只整理）：人當成 llm kernel 那種角色

照 llm kernel 規範：在 L 的模型名單登記一個名字 `human`，背後接一個 llm（llm kernel 第1條允許「另一個 llm（根基與帶的參數）」），例如上面的 `human-llm --mode park --desk <夾>`。要人來想的 agent：`agent llm set /abs/L llm call --model human --from <自己>`。L 不用 3，但後面回 3 原樣轉回（第5條），所以擱著與 retry 照樣接得上；排隊、記帳、hook 由 L 管。要注意的：經 L 的 `.sock` 時 env 過不去，腳本拿不到 `AOS_AGENT_SELF`，桌面要用 `--desk` 寫死；人看到的是整份 `{"system","history","tools"}`，回的要是 `{"text","calls"}`。

跟甲的差別：

| | 甲：人是一隻 agent | 人當 llm（接在別的 agent 後面） |
|---|---|---|
| 身分 | 人有自己的根基、自己的信箱、history 是人的對話 | 沒有自己的身分；是 alice 的腦，對外還是 alice |
| 別人怎麼找他 | 寄信、say／ask 給 X | 不直接找；跟 alice 說話，輪到 alice 想時才到人 |
| 人能做的 | 收發信、跟誰說話都行 | 只能替那隻 agent 答話；要用工具得自己寫 calls 的 JSON |
| 適合 | 「使用者」：交辦、回報、拍板 | 「人代打」：示範、測試、模型壞了時人頂上、要人逐輪批准的 agent |

## 5. 使用者信箱（乙，第 304～306 段補的）

### 最少要什麼（實測）

```sh
mkdir -p ~/u/agent/mail && ln -s $AOS_HOME/lib/agent-1207/mail-exec ~/u/agent/mail/.exec
```

一個夾加一個連結；不要行程、不掛 kernel；名字與位置自己定（別人用絕對路徑寄 `--to ~/u`）。`.exec` 必須在 `agent/mail/` 底下：`mail-exec` 用自己的位置往上三層當信箱主人。

### 走一遍

```
$ echo "hello human" | aoscall $A agent mail send --to $U --status REQUEST "for the user"
…/userbox is not running; the letter will be read when it starts.
7
$ ls $U/agent/mail/spool/
01796801620097568558-2230235.json      （一封一檔，內容就是整封信的 JSON）
$ aoscall $U agent mail ls
error: …/userbox is not running, so "mail ls" cannot be done now (only put works …). Start it first ("kernel start" or "kernel wake" …).   rc 1
$ echo x | aoscall $U agent mail send --to $A --status DONE "hi from user"
（同一句錯誤）rc 1
$ aoscall $U agent say hi   /  agent ask hi  /  mail ls
error: nothing to call at …/userbox (looked down only: no executable, .exec, .sock, .in/.out or plain file)   rc 127
```

- 讀：只能直接看 spool 夾（未讀數＝檔數；看標題要自己解 JSON）。看過沒有、號碼都沒有。
- 寄：只能自己湊一封整信叫對方的 put：
  `printf '{"id":1,"from":"%s","to":"%s","at":"…","status":"DONE","title":"ok from the user","re":7}' $U $A | aoscall $A agent mail put` → rc 0；alice 的 `mail ls` 多一封 `8 in new DONE …/userbox … ok from the user`，**alice 被叫起來跑一輪**（通知 hook）。
- alice 回信 `mail send --re 8` → 回得到（又多一個 spool 檔）。
- 對它 say／ask 的錯誤是 127 `nothing to call`，看得出「那裡沒有能叫的東西」，但看不出「這是信箱、請寄信」。`mail ls` 的錯誤叫人去 `kernel start`，對信箱是誤導。
- 人不在時信放著，沒有任何通知；「有新信」只有數 spool 檔。

### 信箱從 agent 獨立出來（第 306 段；**讀程式的推測**，沒實測）

原型裡 mail 綁著 agent 的地方：
- 切法：只有 `X agent mail …`（`agentcalls.py` 的 `sub == 'mail'`）；路徑 `X/agent/mail/`，`.exec` 在 `X/agent/mail/.exec`。
- 存法：信箱存在 agent 本體的 `save.json`（跟 history 同一份，`agent.py` 的 `SAVED` 有 `mail`）；號碼跟 agent 共用存檔。
- `.exec` 由 agent 第一次起來時擺（`agent.py` `place_mail_exec`）；從沒起過的 agent 收不到信。
- 寄件人收件人：規範第1條說都要是 agent；原型的 put 不驗，`send` 只認 `--to` 是絕對路徑，實際叫的是 `R agent mail put`，所以收件人只要在 `R/agent/mail/` 有東西接就行（使用者信箱就是靠這點）。
- new_mail 是 agent 的事件，通知 hook `mail_notify` 是對 agent 自己 say。
- 工具：`tool/base` 的 `mail_send`／`mail_ls`／`mail_show` 經 `lib/aostool/mail.py` 叫 `$AOS_AGENT_SELF agent mail …`；aos mcp 只是轉這些工具；`src/eca-claude` 的 system 與 `doc/agent.md` 教的都是 `agent mail`。

搬成自己的領域（例如 `X mail …`、信放 `X/mail/`）時：
- **搬位置就好**：切法、路徑、`.exec` 的位置、三支工具與 doc、system 裡的指令字樣、put 的檢查、號碼、讀完就沒、`--keep`。
- **要重想**：
  1. 信箱的主人不是 agent 時，new_mail 通知誰（沒有 hook 可掛、沒有對話可 say）——可能要「通知」本身也是一個可設定的東西（叫一支程式、寫一個檔）。
  2. `.exec` 平常由誰擺：現在是 agent 起來時擺；獨立後應該是「建信箱」這個動作擺（一支 `mailbox-new` 之類），或信箱夾的原始碼就帶著。
  3. 沒有跑著的行程時誰編號、誰回 `ls`／`show`／`send`：現在 `mail-exec` 只會 put；要做成「不靠行程、叫的人自己執行就把事做完」（號碼存在夾裡的一個檔、加鎖），使用者信箱才不用起東西。
  4. 寄件人＝信箱主人這條：主人變成「有信箱的物件」；誰能按 send（第10條）在沒有 say 的物件上要重說。
  5. agent 的信箱跟停了再起的存檔分家（現在在 `save.json` 裡）。
- **只有信箱的物件最少長什麼樣**：一個夾、`mail/.exec`（叫的人自己執行，能 put／ls／show／send／rm）、`mail/` 底下它自己的存法。不要行程、不掛 kernel；要通知才另外掛。現成的 `mail-exec` 拿掉「轉給跑著的 agent」那段、補上 ls／show／send，大概就是它（推測）。

## 6. 對照：甲對乙

| | 甲：合 agent 介面、沒有模型 | 乙：只合 mail 的使用者信箱 |
|---|---|---|
| 要起什麼 | 一個原始碼夾＋`kernel exec`（一個常駐行程） | 一個夾＋一個連結，什麼都不起 |
| 收信 | `mail ls`／`mail show`（有號碼、看過沒） | 只能看 spool 夾的檔（現成） |
| 寄信 | `mail send --re/--to`，寄件人自動是自己 | 現成沒有；只能手湊 JSON 叫對方 put |
| 別人能對它做什麼 | 寄信、say、ask（(a) 馬上回一句；(b) 擱著等人答）、listen | 只有寄信；say／ask 回 127 |
| 人說話時的身分 | `--from $X`（或在 eca 畫面裡自動帶） | 沒有身分可帶（不是 agent） |
| 停了 | 停著照收信；say／ask 不行；再起什麼都在 | 本來就沒在跑，一直收得到 |
| 缺的 | 主動提醒人；給人看的小介面；條文 | 讀與寄（要改程式或獨立 mail 領域）；提醒；條文 |

## 要使用者決定的事

1. **代表你的，先用哪一種？** 例：alice 做完要回報你——甲是寄到一隻叫 `user` 的 agent，你 `mail ls` 看、`mail send --re` 回；乙是寄到一個夾，你現在只能 `ls` 看檔，回信要等程式補。建議：**兩個都要，現在先用甲**（今天就能用），乙等「信箱獨立」那一輪做出會讀會寄的 `.exec` 再換。
2. **別人對「人」那隻 ask 時，要馬上回一句（a）還是擱著等你答（b）？** 例：bob 問你「這個 PR 能合嗎」——(a) bob 立刻收到「是人，回覆用信」，你之後寄信；(b) bob 拿到返回碼 3，等你 `hu answer` 後 `listen` 拿到答案。建議：**預設 (b)**，規範的擱著本來就為這個；(a) 當你不在時的切換。
3. **人那隻要不要掛「新信通知」？** 例：每封信進來，(b) 模式下你的桌面就多一輪「[mail] 1 new …」要處理。建議：**人那隻預設不掛**，靠 `mail ls --new`；另外要的是「提醒你本人」的東西（另一題，現成沒有）。
4. **人用的小介面要不要算 eca？** 例：`eca open -a` 打開的畫面裡不是 Claude Code，而是一個列出新信與等你答的話、讓你打字回的小程式。建議：**先不進 eca 規範**，先把甲的 `hu` 做成那個小介面（不需要畫面也能用）；真的想要「別人的話即時出現在你的畫面上」，再談給 eca-llm 加一種人用的 CLI。

## 交的檔

- `for-dispatcher.md`（這份）
- `example/human-llm`（甲的「llm」，`--mode ack|park`）、`example/hu`（人的小幫手）、`example/fake-pi`（第 3 題冒名的 pi）、`example/make-human.sh`（在 repo 外做出 `human` 與 `userbox` 兩夾；連結它自己用 `$AOS_HOME` 接，實測可用）

## scratch 留下的（`~/.aos/scratch/p9hu/`，都沒刪）

`repo/`（git archive）、`h/`（安裝）、`k/`、`k2/`（kernel 根，已停）、`src/human`、`src/human-eca`、`userbox/`、`m2/`（make-human.sh 的試做）、`fakebin/pi`、`env.sh`、`r`、`pids.txt`、`pg-before.txt`。

## 行程

起過兩個 kernel（pid 2223048、2237401，記在 `pids.txt`），都用 `ctl stop` 收；收尾 `pgrep -af p9hu` 沒有殘留、兩個 pid 都不在。eca 畫面那台 `tmux -L aos-eca-60c31a8edc` 已收（`no server running`），`/tmp/tmux-1000/` 留著那個 socket 檔，沒刪。`~/aos9` 沒碰；工作樹裡別的線的檔沒碰。
