這檔是「before_shell 事件」調查的 fable 設計稿：各方案評估與比較表、推薦與次佳、條文擬稿、給使用者的拍板題、原型要改哪裡。

依據：[02-匯總](02-匯總.md)（F1～F17、Q1～Q6）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（行號照 12-07 下午的檔案）、原型 `proto9/experiments/agent-1207/agent.py`。全部是推薦與【擬】，沒有一條已定；沒有改任何別的檔。

## 一、先結論

1. **推薦 A＋B**：tooldef 多一個可選鍵 `"shell"`，值是 JSON Pointer，指到參數裡放指令的那一欄；加工具的人可以用 `tools add --shell <指標>` 蓋掉或補上（跟 `--desc` 同一個樣子）。agent 叫這種工具之前，把那一欄取出來，發內建事件 `before_shell`。
2. 擋法一個字不新增：照 v0.1.5 的 `-b`（非 0 就擋、當掉逾時也擋、stdout 當理由回給模型）。只放行或擋，不改寫、不問人。
3. 順序：驗 inputSchema → before_tool → before_shell → 執行。兩個事件都發，舊的 before_tool hook 不會漏看。
4. 事件 JSON：`agent`、`name`、`id`、`command`（照工具收的原樣，字串或陣列）、`cwd`（agent 自己執行時才有）、`args`（整份）。不帶 env。
5. 條文寫一句涵蓋範圍：只管宣告過的工具這一次要跑的指令；其餘都不經過，要牆用執行環境。
6. 要動的規範：執行中的本體 v0.1.12（約 12 行）、tooldef v0.1.1（約 4 行）。原始碼不用開新版（`S/agent/hooks/before_shell/blockable/` 自動能用）。呼叫格式不動。
7. C（工具執行前自己回頭問 agent）是唯一管得到「工具內部生的指令」的做法，但要多一個子指令、還要定重複發的規則；建議這版不做，之後要再開一版。

## 二、要回答的問題（照匯總 Q1～Q6，補兩題）

| # | 問題 | 這份的答案 |
|---|---|---|
| Q1 | 什麼算 shell | 有 `shell` 宣告的工具（tooldef 寫的，或加的人寫的） |
| Q2 | 誰發 | agent，在叫工具之前 |
| Q3 | 事件內容 | 見第五節 |
| Q4 | 擋的語意 | 只放行／擋 |
| Q5 | 跟 before_tool | 兩個都發，before_tool 先 |
| Q6 | 沒宣告的、kernel exec、hook／llm 自己跑的 | 不經過，條文寫明 |
| N1 | 宣告的指標在這次的參數裡取不到值 | 不發 before_shell，照常執行（拍板題 4） |
| N2 | 誰能把 hook 拿掉 | 能叫 X 的都能 `hook before_shell rm`，包括它自己的工具（靠 `AOS_AGENT_SELF`）；所以它不是牆，寫進涵蓋範圍那句的理由 |

## 三、方案評估

每節固定幾項：擋得到／漏掉／條文成本／原型成本／工具說謊或不宣告時／跟使用者既有選擇合不合。

### A　tooldef 宣告，agent 發

- 擋得到：自己宣告的工具，每次被叫時的那一條指令。出廠工具包（`$AOS_HOME/tool/`）裡的 shell 類工具寫一次，誰加都有。
- 漏掉：沒宣告的工具（別人寫的、MCP 轉來的）；工具內部再生的指令。
- 條文：tooldef v0.1.1 約 4 行＋本體 v0.1.12 約 10 行。原型：約 35 行。
- 說謊／不宣告：工具不宣告，或把指標指到一個無害的欄位，before_shell 就看不到真的指令。這跟 description 能夾帶命令是同一種不信任（第 39 段），只靠 A 沒有對策。
- 合不合：合「規範沒寫的就是允許」（舊 tooldef 沒這個鍵照樣能加；舊 agent 看到這個鍵照 F10 原樣留著）。工具不用改程式。

### B　加的人宣告（`tools add --shell <指標>`）

- 擋得到：加的人知道會跑指令的任何工具，包括改不了 tooldef 的第三方工具。
- 漏掉：加的人不知道、沒寫的；工具內部再生的。出廠工具每個加的人都得自己記得寫。
- 條文：本體 v0.1.12 約 11 行，tooldef 不動。但原始碼夾 `S/agent/tools/` 裡的工具沒地方寫，要再開原始碼 v0.1.5 定一個擺法。原型：約 30 行＋原始碼夾那段。
- 說謊／不宣告：不靠工具自己說，這點最好。
- 合不合：就是第 39 段 `--desc` 的樣子。

### A＋B　預設照 tooldef，加的人可蓋掉（推薦）

- 擋得到：A 與 B 的聯集。
- 漏掉：兩邊都沒寫的；工具內部再生的。
- 條文：tooldef v0.1.1 約 4 行＋本體 v0.1.12 約 12 行。原始碼不必開新版：原始碼夾裡的工具照它自己的 tooldef；要蓋掉，起來之後再 `tools add --shell`（`--desc` 現在也沒有資料夾擺法，一致）。原型：約 45 行。
- 說謊／不宣告：不信任工具時，加的人自己寫指標，蓋過工具寫的。
- 合不合：`--desc` 的規則原樣再用一次（預設照 tooldef、加的人可蓋）。

### C　工具執行前自己回頭問 agent

- 做法：工具要跑指令前叫 `$AOS_AGENT_SELF agent <新子指令>`，stdin 給指令與 cwd；agent 跑 before_shell 的 hook，回返回碼與理由。
- 擋得到：肯問的工具在**內部**生的每一條指令（一次呼叫跑好幾條的工具、指令是工具自己組出來的）。A、B 都做不到這點。
- 漏掉：不問的工具照跑；走 `.sock` 的工具拿不到 `AOS_AGENT_SELF`（洞 43）問不了。
- 條文：新子指令約 6 行（誰能叫、stdin 形狀、返回碼、理由誰交給模型）。原型：約 40 行。
- 說謊／不宣告：工具不問就沒事，比 A 更靠工具自律；而且工具要改程式才能配合。
- 合不合：F2 說 emit 不能發 before_ 事件，C 等於替 before_shell 開一個例外入口；誰能 say 誰就能叫它，拿來試探 hook 會擋什麼。不違反哪一段，但是新機制，跟「能用現成的就不加機制」不合。

### A＋C　agent 叫之前發一次，工具內部再問

- 擋得到最多。但同一條指令會被 hook 看到兩次（agent 發一次、工具又問一次），要再定「宣告過的工具就不要再問」或「hook 自己認 id」。條文與原型是 A 與 C 相加，再多 2～3 行重複規則。
- 建議當成之後的版本：先有 A＋B，碰到真的需要管工具內部的工具再開。

### D　agent 內建一支 shell 工具

- 擋得到：那一支。漏掉：其他所有會跑指令的工具（還是得靠 A 或 B）。
- 條文最重：要定這支工具的參數、輸出截多長、逾時、返回碼怎麼給模型看（proto8 的 shell 工具這幾項都有，F16）。原型：工具本體約 60 行＋閘。
- 合不合：規範到現在沒有任何內建的一般工具（goal_done 是 goal 的一部分，goal 自己是 hook＋tool＋emit 的語法糖）；F13 規範與原型都沒有 shell 工具。不合「條文短」。
- 可以留下的一半：出廠工具包放一支 shell 工具、tooldef 裡寫 `"shell"`，那是 A 的用法，不是規範條文。

### E　每支工具都算

- 等於 before_tool 換名字，hook 還是得懂每支工具的參數。沒有新東西，不採。

### 另一條沒列在匯總的路：agent 自己的 `kernel exec` 也發

- agent 也是 kernel（v0.1.10），`X kernel exec <target>` 它自己看得到。讓它在 exec 前發 before_shell（command＝target），「把 kernel exec 包成工具」與工具自己叫 `$AOS_KERNEL kernel exec` 兩種都擋得到，不用宣告。
- 代價：人手打的 `X kernel exec`、goal 這類自己起子 agent 的也會被擋；事件裡沒有工具名與 id；kernel 規範的指令變成會被 agent 的 hook 擋，兩個領域纏在一起。「工具的 `AOS_KERNEL` 是誰」（UA:482）也還沒答。
- 建議不放進 before_shell；真的要，另開一個事件（例如 before_exec），放拍板題 5。

## 四、比較表

| 方案 | 擋得到 | 工具內部生的 | 第三方工具（改不了 tooldef） | 工具說謊時 | 工具要改程式 | 新機制 | 條文行數 | 原型行數 |
|---|---|---|---|---|---|---|---|---|
| A | 自己宣告的 | 漏 | 漏 | 沒對策 | 否（改 tooldef） | 一個鍵 | 約 14 | 約 35 |
| B | 加的人寫的 | 漏 | 擋得到 | 加的人說了算 | 否 | 一個旗標＋原始碼擺法 | 約 11＋原始碼版 | 約 30＋ |
| **A＋B** | 兩者聯集 | 漏 | 擋得到 | 加的人可蓋掉 | 否 | 一個鍵＋一個旗標 | 約 16 | 約 45 |
| C | 肯問的工具 | 擋得到（肯問的） | 漏 | 不問就沒事 | 是 | 一個子指令 | 約 6＋事件那幾行 | 約 40 |
| A＋C | 最多 | 擋得到（肯問的） | 漏 | 同 A | 部分 | 鍵＋子指令＋重複規則 | 約 22 | 約 75 |
| D | 內建那一支 | 漏 | 漏 | — | — | 一支工具的全部規格 | 30 以上 | 約 90 |
| E | 全部（同 before_tool） | 漏 | — | — | 否 | 無 | 2 | 5 |

## 五、其餘各點的決定與理由

**事件內容（Q3）**

- `command`：照工具收到的原樣，字串就是字串、陣列就是陣列，agent 不拆也不接。理由：拆字串就是在替 hook 解讀 shell，這件事做不準（F16、F17）；陣列的工具（quad 的 `run`、execpolicy 那一類）本來就比較好比對，不該被接成字串。
- `name`、`args`、`id`：跟原型 before_tool 用同樣的鍵名（F5），一支 hook 掛兩個事件時讀法一樣。`args` 整份給，工具另有 `cwd`、`timeout` 之類的參數時 hook 自己看得到（proto8 guard 只看 command 而漏掉的那一項，01-proto8 §3 限制 f）。
- `cwd`：agent 自己執行這支工具時，放 agent 目前的 cwd。交給對方執行的（`.sock`、`.in/.out`）不帶這個鍵：那邊用對方的 cwd（呼叫格式第 7 條），agent 不知道。
- 不帶 env：hook 自己執行時本來就繼承 agent 的環境，再放一份沒有用處；hook 走 `.sock` 時反而會把金鑰送出去。
- 不帶逾時：工具的逾時規範沒定（原型 300 秒是實作）。

**擋的語意（Q4）**：只放行／擋。改寫要等搬家調查 I12 的 `-r`（F14）一起定，而且有「模型以為跑了 A、實際跑了 B」要怎麼告訴模型的問題；問人現在沒有通道，沒人可問時等於擋。hook 自己要去問人（在 `-t` 的時間內等到答案再回返回碼）本來就做得到，不用規範。

**順序（Q5）**：驗 inputSchema → before_tool → before_shell → 執行。before_tool 擋下就不發 before_shell。被 before_shell 擋下：理由當這次呼叫的結果回給模型（F3）；不發 `tool` 事件；不算進 done 的 `"tools"`（同洞 64）。

**notify hook**：before_shell 上也能掛不帶 `-b` 的，跟其他 before_ 事件一樣（F6）；用來記「它跑過哪些指令」。之後被擋下的那次也會通知到，這是現有 `gate()` 的行為，不另寫條文。

**指標取不到值（N1）**：這次的參數裡沒有那一欄（可選欄位沒給）就不發 before_shell，工具照常執行。理由：事件的意思是「這次要跑這條指令」，沒有指令就沒有這件事；想要一定有值的人把那一欄在 inputSchema 寫成 required，沒給就驗不過、根本不執行。另一個讀法（取不到就擋）放拍板題 4。

**kernel exec 包成工具**：tooldef 寫 `"shell": "/target"`（或加的人 `--shell /target`），command 就是那個 target。工具直接叫 `$AOS_KERNEL kernel exec` 不經過（見上一節最後）。

**涵蓋範圍**：條文一句：「只管有宣告的工具這一次要跑的指令」。理由三個：agent 看不到工具內部（F8）；能叫 X 的都能把 hook 拿掉（N2）；第 61 段選乙，隔離交給執行環境。

## 六、推薦與次佳

**推薦：A＋B，只放行／擋，before_tool 先。**

1. 工具不用改程式，寫一個鍵就好；第三方工具由加的人補，沒有死角是「想管卻沒地方寫」。
2. 擋法、逾時、理由、原始碼夾擺法全部用現成的，新東西只有一個鍵、一個旗標、一個事件名。
3. 舊 tooldef、舊 hook、沒宣告的工具都照舊能用。
4. 代價：工具內部再生的指令管不到（這點條文明說）；加的人蓋掉指標後，`tools get` 印的跟工具自己的 tooldef 不一樣（跟 `--desc` 同樣的情形）。

**次佳：只做 A**（使用者覺得 `--shell` 多餘時）。少 3 行條文、約 10 行原型；代價是第三方工具與說謊的工具只能回去靠 before_tool。

**不建議現在做、留給下一版**：C（或 A＋C）。等真的有「一次呼叫跑好幾條指令」的工具再開。

## 七、條文擬稿（全部【擬】；版號是 AI 取的）

```
aos agent規範v0.1.12・執行中的本體（before_shell）【擬】：
    before_shell：叫一支會跑指令的工具之前發的內建事件，加進v0.1.5的現有事件；v0.1.6的emit不能發（before_開頭）。
        哪支工具算：有shell宣告的（tooldef介面v0.1.1的 "shell"，或加的人給的）。
            tools add --shell <指標> <target>：加的人自己指定，蓋過tooldef寫的（不信任那支工具、或它沒寫時用）。指標寫法不對就加不進去。
            tools get 印的tooldef，"shell" 是實際生效的那個。
        順序：驗inputSchema → before_tool → before_shell → 執行。before_tool擋下就不發before_shell。
        事件JSON：{"agent", "name": 工具名, "id": 這次呼叫的id, "command": 指標取到的值, "cwd": ..., "args": 整份參數}
            command照原樣放（字串就是字串、陣列就是陣列），agent不拆不接。
            cwd是agent目前的cwd（v0.1.11）；工具交給對方執行時（.sock、.in/.out）不帶cwd。不帶env。
            這次的參數裡取不到那一欄，就不發before_shell，照常執行。
        掛法、擋法照v0.1.5：-b的hook返回碼非0就不執行這支工具，當掉或逾時也算擋；hook的stdout當理由，當這次呼叫的結果回給模型。被擋的不發tool事件。
        只能放行或擋，不能改指令。
        只管有宣告的工具這一次要跑的指令。沒宣告的工具、工具裡面再跑的、直接叫kernel exec的、hook與llm自己跑的，都不經過；要隔離用執行環境。
        v0.1.5那句「要擋就在before_tool掛-b的hook」照舊。

aos tooldef介面v0.1.1（同v0.1.0，描述多一個可選的鍵）【擬】：
    1.描述的內容可以多帶 "shell": "<指標>"：這支工具會把參數裡的某一欄當指令去跑，指標（JSON Pointer，例如 "/command"）指的就是那一欄。
      例如參數是 {"command": "ls -l"} 的寫 "/command"；把kernel exec包成工具、參數是 {"target": "/a/b"} 的寫 "/target"。
      不寫就是沒有宣告。這只是工具自己的說法，不保證它只跑這一條。
```

原始碼不開新版：`S/agent/hooks/before_shell/blockable/`、`notify/` 照原始碼 v0.1.3 就能用；`S/agent/tools/` 裡的工具照自己的 tooldef。

## 八、拍板題（5 題）

**第 1 題　誰說「這支工具會跑指令、指令在參數的哪一欄」**
- 甲【推薦】工具的 tooldef 自己寫（`"shell": "/command"`），加的人可以用 `tools add --shell` 蓋掉或補上。
- 乙 只有 tooldef 寫。少一個旗標；別人寫的、沒宣告的工具只能照舊靠 before_tool。
- 丙 只有加的人寫。tooldef 不用開新版；出廠工具每次加都要記得寫，原始碼夾裡的工具要另外定寫在哪。
理由：甲就是第 39 段 `--desc` 的做法再用一次。

**第 2 題　工具內部自己要跑的指令，要不要也能經過 before_shell**
- 甲【推薦】這版不做。條文寫明管不到，之後有需要再開一版。
- 乙 這版一起做：多一個子指令，工具執行前叫 `$AOS_AGENT_SELF agent <子指令>` 問 agent，agent 跑 before_shell 的 hook 再回放行或擋。工具要改程式才有用；同一條指令可能被 hook 看到兩次，要再定規則。
理由：現在沒有任何一支這樣的工具，先做了也沒東西驗。

**第 3 題　hook 除了放行與擋，能不能改指令、能不能問人**
- 甲【推薦】只放行／擋，跟 before_tool 一樣。
- 乙 加改寫：跟搬家調查的 hook `-r`（還沒問）一起定，before_tool 也一起有。
- 丙 再加「問人」。現在沒有問人的通道，沒人在時等於擋。
理由：改寫會讓模型以為跑的是另一條，要連「怎麼告訴模型」一起設計，不是這一版的份量。

**第 4 題　宣告的那一欄，這次的參數裡沒有（可選欄位沒給）**
- 甲【推薦】不發 before_shell，工具照常執行。要它一定有值，就在 inputSchema 寫成 required。
- 乙 擋下，不執行（照第 18 段「當掉也算擋」的方向）。有「不帶指令的用法」的工具會被擋死。
- 丙 照發，`command` 是 null，讓 hook 決定。每支 hook 都要多處理 null。
理由：甲不會讓原本能用的工具突然不能用。

**第 5 題　agent 自己的 `kernel exec`（v0.1.10）要不要也被擋得到**
- 甲【推薦】不管，條文寫明直接叫 kernel exec 的不經過 before_shell。
- 乙 之後另開一個事件（例如 before_exec），agent 的 kernel exec 之前發；人手打的 exec、自己起子 agent 的也會經過。
- 丙 併進 before_shell（command＝target）。事件裡沒有工具名與 id，kernel 的指令變成會被 agent 的 hook 擋。
理由：這牽到「工具拿到的 AOS_KERNEL 是誰」（UA:482 還沒答），先不綁在一起。

**不問，AI 取的（做了會報）**

1. 鍵名 `shell`、旗標名 `--shell`；值是一個 JSON Pointer 字串，不是物件（以後要多指 cwd 那一欄再加）。
2. 事件 JSON 的鍵名 `name`、`args`、`id` 跟原型的 before_tool 一樣；多的是 `command`、`cwd`。
3. `command` 照原樣，不統一成字串或陣列。
4. 交給對方執行時不帶 `cwd` 這個鍵（不是寫 null）。
5. 不帶 env、不帶逾時。
6. 被 before_shell 擋下的不發 `tool` 事件、不算進 done 的 `"tools"`（同洞 64）。
7. notify hook 也能掛在 before_shell 上，照現有 before_ 事件的行為。
8. `tools add` 時只檢查指標的寫法（空字串或以 `/` 開頭），不檢查它在 inputSchema 裡存不存在。
9. 沒有「把 tooldef 寫的宣告關掉」的旗標；要關就別掛 before_shell 的 hook。
10. `tools get` 印生效的 `"shell"`；送給模型的 tools 裡這個鍵原樣帶著。
11. 內建事件從九個變十個，原型 emit 的英文訊息跟著改。

## 九、原型要改哪裡（`proto9/experiments/agent-1207`，只估、沒動）

| 檔／函式 | 動什麼 | 約幾行 |
|---|---|---|
| `agent.py:9` `EVENTS` | 加 `'before_shell'`（`BEFORE_EVENTS`、`check_hook_event`、原始碼夾 `hooks/` 的檢查自動跟上） | 1 |
| `agent.py:58` `check_emit` | 訊息裡的 nine 改掉 | 1 |
| `aoslib.py` 新函式兩支 | 檢查指標寫法；照指標從 args 取值（回值或「沒有」） | 15 |
| `agent.py:273、299、306` | 多一個 `self.shells`（名字 → 指標），跟 `descs` 一樣存進本體（v0.1.9） | 4 |
| `agent.py:201` `tool_get` | 印生效的 `"shell"` | 3 |
| `agent.py:1180～1209` `tools add`／`rm` | `--shell` 旗標、檢查、記下；rm 時清掉；讀 tooldef 時檢查它自己的 `shell` | 10 |
| `agent.py:697` `run_tool` | before_tool 之後：取生效的指標、取值；取得到就 `gate('before_shell', …)`；用 `L.method(path)` 判斷是不是自己執行來決定帶不帶 `cwd`；被擋回 `blocked: …` | 12 |
| `tools/` 新測試工具 | 一支 tooldef 帶 `"shell": "/command"` 的假工具（只印收到的指令，不真的跑） | 10 |
| `run.sh` 新測項約 14 個 | 宣告的工具會發、hook 看得到 command 與 cwd；擋下時理由回給模型；before_tool 先、它擋了就不發；沒宣告的不發；`--shell` 蓋過 tooldef；指標寫錯加不進去；取不到值不發；陣列原樣；`hook before_shell add` 掛得上；emit 發不了；notify 收得到；被擋的不算進 done 的 tools；原始碼夾 `hooks/before_shell/blockable/` | — |

程式合計約 45 行。`gate()`、`fire()`、hook 的 add／ls／rm 都不用動。

## 十、證據不足

1. **業界那份全憑記憶**（Claude Code 的欄位名、Codex execpolicy 的細節沒有上網核對）。這份只用了它的大方向（hook 看不到孫行程、字串比對不可靠、改寫要告訴模型），沒有照抄任何欄位名。
2. **使用者對 before_shell 只有一句話**（第 38 段），內容全部是 AI 推的；他心裡想的也可能是 D（一支內建的 shell）或 C。拍板題 1、2 就是在確認這點。
3. **`"shell"` 會不會跟別的 tooldef 來源撞鍵名**：我記得 MCP 的工具描述沒有這個鍵，沒有查證。
4. **原型的 before_tool 欄位名（`name`、`args`、`id`）不是條文**（洞 25）。這份讓 before_shell 的條文寫明欄位，等於條文第一次定事件欄位；before_tool 要不要跟著寫明，沒有處理。
5. **走 `.sock` 的工具**：只推理、沒實驗。`L.method()` 判斷的結果跟 `call_capture` 實際走的路一不一樣，要在原型上跑過才知道。
6. **`tools add --desc` 重起之後還在不在、原始碼夾有沒有對應擺法**：我只看到 `descs` 在 `SAVED` 裡（會存），原始碼夾沒有擺法；`--shell` 照同樣做法，沒有另外驗。
7. **原型 README 與程式不同步**（01-規範 §7），行號是 12-07 下午讀到的，別的線正在改，動手前要重對。
