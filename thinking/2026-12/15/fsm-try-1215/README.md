這檔是線 fsm-try-1215 的試用紀錄入口：在暫存區起 fsm agent（經本機 LiteLLM proxy 打 `chatgpt-gpt-astra`）逐項試，重點是給圖；只試只記，程式沒動。

依據：使用者 12-15「gpt astra 隨你用」「fsm agent去多試試看，尤其是多媒體那塊」。12-15 13:53～14:10，公司 WSL。指令與輸出在 [細節.md](細節.md)。

## 先講結論

- **「多媒體」的讀法對**：repo 裡 agent 的多媒體只有 12-11 的「給圖」（agent 第62～66條、llm 第3、8條、`agentmedia.py`、`oailib.py`）。規範與程式都只認 png、jpeg、gif、webp 四種圖；音訊、PDF、影片、SVG 沒有任何一條路（`--image` 一律回 2）。模型回圖這版不理（llm 第7條、agent 第66條末句）。同一天另有一條線 `gpt-image-1215` 在查「叫 gpt 生圖」，那是另一件事，這次沒試。
- **模型**：`chatgpt-gpt-astra`（proxy 上還有 `chatgpt-gpt-6-astra` 與 `-low`～`-max` 變體，沒用）。
- **模型呼叫約 65 次**（帳上 58，加一次性 ask、curl、在 proxy 被拒的）。
- **給圖能用到哪**：小圖、一句到 8 張、四種格式、只有圖沒字、重起後、壓縮後留下的、一次性 ask，**全都對**；模型認得出顏色、數字、英文字、形狀、個數（5 圓 2 方、`Q7X2`）。**壞在「agent 收了、模型不收」的圖**：像素太大或內容壞的圖會卡住整隻 agent（毛病 1）。信不能帶圖、工具讀不回圖（照規範）。

## 結論表

| # | 項目 | 結果 |
|---|---|---|
| 1 | 起 agent、`ask`／`say`＋`listen`／`chat`、history、status、tokens | 過（用量指令叫 `agent tokens`，沒有 `agent usage`） |
| 2a | 工具 `now`、`read_file`、一輪連叫兩支 | 過（模型一次發兩個 call） |
| 2b | 工具出錯（讀不存在的檔、寫 cwd 外） | 過（模型照實轉述錯誤） |
| 2c | 兩隻 fsm agent 互寄信 | 過（寄、通知、`mail_show`、回信、對方收） |
| 3a | 一張小圖（png／jpeg／gif／webp）、一句 3 張、一句 8 張 | 過 |
| 3b | 超過上限（5 MiB、9 張）、svg、pdf、wav、假 png、相對路徑、網址、讀不到、`chat --image` 等 | 過（都回 2、整句不收、說明清楚） |
| 3c | png 改名 .txt | 過（看檔頭） |
| 3d | 只有圖沒有字 | 過 |
| 3e | 像素超大（8000×8000，檔只 221 KB）、檔頭對但截斷的 png | **毛病 1** |
| 3f | 原檔在收下後刪掉 | 過（用的是抄本） |
| 3g | agent 夾裡的抄本被刪 | **毛病 2** |
| 3h | `kernel kill`／`start`、整棵 `aos-shutdown`／`aos-boot` 後問舊圖 | 過 |
| 3i | `compact -k 2` 後：被換掉那段的圖清掉、留下那幾則的圖照留，摘要記得圖裡的字 | 過 |
| 3j | `history ls`／`ls -j`／`append --image`（assistant 帶圖回 2）、`history rm` 後清抄本 | 過 |
| 3k | hook：`received` 事件帶 `media`；`before_received -b` 擋 gif，抄本不留 | 過 |
| 3l | 一次性 `aos exec <原始碼夾> agent ask --image` | 過（暫存夾問完就刪） |
| 3m | 圖在信裡 | 不支援（`mail send` 沒 `--image`） |
| 3n | 圖由工具讀回來 | 不支援（`read_file` 回 NotText；只准 user 那則帶圖） |
| 3o | 動態 gif | 只看第一格 |
| 3p | `--fresh`：舊圖不再送、`compact` 回 nothing to compact | 過 |
| 3q | 圖每輪整份重送的花費 | **毛病 6**（觀察） |
| 4a | 自動壓縮（`builtin/compact_auto` 掛 `llm`、門檻 4200）、壓完還記得 | 過，但 **毛病 5** |
| 4b | goal、timer、hook（`before_tool -b` 擋寫檔） | 過（timer 的目標要寫可執行檔，見毛病 8） |
| 5a | proxy 連不上（錯的埠） | 過，但慢（**毛病 7**） |
| 5b | 模型名寫錯／不在白名單／沒給 `--model` | 過（400 原文、白名單說明、怎麼查） |
| 5c | `agent llm timeout 2` 逾時 | 過（殺掉、回 3、話留著） |
| 5d | 回應被截斷 | **沒能觸發**（毛病 4） |
| 5e | 超過 context 上限 | 沒試（要灌二十萬 token，太花額度） |

## 毛病（照嚴重度）

1. **高｜agent 收了、模型不收的圖會卡住整隻 agent，還讓 proxy 的模型冷卻**。agent 只看檔頭與位元組數（`agentmedia.py:30-50` `check_one`），不看像素數、不解碼。8000×8000 的 png（221 KB）上游回「62500 patches，超過 30000」；截斷的 png 回「could not parse image」。照第66條那句留在 history，之後每一句都連它一起送、每次失敗，直到 `ctl cancel`。而且第一次被拒後 proxy 把 `chatgpt-gpt-astra` 打進冷卻，下一次請求（不管哪隻、誰）拿到 429「No deployments available, try again in 5 seconds」。重現見細節 3e。
2. **中｜抄本不見了，提示叫人 `ctl cancel`，但沒用**。刪掉 `X/agent/media/` 裡一張，之後每句都回 3「cannot send the picture of history entry 1」，提示（`agentbase.py:117` 起那段）只說 `ctl cancel`；cancel 後再問照樣失敗，要 `history rm` 帶那張圖的**每一則**，錯誤一次只報第一則（`oailib.py:31-33`），同一張圖被三則共用就要試三次。
3. **中｜proxy 用 HTTP 200 回錯誤時，litellm 說「not a chat completions reply」**（`llm/litellm:130-134`），看不出是上游拒圖，要讀後面的 JSON 才懂。
4. **中｜回應被截斷時 agent 不知道**：`oailib.from_reply`（`oailib.py:92-104`）不看 `finish_reason`，截斷的半句當成最後答案。而 `--max-tokens`（送成 `max_tokens`，`llm/litellm:118-119`）這個 proxy＋astra 不理（直接 curl 試 `max_completion_tokens` 也不理，20 上限回了 159），所以截斷這次造不出來，是看程式推的。
5. **中低｜自動壓縮每一輪都壓一次**：`compact_auto` 叫 `agent compact` 不帶 `-k`，預設留 6 則（`agentcompact.py:63`）；留下的 6 則本身就超過門檻時，每一輪都多一次寫摘要的模型呼叫（c1：6 問 + 3 壓）。
6. **低（觀察）｜history 裡的圖每輪整份重送**：一則 8 張 4.3 MB 雜訊圖＝17,801 input tokens，之後每句再付一次，直到壓掉或 `history rm`；`--fresh` 可避。照第63條是設計。
7. **低｜錯的埠等滿 120 秒才回**：這台 WSL 對沒人聽的埠不馬上拒絕，litellm `--timeout` 預設 120（`llm/litellm:86`）。環境性。
8. **低｜一次性 timer 失敗後無聲消失**：目標寫成 agent 的根（我用錯，規範要可執行檔），到點失敗、`timer ls` 就沒了；沒 `--log`、沒掛 `timer_failed` hook 就看不到原因。
9. **低（觀察）｜模型看不到原檔名**：`oailib.user_content` 不送 `name`，說「red.png 那張」它對不上。

## 怎麼起一隻 fsm agent（最短步驟）

```sh
# 0. proxy 開著：curl -s localhost:4000/v1/models 看得到 chatgpt-gpt-astra
# 1. 照出廠的 eca-claude 抄一份原始碼夾到 $AOS_HOME 外面（裡面的相對連結要換成絕對）
S=~/my-fsm; cp -a $AOS_HOME/src/eca-claude $S; rm -rf $S/eca
for t in $AOS_HOME/src/eca-claude/agent/tools/* $AOS_HOME/src/eca-claude/agent/hooks/new_mail/notify/* $AOS_HOME/src/eca-claude/.exec; do
  ln -sfn "$(readlink -f "$t")" "$S/${t#$AOS_HOME/src/eca-claude/}"; done
# 2. 換腦、拿掉 eca
echo '{"ext": ["agent"]}' > $S/meta.json
echo '{"ext": ["goal", "compact", "tools-call", "llm-self"]}' > $S/agent/meta.json
echo "$AOS_HOME/lib/agent-1207/llm/litellm --model chatgpt-gpt-astra" > $S/agent/llm
head -8 $AOS_HOME/src/eca-claude/agent/system.md > $S/agent/system.md   # 去掉講 eca 的兩段
# 3. 起、問
aos req <根> kernel exec --name f1 --cwd <工作夾> $S
aos req <根>/kernel/procs/f1 agent ask 'hi'
aos req <根>/kernel/procs/f1 agent ask --image "$(realpath a.png)" '這是什麼'
```

跑著的 agent 換腦：`agent llm set <litellm 路徑> --model chatgpt-gpt-astra`。自動壓縮：`agent hook llm add $AOS_HOME/lib/agent-1207/builtin/compact_auto`，門檻寫進 `X/agent/compact_at`（預設 100000）。出廠 `src/` 沒有 fsm 原始碼夾，所以第 1 步要自己抄。

## 收尾

暫存樹 `~/.aos/scratch/fsm-try-1215/` 已停、沒有殘留行程、留著；活樹行程前後一樣（35 個）。
