這檔是線 gpt-image-1215 重排的第 3 分檔：llm kernel 那一側——能力名怎麼登記、「列出有哪些模型可用」的用法（使用者 12-15 15:05 新加的那條）、出廠 `src/llm` 帶什麼、每台自己填的放哪、關在 namespace 裡讀不到圖怎麼辦，與條文改前改後的字（只擬，沒動）。

← [入口](../06-重排-介面三版.md)｜事實底稿：[05 查實/01](../05-查實-llm-kernel/01-寫法與模型名一處.md)、[05 查實/02](../05-查實-llm-kernel/02-圖經過L.md)

依據：第 715 段；使用者 12-15 15:05 前後（逐字）「llm kernel規範裡面，新增一個用法，用於列出有哪些模型可用。」

## 結論

- **能力名登記成 llm kernel 的「模型名字」**（不是 preset）。fsm 那行寫 `llm call --model smart-good`。真名只在 llm kernel 的 `conf.json` 一處，換模型只改那一處、重起 llm kernel。
- **「列出有哪些模型可用」＝擴現有的 `llm models`，不新增子指令**：每行多一欄「會什麼」（`text`／`image`／`image-gen`），加 `-j`。真名照舊不印。這同時補上查實的缺口 2（agent 問不到某個名字收不收圖）。
- **出廠的 `src/llm` 不帶能力名**（真模型名每台不同，帶了也對不到東西）；每台自己的 `conf.json` 照現有慣例放在 `$AOS_HOME` 外的一份複本。
- **關在 namespace 的 llm kernel 讀不到圖：這版不解**，條文寫明；出廠的 `src/llm` 本來就不帶 `kernel/ns`。

## 能力名為什麼登記成模型名、不是 preset

查實用 preset 測過能力名（`llm call smart-and-can-see-image`），可行。這裡改成模型名，理由：

1. 他的話是「說他要使用 "smart-and-can-see-image" **模型**」「`model` 這個參數可以是 "smart-good"」——能力名是 `model` 參數的值。
2. 兩條路寫法才會一樣：直連 `--model <真名>`、llm kernel `--model <能力名>`。用 preset 的話一邊是 `--model`、一邊是沒有旗標的第一個字，就不是同一個宣告。
3. 「收不收圖」本來就登記在模型那層（`"media"`），會什麼跟名字綁在同一項，不會對不上。
4. llm kernel 第1條本來就寫「名字是 L 自己取的，上游的真名不印」，正是這個用途；`--model <名字>` 今天就能用，程式不用改。

preset 照舊留著能用（模型＋一組旗標），它是 llm kernel 自己多的東西、不是介面的 `model`。要把 `--effort` 之類綁進能力名：模型用「後面接另一支 llm」的接法，旗標寫在那支的 argv 裡。

`conf.json` 一項的樣子（值是示意，真名每台自己填）：

```
{"name": "smart-and-can-see-image", "about": "strong, takes pictures",
 "llm": ["$AOS_HOME 裡的 litellm-image", "--model", "<這台的真模型名>"],
 "flags": ["effort", "temperature", "max_tokens"], "media": ["image"]}
```

## 「列出有哪些模型可用」

從叫的人（fsm、使用者）看：能拿來當 `--model` 的名字、各會什麼、一句說明。

```
$ aos req <L> llm models
smart-good	text	strong, text only
smart-and-can-see-image	image	strong, takes pictures
smart-and-can-draw-image	image-gen	strong, takes and makes pictures
$ aos req <L> llm models -j
{"name": "smart-and-can-see-image", "media": ["image"], "media_out": [], "about": "strong, takes pictures"}
```

- 為什麼擴 `llm models`、不新增子指令：他要的「列出有哪些模型可用」就是這支現在的用途，缺的只是能力那一欄；新增一支等於同一件事兩個入口。
- 中間那一欄只有三個詞，跟直連三支的檔名後半、三個範本的名字是同一組字（`text`、`image`、`image-gen`），對到介面 0.4.0、0.5.0、0.6.0。
- `-j` 給 agent 用：寫法照 `tools ls -j`、`history ls -j`（一行一份 JSON）；鍵名照 conf 與介面現有的字（`media`＝收什麼），只多一個 `media_out`（回什麼）。
- 欄位順序變了（原本「名字 TAB 一句話」）：原型不留舊格式。
- `llm presets` 不動（它印的模型名字拿去對 `llm models` 就知道會什麼）。

## 條文改前改後（llm kernel 0.5.0 → 0.6.0，第一步；`image-gen` 與 `media_out` 那幾個字第四步才進）

**第1條第一行**

- 改前：`…它收哪些旗標、收不收圖（沒寫＝不收）；先登記才叫得到。`
- 改後：`…它收哪些旗標、會什麼（只收文字、也收圖、也會回圖；沒寫＝只收文字）；先登記才叫得到。`

**第1條 `llm models` 那行**

- 改前：`llm models：列出登記過的模型，一行一個：名字 TAB 一句話。可讀檔 L/llm/models 的內容跟它一樣。沒有預設模型。`
- 改後：

```
        llm models：列出有哪些模型可用，就是能拿來當 --model 的名字（llm介面第9條），一行一個：名字 TAB 會什麼 TAB 一句話。可讀檔 L/llm/models 的內容跟它一樣。沒有預設模型。
            會什麼只有一個詞：text（只收文字，llm介面0.4.0）、image（也收圖，0.5.0）、image-gen（也會回圖，0.6.0）；後面的包含前面的。
            llm models -j：一行一個JSON：{"name", "media": [收哪幾種], "media_out": [回哪幾種], "about"}，可多帶別的鍵。
            兩種都不印上游的真名。
```

**第3條**

- `--model <名字>` 那行改後：`--model <名字>：登記過的模型名字（第1條），就是llm介面第9條的 --model。`
- 圖那一段最後加（第一步）：`L關在namespace裡（kernel的ns）時，叫的人放圖的夾要列進L的清單，否則照上一行算讀不到。`
- 第四步再加：`後面回覆帶的 "media"（llm介面第11條）原樣轉回，路徑不改：叫的人要讀得到那個檔。那個模型沒登記會回圖、後面卻回了圖，照樣轉回。`

檔頭「需要」的 llm介面版號照 [01](01-規範三版.md) 的表。

## 出廠的 `src/llm` 帶什麼

| 東西 | 出廠帶不帶 | 理由 |
|---|---|---|
| 模型 `fake`（不連網） | 帶（現況） | 起得來、看得到格式 |
| 能力名（`smart-good` 等） | **不帶** | 對不到真模型；指到 `fake` 會讓人以為接好了 |
| 真模型名、URL、金鑰 | 不帶 | 安裝佈局第13條 |
| 範例 | 寫在 `doc/agent.md` 多一小段（三項的 conf 範例，真名留空）——不另開檔 | `$AOS_HOME` 不多東西 |

每台自己的：照 `install` 現有註解與安裝佈局第13條，把 `src/llm` 抄一份到 `$AOS_HOME` 外、改那份的 `llm/conf.json`、用它起一隻。放哪、起在樹的哪裡，規範沒定、這次也不定；建議公司這台原始碼夾放 `~/aos9/persist/llm/`、起在 root 底下取名 `llm`（由窗口照發佈帽子做，不是施工的人做）。

三個出廠範本寫的三個能力名（[04](04-fsm那側.md)）每台的 conf 都要自己登記；沒登記時 agent 第一句就回 llm kernel 的字「unknown model … ; models: …」，看得出缺哪個。

## namespace 讀不到圖

事實（查實 [02](../05-查實-llm-kernel/02-圖經過L.md)）：圖一路傳的是路徑；llm kernel 用 `kernel/ns` 起時看不到 agent 的 `agent/media/`，要逐隻列、整棵樹列不進去（kernel 拒）。

這版：不解。出廠的 llm kernel 不關 namespace；條文寫明限制（上面第3條那句）；`doc/agent.md` 同一小段寫一行。根治要改成「圖的內容跟著請求過去」或「大家讀得到的共用放圖處」，動到 llm介面第10條與 agent 第64條，是另一題——他沒問，不追。

## 沒做、只記

- 換模型要重起 llm kernel（conf 只在起時讀）。
- llm kernel 的錯誤字裡會出現它自取的名字（現在就是能力名，無妨）；proxy 的錯誤原文若含真名會轉到 agent 的 status（查實讀碼推的，沒實測）。
