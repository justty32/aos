這夾是正式規劃線 res-kernel-1220 的收料：proc 怎麼找到替它管某種資源的 kernel（kernel 一族）；12-20 他丟掉整套計劃、自己給了 eca kernel 的設計（下面「他的設計」），收料、fable、審只留作紀錄。

# res-kernel-1220：proc 怎麼找到管它資源的 kernel

← [12-20](../README.md)｜簡報 [brief](brief.md)｜規劃 [fable](fable.md)（已作廢）｜審 [review](review.md)（已作廢）｜前情 [eca-kernel-1219](../../19/eca-kernel-1219/plan.md)、[layers-1219](../../19/layers-1219/README.md)｜施工 [eca-slot-1220](../eca-slot-1220/README.md)｜進度條目 `eca-kernel`

## 他的設計（12-20，取代下面整套計劃）

原話：

- 「eca kernel這塊就很簡單，一個eca agent，他的llm那塊，就是跑eca-llm，呼叫方式跟普通的llm執行一樣，普通的llm執行，是往llm kernel那邊扔一個請求，而eca-llm則是往eca-kernel扔。」
- 「eca-kernel 收到請求後想幹嘛就幹嘛，想怎麽做就怎麼做，一開始可以先做發名額。不用考慮那麼多，名額夠的話就返回退出碼0或OK，至於對方要不要遵守，是對方的事。」

意思：agent 的 llm 那行（`agent/save.json` 的 `llm`，用 `agent llm set` 設）就是它的設定。普通 agent 那行寫著 llm kernel 的路徑（`aos req <llm-proxy> llm call …`）；eca agent 那行跑 eca-llm，eca kernel 的路徑也寫在那行裡，eca-llm 往那裡要名額。不讀環境變數、不沿樹往上找；那行沒寫 eca kernel 的 eca 就不算。eca kernel 有名額就回 0，沒有就非 0，對方守不守是對方的事。`AOS_ECA_KERNEL` 整個拿掉。施工見 [eca-slot-1220](../eca-slot-1220/README.md)。

下面「擱置」那段之後的收料、fable 規劃、審查與留他的四題都已作廢，只留作紀錄。

## 他的裁決（12-20 約 13:45）：擱置

「kernel一族這個，一整套計劃都太蠢了，先放着，我晚點來收拾。操。」

這套計劃擱置，他晚點自己來收拾：不派、不追問；下面的收料、fable 規劃、審查與留他的四題只留作紀錄。進度條目 `eca-kernel` 移到暫停（`wf/progress/paused.json`），eca 照舊不帶 `AOS_ECA_KERNEL`。

## 他的話（12-20）

- 「eca-kernel那個也可以，我這邊拋磚引玉：因爲要管的資源很多，所以也有很多種kernel，所以我們不限制怎麼找，但建議少用環境變數，用設定檔或啥的都可以。」
- 窗口把 `AOS_ECA_KERNEL` 放進他的殼時問：「爲啥root kernel要有aos eca kernel」，他選先停、併進 kernel 一族。

## 收到的（詳見 brief）

1. 管資源的 kernel 有：proc kernel、llm kernel（llm-proxy 既是 llm kernel 也是 agent）、eca-kernel（CLI 名額，cpu/mem 只量）、attention、namespace 的 mem/cpu；三個共用 `lib/base/aoslimit.py` 的 `limits.json` 表。
2. 現在全靠環境變數找：`AOS_KERNEL`（kernel 每層自己設）、`AOS_LLM_KERNEL`、`AOS_ECA_KERNEL`、`AOS_USER_KERNEL`（起的人給、一層層往下帶）。沒有任何檔寫「我的 X 歸誰管」，也沒有沿樹往上找。
3. 環境變數的毛病八條：綁在起樹的殼、整棵子樹一律算、沒帶就默默不算、namespace 與畫面的白名單會濾掉、過不了 req、改名後路徑過時、`blueprint read` 看不出綁到誰、被關起來的 proc 連不到。
4. 能放這件事的地方（都還沒放）：`exec --env`、`ns.json`、`meta.json`、`.decl`（舊與新）、原始碼夾的檔（如 `S/agent/llm`、`llm/conf.json` 的先實例後原始碼）。
5. 前例：Unix 環境變數與 `/etc/nsswitch.conf`、XDG、EditorConfig 往上找；cgroups 由系統記、往下繼承；plan9 namespace 由上層建、子樹可 bind 換掉。

## 留給 fable 的題

brief §7 六題；他說「不限制怎麼找」，規劃不能只定一種找法。

## fable 的規劃與審（12-20）

- [fable](fable.md)：規範只定「答案、三種結果、看得見」，不定找法；建議找法是沿路往上找最近的 `kernel/procs/<名>`（attention 已這樣找 user），自己的檔與環境變數當例外；root 什麼都不帶。
- [review](review.md)：框架可用；但把 eca 從「誰問才算」翻成「底下全算」當成已定，連窗口 `main` 也算，eca-kernel 停或滿時窗口會卡；環境變數排在往上找前面會讓外層蓋掉較近的；`none` 撞 `slot: none`。留他四題：綁定放哪、預設誰被算、單一 proc 怎麼豁免、`aos-boot` 要不要丟掉三個變數。
