這檔是線 gpt-image-1215 重排的第 3 分檔：llm kernel 那一側——能力名怎麼登記、「列出有哪些模型可用」的用法（使用者 12-15 新加的那條）、收什麼回什麼怎麼講、出廠 `src/llm` 帶什麼、條文改前改後的字與各步升版（已收審查 07、08、09；只擬，沒動）。

← [入口](../06-重排-介面三版.md)｜事實底稿：[05 查實/01](../05-查實-llm-kernel/01-寫法與模型名一處.md)、[05 查實/02](../05-查實-llm-kernel/02-圖經過L.md)

依據：第 715 段；使用者 12-15（逐字）「llm kernel規範裡面，新增一個用法，用於列出有哪些模型可用。」

## 結論

- **能力名登記成 llm kernel 的「模型名字」**（不是 preset）。fsm 那行寫 `llm call --model smart-good`。真名與網址只在 llm kernel 的 `conf.json` 一處。
- **「列出有哪些模型可用」＝擴現有的 `llm models`**，不新增子指令：每行「名字、收什麼、回什麼、一句話」，加 `-j`。真名照舊不印。
- **收什麼、回什麼是兩件獨立的事**，不排成一條線：conf 的 `"media"`（收）與 `"media_out"`（回）各寫各的，只會畫不收圖的模型也登記得進。
- **出廠的 `src/llm` 不帶能力名**；每台自己的 conf 放 `$AOS_HOME` 外的複本。出廠三個範本用的三個名字寫進條文，當成約定。
- llm kernel 關在 namespace 時讀不到圖：這版不解，條文寫明。

## 能力名為什麼是模型名、不是 preset

1. 他的話是「說他要使用 "smart-and-can-see-image" **模型**」「`model` 這個參數可以是 "smart-good"」。
2. 兩條路寫法才一樣：路一 `--model <真名>`、路二 `--model <能力名>`。
3. 收不收圖本來就登記在模型那層，跟名字綁在同一項。
4. llm kernel 第1條本來就寫「名字是 L 自己取的，上游的真名不印」；`--model <名字>` 今天就能用。

preset（llm kernel 裡「一個模型＋一組旗標」的組合）照舊能用，給人在能力名上再套旗標；它不是介面的 `model`。

## conf 一項怎麼寫

**第一步起一律先用「llm kernel 自己打 URL」那種**，不指直連那支——這樣第一步不靠任何還沒改名的程式，第二步改名也不用動任何一台的 conf：

```
{"name": "smart-good", "about": "strong, text only", "openai": {"url": "<端點>", "model": "<真名>"}}
{"name": "smart-and-can-see-image", "about": "strong, takes pictures", "media": ["image"],
 "openai": {"url": "<端點>", "model": "<真名>"}}
```

要畫圖的（第四步之後）才指直連那支：`"llm": ["<home 的絕對路徑>/lib/agent-1207/llm/openai-image-gen", "--url", "<Responses 端點>", "--model", "<真名>"]`，加 `"media_out": ["image"]`（也收圖就再加 `"media"`）。這個路徑**只能寫 home 的絕對路徑**：conf 不展開變數，相對路徑從 conf 所在的夾算，而每台的 conf 在 `$AOS_HOME` 外。home-ref（另一條線）的改名步驟單加一項「改 llm kernel conf 裡指進 home 的路徑」；日後「登記的那一行裡的變數」收成一條規則時（另一條線 exec-req 的第 3 題），這裡也用同一條。

## 「列出有哪些模型可用」

```
$ aos req <L> llm models
smart-good	-	-	strong, text only
smart-and-can-see-image	image	-	strong, takes pictures
smart-and-can-draw-image	image	image	strong, takes and makes pictures
$ aos req <L> llm models -j
{"name": "smart-and-can-see-image", "media": ["image"], "media_out": [], "about": "strong, takes pictures"}
```

- 第二欄是收的種類、第三欄是回的種類，沒有就 `-`；文字一律收、一律回，不列。
- 為什麼擴 `llm models`：他要的就是這支現在的用途，缺的只是能力那兩欄；新增一支等於同一件事兩個入口。repo 裡沒有程式讀它的輸出（審查 07 查過），0.x 升小版號改欄位是這裡本來的規則。
- `-j` 給 agent 用：寫法照 `tools ls -j`（一行一份 JSON）；鍵名照 conf。
- 「純文字／看圖／生圖」三個詞留給介面的三節、直連三支與三個範本的名字用，不拿來當一個模型的等級。
- `llm presets` 不動。

## 條文改前改後與各步升版（llm kernel 現在 0.5.0）

| 步 | 版號 | 改什麼 |
|---|---|---|
| 一 | → 0.6.0 | 第1條 `llm models` 兩欄與 `-j`、出廠範本的三個名字；第3條 `$AOS_LLM_KERNEL` 那句與 namespace 那句 |
| 二甲 | → 0.6.1 | 第3條 `--model` 那行補「就是llm介面第9條的名字」；檔頭 `llm介面 ≥ 0.4.0` |
| 二乙 | → 0.7.0 | 第5條：後面回 2 原樣轉回 |
| 四 | → 0.8.0 | 第1條 `media_out`；第3條回覆的 `media` 原樣轉回；檔頭 `llm介面 ≥ 0.5.0` |

**第1條第一行**：`…收不收圖（沒寫＝不收）…` → `…收不收圖、回不回圖（各寫各的，沒寫＝不）…`（「回不回圖」第四步才進）

**第1條 `llm models` 那行**，改後：

```
        llm models：列出有哪些模型可用，就是能拿來當 --model 的名字，一行一個：名字 TAB 收的種類 TAB 回的種類 TAB 一句話。沒有就寫 - ；文字不列。可讀檔 L/llm/models 的內容跟它一樣。沒有預設模型。
            llm models -j：一行一個JSON：{"name", "media": [收的種類], "media_out": [回的種類], "about"}，可多帶別的鍵。
            兩種都不印上游的真名。
        出廠的fsm原始碼夾用這三個名字：smart-good（只要文字）、smart-and-can-see-image（要收圖）、smart-and-can-draw-image（要回圖）；要給它們用的L就登記這三個。別的名字隨L取。
```

**第3條**

- 圖那一段最後加：`L關在namespace裡（kernel的ns）時，叫的人放圖的夾要列進L的清單，否則算讀不到。`
- 「agent這樣接…」那句後面加：`原始碼夾裡L的根基可以寫成 $AOS_LLM_KERNEL（agent・原始碼第4條）。`
- 第四步加：`後面回覆帶的 "media" 原樣轉回，路徑不改：叫的人要讀得到那個檔（llm介面第11條）。`

**第5條**

- 改前：`L自己不用3；後面回3時原樣轉回（…），回其他非0時一律轉成1。`
- 改後：`L自己不用3；後面回3時原樣轉回（…）；後面回2（叫法不對，改了才會好）也原樣轉回2；回其他非0時一律轉成1。`

## 出廠的 `src/llm` 帶什麼

帶模型 `fake`（現況）；不帶能力名（對不到真模型，指到 `fake` 會讓人以為接好了）；不帶真名、網址、金鑰（安裝佈局第13條）。範例寫在 `doc/agent.md` 一小段，不另開檔。

每台自己的：把 `src/llm` 抄到 `$AOS_HOME` 外、改那份的 `llm/conf.json`、用它起一隻。放哪、起在樹的哪裡這次不定；建議公司這台放 `~/aos9/persist/llm/`、起在 root 底下取名 `llm`（窗口做）。從零的四步與失敗表見 [07](07-從零五步與失敗表.md)。

## 這版不解、只寫明

- namespace：圖一路傳的是路徑（查實 02），關在 namespace 的 llm kernel 看不到 agent 的圖；反方向（agent 關著、讀不到後面那支寫的圖）沒查實，列進第四步的驗法。出廠的不關。
- 換模型要重起 llm kernel（conf 只在起時讀）；換的新模型收的旗標比舊的少時，帶著舊旗標的呼叫會回 2。
- 多隻 llm kernel 各自的名單要自己對齊名字；能力名變多之後要不要別名，他沒問，不做。
