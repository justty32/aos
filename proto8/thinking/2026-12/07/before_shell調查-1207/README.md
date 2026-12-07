這夾是「before_shell 事件」的調查與擬稿（agent 第 38 段使用者說「之後可以開新版本，做before_shell這種」，第 122 段派正規流程去擬），這份是給使用者看的入口：結論、擬稿、方案比較、拍板題、各檔連結。

題目原話：
- 第 38 段（題單頁 B4：能執行任意指令的工具，選乙＝規範不限、要擋就在 `before_tool` 掛 `-b` 的 hook）：「乙。之後可以開新版本，做before_shell這種」
- 第 122 段：「before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html」（這是六條裡的第一條）

全部是推薦與【擬】，沒有一條已定；規範檔、原型都沒動。網頁：[`proto9/docs/pages/drafts-1207/before_shell.html`](../../../../../proto9/docs/pages/drafts-1207/before_shell.html)。

## 結論

1. **before_shell 要給的**：hook 不用懂每支工具的參數長什麼樣，就能看到「這次要跑的那條指令」並擋下。
2. **難處**：agent 看不見工具裡面。它只交出參數、收回輸出，所以只能在「叫一支自己說會跑指令的工具之前」發這個事件。
3. **推薦做法**：
   - tooldef 多一個可選的鍵 `"shell": "/command"`，指出參數裡哪一欄是指令。
   - 加工具的人可以用 `tools add --shell /欄位` 蓋掉或補上，跟 `--desc` 一樣。
   - agent 叫這種工具前取出那一欄，發 `before_shell`。
4. **擋法不新增**：照 v0.1.5 的 `-b`，非 0 就擋，當掉、逾時也算擋，stdout 當理由回給模型。順序是驗參數 → before_tool → before_shell → 執行。只放行或擋，不改寫。
5. **條文寫明它不是牆**：沒宣告的工具、工具裡面再跑的指令、直接叫 `kernel exec` 的、hook 和 llm 自己跑的，都不經過它。要隔離用執行環境（第 61 段）。
6. **改動量**：條文是執行中的本體 v0.1.13 約 14 行、tooldef v0.1.1 約 5 行，原始碼和呼叫格式不用開新版。原型大約改 50 行。

## 擬稿（全部【擬】；版號是 AI 取的：UA 已有 v0.1.12，所以取 v0.1.13；進 UA 時照當時順序再對一次）

```
aos agent規範v0.1.13・執行中的本體（依呼叫格式v0.0.11；before_shell）【擬】：
    before_shell：叫一支會跑指令的工具之前發的內建事件，加進v0.1.5的現有事件；v0.1.6的emit不能發（before_開頭）。
        哪支工具算：有shell宣告的（tooldef介面v0.1.1的 "shell"，或加的人給的）。tools add從這版起照tooldef介面v0.1.1。
            tools add --shell <指標> <target>：加的人自己指定，蓋過tooldef寫的（不信任那支工具、或它沒寫時用）。指標寫法不對就加不進去。
            tools get 印的tooldef，"shell" 是實際生效的那個。
        順序：驗inputSchema → before_tool → before_shell → 執行。before_tool擋下就不發before_shell。
        事件JSON：{"agent", "name": 工具名, "id": 這次呼叫的id, "command": 指標取到的值, "cwd": 工具起來時的cwd, "args": 整份參數}
            command照原樣放（字串就是字串、陣列就是陣列），agent不拆不接。
            cwd是agent目前的cwd（v0.1.11）；工具交給對方執行時（.sock、.in/.out）不帶cwd。不帶env。
            這次的參數裡取不到那一欄，就不發before_shell，照常執行。
        掛法、擋法照v0.1.5：-b的hook返回碼非0就不執行這支工具，當掉或逾時也算擋；hook的stdout當理由，當這次呼叫的結果回給模型。被擋的不發tool事件。
        只能放行或擋，不能改指令。
        只管有宣告的工具這一次要跑的指令。沒宣告的工具、工具裡面再跑的、直接叫kernel exec的、hook與llm自己跑的，都不經過；要隔離用執行環境。
        v0.1.5那句「要擋就在before_tool掛-b的hook」照舊。

aos tooldef介面v0.1.1（依呼叫格式v0.0.11；同v0.1.0，描述多一個可選的鍵）【擬】：
    1.描述的內容可以多帶 "shell": "<指標>"：這支工具會把參數裡的某一欄當成一條指令去跑（字串是整行，字串陣列是argv），指標指的就是那一欄。
      指標照JSON Pointer，以 / 開頭，例如參數是 {"command": "ls -l"} 的寫 "/command"；把kernel exec包成工具、參數是 {"target": "/a/b"} 的寫 "/target"。
      寫了卻不是以 / 開頭的字串，就不合這個介面。不寫就是沒有宣告。
      這只是工具自己的說法，不保證它只跑這一條。
```

例子：模型叫 `sh` 工具、參數 `{"command": "rm -rf build"}`，掛在 before_shell 的 `-b` hook 從 stdin 收到：

```
{"agent": "/home/u/.aos/k/kernel/procs/3", "name": "sh", "id": "c7",
 "command": "rm -rf build", "cwd": "/home/u/proj", "args": {"command": "rm -rf build"}}
```

hook 印 `no rm -rf here` 並回 1 → 工具不執行，模型拿到的這次結果就是那句理由。

## 方案比較

| 方案 | 擋得到 | 工具裡面再跑的 | 別人寫的工具 | 工具不說或說謊 | 工具要改程式 | 條文 | 原型 |
|---|---|---|---|---|---|---|---|
| A tooldef 宣告 | 自己宣告的 | 漏 | 漏 | 沒辦法 | 否 | 約 14 行 | 約 35 行 |
| B 加的人宣告（`--shell`） | 加的人寫的 | 漏 | 擋得到 | 加的人說了算 | 否 | 約 11 行＋原始碼新版 | 約 30 行＋ |
| **A＋B（推薦）** | 兩者加起來 | 漏 | 擋得到 | 加的人可蓋掉 | 否 | 約 19 行 | 約 50 行 |
| C 工具執行前回頭問 agent | 肯問的工具 | 擋得到（肯問的） | 漏 | 不問就沒事 | 是 | 約 6 行＋事件 | 約 40 行 |
| D agent 內建一支 shell | 那一支 | 漏 | 漏 | — | — | 30 行以上 | 約 90 行 |
| E 每支工具都算 | 等於 before_tool 換名字 | 漏 | — | — | 否 | 2 行 | 5 行 |

次佳：只做 A（你覺得 `--shell` 多餘時）。C 留給以後真的有「一次跑好幾條指令」的工具再開一版。

## 拍板題（4 題）

「第 N 段」指你這次回答的段號。

**第 1 題　誰說「這支工具會跑指令、指令在參數的哪一欄」**
- 甲【推薦】tooldef 寫 `"shell": "/command"`，加的人可以用 `tools add --shell` 蓋掉或補上。
- 乙　只有 tooldef 寫。少一個旗標；沒宣告或說謊的工具只能靠 before_tool。
- 丙　只有加的人寫。tooldef 不用開新版；出廠工具每次加都要記得寫，原始碼夾裡的工具要另開原始碼 v0.1.5 定怎麼寫。

理由：甲就是第 39 段 `--desc` 的做法再用一次（預設照工具說的，加的人可以蓋）。

**第 2 題　工具「裡面」自己要跑的指令，要不要也能經過 before_shell**
- 甲【推薦】這版不做，條文寫明管不到。
- 乙　這版一起做：工具執行前叫 `$AOS_AGENT_SELF agent <子指令>` 問 agent。代價是工具要改程式；走 `.sock` 的工具拿不到 `AOS_AGENT_SELF`（洞 43）；同一條指令可能被看兩次，要再定規則。

理由：現在規範與原型都沒有這種工具，做了也沒東西驗。

**第 3 題　hook 除了放行與擋，能不能改指令、能不能問人**
- 甲【推薦】只放行／擋，跟 before_tool 一樣。
- 乙　加改寫：跟搬家調查 I12 的 hook `-r`（還沒問）一起定，before_tool 也一起有。
- 丙　再加「問人」：現在沒有問人的通道，沒人在時等於擋。

理由：擋下時理由會回給模型，模型自己會改；改寫會讓「模型以為跑的」跟「實際跑的」不一樣，要另外設計。

**第 4 題　agent 自己的 `kernel exec`（v0.1.10）要不要也擋得到**
- 甲【推薦】不管，條文寫明直接叫 kernel exec 的不經過。「把 kernel exec 包成工具」的，tooldef 寫 `"shell": "/target"` 就會經過。
- 乙　之後另開一個事件（例如 `before_exec`）：agent 的 kernel 每次 exec 前發，人手打的也會經過。要先答 UA「工具拿到的 `AOS_KERNEL` 是誰」那題。
- 丙　併進 before_shell（`command`＝target）。事件裡沒有工具名與 id，kernel 的指令變成會被 agent 的 hook 擋。

理由：「工具的 AOS_KERNEL 是誰」還沒答，先不綁在一起。

**不問，AI 取的（做了會報）**：
- 鍵名 `shell`、旗標 `--shell`，值是一個以 `/` 開頭的 JSON Pointer 字串。
- 事件的鍵名跟原型的 before_tool 一樣（`name`、`args`、`id`），另外多 `command`、`cwd`。不帶 env、不帶逾時。
- 參數裡取不到那一欄：不發、照常執行。要它一定有值，就在 inputSchema 寫成 required。
- tooldef 的 `shell` 寫壞了，算不合、加不進去。以叫的那一刻讀到的 tooldef 為準。
- 被擋下的不發 `tool` 事件，也不算進 done 的 `"tools"`。notify hook 也能掛在 before_shell 上。
- 版號 v0.1.13（擬的途中別的線已在 UA 寫了 v0.1.12〔goal 第 N 次、chat 返回碼、ctl stop〕與呼叫格式 v0.0.11，所以往後排；進 UA 時再照當時順序對一次）。

全部細節見 [04-細化](04-細化.md) 第七節。

## 證據不足

- 你對 before_shell 只說過第 38 段那一句。你想的也可能是「agent 內建一支 shell」（D）或「工具自己問」（C），第 1、2 題就是在確認這一點。
- 業界那份全憑記憶，沒有上網查。只拿了大方向：hook 看不到孫行程、比對字串不可靠、改寫要告訴模型。
- 這會是條文第一次寫明事件 JSON 的欄位（洞 25）。before_tool 要不要跟著寫明，這次沒處理。
- 原型沒改、沒跑過。改動量是照程式讀出來估的。

## 各檔

| 檔 | 內容 | 模型 |
|---|---|---|
| [01-蒐集-規範與原型](01-蒐集-規範與原型.md) | 各系列最高版號；hook、事件、emit、工具、cwd 條文逐字；使用者原話；原型怎麼發事件、怎麼叫工具；agent 看不到工具裡面 | sonnet |
| [01-蒐集-proto8](01-蒐集-proto8.md) | proto8 的 hook 點、shell 工具、guard（逐條擋指令一直被繞、最後沒出廠）、「hook 只擋失手」的立場 | sonnet |
| [01-蒐集-業界](01-蒐集-業界.md) | Claude Code PreToolUse、Codex execpolicy、Gemini、sudoers、rbash、seccomp、AppArmor、Landlock 等（憑記憶） | sonnet |
| [02-匯總](02-匯總.md) | 事實表 F1～F17、要回答的六個問題、約束、方案 A～E | opus（帶隊） |
| [03-fable方案](03-fable方案.md) | 各方案評估、比較表、推薦 A＋B、條文擬稿、拍板題初稿、原型改動估計 | fable |
| [04-細化](04-細化.md) | 核對 03（補正 K1～K7）、邊緣 E1～E9、條文定稿、原型改動清單、拍板題定稿 4 題 | opus |
