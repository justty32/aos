線 p9-media-impl-1211 給 fable 的材料：eca 這版改成收圖（使用者第 415 段）要設計補遺，這裡是帶隊整理的事實（12-11）。

# eca 收圖：給 fable 的材料

## 使用者的話

- 第 412 段：fsm agent 出新版規範、加給圖（多媒體）。
- 第 414 段（15:14）：「都按照推薦。eca要圖，那就是給檔案路徑讓他自己讀。」
- 第 415 段（15:35）：題「eca 這版要不要也收圖」答「乙」＝這版就收：把圖的檔案路徑寫進給 Claude Code 的那句話裡，由它自己讀。
- 只定了方法；其餘細節是替他定的。webchat／wca 照原計劃這版不收（回 5）。

## 已經做好的（不改）

- agent 0.8.0 第62～66條已交（commit ae7de1bc5，`proto9/spec/aos/agent/06-給圖.md`）：`--image <絕對路徑>` 收下時抄一份到 `X/agent/media/<內容sha256前16碼>.<副檔名>`（唯讀 0444），history 那一則多 `"media": [{"type":"image","mime","path"(絕對路徑),"name"(原檔名),"bytes"}]`；round 那一項也帶 media；那一則被拿掉才刪檔。一次性 ask 的圖在 `/tmp/aos-media-XXXX/`、問完刪。
- llm介面 0.3.0（`proto9/spec/aos/llm.md`）第3條 media 形狀；第8條「不准偷偷丟掉：交不到就整次不問，非0，說哪一則哪一張」。
- 已交的 eca 0.16.0 第5條、eca-a2a 0.4.0 第8條寫的是「這版不收圖、回 2」（現在要改）。全文：`proto9/spec/aos/eca.md` 第5、6條、`proto9/spec/aos/ext/eca-a2a.md`。
- 原計劃第 5 步（`wf/ws/eca-aos/p9-media-1211/實作計劃.md`）：eca-llm 擋圖回 2；這段要改寫。

## eca 的程式現在怎麼走（`proto9/experiments/agent-1207/`）

- `eca-llm claude|codex|pi [--no-a2a] [--a2a-wait S] [CLI 旗標…]`：agent 的 llm。**只送這一輪的句子**：stdin 有 `round` 就用 round 那幾項，沒有（compact 寫摘要那次）就用 history 最後一則 assistant 之後的 user 則。history 前面的不送——CLI 自己記得對話（claude 用 `--resume <session id>`，id 存在 eca 本體裡）。所以「重送 history」只會發生在同一輪被重跑時（沒問成、ctl retry：同一批 round 項再送一次）。
- 兩條路：
  1. 畫面關著：`claude -p --output-format json <旗標> --resume <sid> --append-system-prompt <system> --mcp-config … --allowedTools mcp__aos`，話走 stdin，多句用空行接起來，有 from 的那句前面加 `[from <根基>] `。沒有本體（一次性、或被擺在 llm kernel 後面）就 `--no-session-persistence`。
  2. 畫面開著（tmux 裡的互動 Claude Code）＋eca-a2a（預設開）：每一句包成一個 `<cross-session-message from="aos-<id>" from-name="<from 或 aos-notify>">\n<話>\n<一行說明>\n</cross-session-message>`，寫進 Claude Code 的收件口（unix socket），等它答完。斜線開頭的句子不投（第8條）。畫面開著而 eca-a2a 關：擋掉回 1。
- 只有圖沒有話：現在 `prompt_of` 的結果是空字串，會先被「nothing to say」擋掉回 2。
- 出廠的 eca-claude 的 llm 行：`eca-llm claude --dangerously-skip-permissions`（使用者那隻是這樣跑；畫面也帶同一串旗標）。沒帶這個旗標時，Claude Code 的 Read 工具讀 cwd 以外的檔要不要問權限，帶隊沒查證；`claude` 有 `--add-dir <夾>` 可以把夾加進可讀範圍。
- codex、pi 兩種 CLI 也在 eca-llm 裡（codex exec 有自己的 `-i/--image <檔>` 旗標；pi 不清楚）。使用者只講 Claude Code。
- 畫面的 cwd 是 `kernel exec --cwd` 給的（使用者那隻是 `~/repo/aos` 或 `$HOME`）；圖在 `<eca 本體>/agent/media/`，通常在 cwd 外。
- eca 關畫面時的自動重跑只認原因含 `the eca screen` 的輪。

## 實測條件（給設計參考）

- 准用真 claude haiku 最多 4 次（`--model haiku`），驗：它真的讀了那張圖、答得出圖的內容（自產色塊圖）。`-p` 那條路不問信任、可在暫存夾跑；畫面那條路要在已信任的夾（`~/repo/aos`），只問唯讀的事。

## 要你定的

1. 路徑怎麼寫進那句話：放哪（話前、話後）、一行長什麼樣、多張圖時、要不要附原檔名與 mime；用本體抄好的那份 `path`。話是空的只有圖時怎麼辦。
2. 畫面關著（`-p`）、畫面開著（a2a 投進收件口）兩條路是不是同一種寫法；畫面開著而 a2a 關時照舊擋。
3. 重跑同一輪時（同一批 round 項再送）怎麼辦；compact 那次（沒有 round、用 history 尾端）帶圖怎麼辦。
4. 檔不在、讀不到時：eca-llm 送之前要不要先查、查不過回多少、怎麼說（llm介面第8條）；CLI 自己讀不到時怎麼辦（這版能不能知道）。
5. 讀檔權限：要不要給 claude 加 `--add-dir <本體>/agent/media`（-p 與畫面兩條路）；沒帶 `--dangerously-skip-permissions` 的 eca 會不會卡。
6. codex、pi：這版也照寫路徑，還是只認 claude、其他回非0。
7. eca 第5條、eca-a2a 第8條的條文改成什麼（取代「這版不收圖」那幾句，含 eca 第5條「之後收圖的做法已定」那行）；eca／eca-a2a 版號（已是 0.16.0、0.4.0 但還沒人用：同版改字，或再升）；llm介面要不要跟著動（例如第8條「交到」包不包括「把路徑交給會自己讀檔的模型」）。
8. 替使用者定的事清單（看得見的標【看得見】）。
