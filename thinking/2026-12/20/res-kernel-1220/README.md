這夾是正式規劃線 res-kernel-1220 的收料：proc 怎麼找到替它管某種資源的 kernel（kernel 一族），只收事實、講清楚題目，不提設計，交給 fable。

# res-kernel-1220：proc 怎麼找到管它資源的 kernel

← [12-20](../README.md)｜簡報 [brief](brief.md)｜前情 [eca-kernel-1219](../../19/eca-kernel-1219/plan.md)、[layers-1219](../../19/layers-1219/README.md)｜進度條目 `eca-kernel`（`wf/progress/doing-eca.json`）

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
