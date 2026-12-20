portable 規範（proto9/spec/proc/portable/，散文＋decl v2）寫好，程式跟上：存檔路徑寫成 $AOS_HOME/…、指進安裝的 .exec 改成 mapping＋小程式、出廠原始碼夾 cp -r 出去就能跑（新人擋路 3）；搬家測試 portable-move 過；updatable 還沒開始。

# portable-1220：proc/portable 規範與程式

← [12-20](../README.md)｜進度 portable-updatable｜背景 [portable-updatable-1218](../../18/portable-updatable-1218.md)、[ideas-plan review](../ideas-plan-1220/review.md)

依據：他 12-20「點子清單能派就派，剩下都按推薦，portable就用檢查。」；12-18 認的 rpath 方向；12-17 裁的「兩塊都是」與名字 proc/portable/。

## 規範說什麼（英文頁為正）

- portable＝過得了這夾的 requires；沒有標記、沒有 mask。只保證同一台：安裝搬、樹搬或改名、X 在 kernel 裡改名；搬法是停樹、mv、設 AOS_HOME、起樹。
- 存檔裡的路徑在 $AOS_HOME 底下就寫 `$AOS_HOME/…`，讀時換開；AOS_HOME 沒設就不起、檔不動。
- X 自己那份（不含底下各隻的本體）沒有指進安裝的絕對連結、沒有跑出去的相對連結。要跑安裝裡的程式：夾的 meta 寫 `mapping`（base 現成的規則），規範釘死路徑的檔（`agent/mail/.exec`、`eca/.exec`）放一支讀 AOS_HOME 的小程式。原始碼夾也一樣。
- 帶不走的列表：env 值、樹外的 cwd、eca 背後 CLI 的對話、webchat 頁、信裡的地址。

## 我定的（照前例或推薦，沒問他）

1. 一夾不拆（fable 推薦）；以後要拆，decl 能 sub-check，不破東西。
2. .exec 用 base 現成的 `mapping` 加小程式成對，不用新名字：程式靠 AOS_OBJ 找自己（`obj_of_self` 不用改）；跑的那一刻才讀 AOS_HOME，就是 ld.so。
3. 出廠原始碼夾的工具、hook 也改成小程式（工具是檔的寫法）。代價：讀 tooldef 要起一支程式；`aoscaller.run_capture` 等待改成從 1 ms 起跳，比改前還快。
4. 比對照字面（normpath，不 realpath），照 12-15 home-ref 計畫；另外把 proc hook 的 target 與 `--ns` 清單檔也收進來。
5. 探針用 proc 的 `state`（寫法指南：用上層的探針）。所以 `X/agent`、`X/llm` 這種面向夾也合。

## 驗了什麼

- `proto9/test/run`（暫存 home，工作樹全部疊上）：1974 過、0 不過（fit 1564、fit-test 191、portable-move 26）。portable 合 34 隻跑著的物件；folder、stopped、source、home、peer 與三隻故意壞的 port-bad* 不合。
- 新 harness `portable-move`：停樹、mv home 與樹、換 AOS_HOME 起樹，每隻都醒、工具 hook timer llm 照常、信投進睡著的那隻、舊路徑一處都不剩；cp -r 出廠 human、fsm-text 到外面起得來；AOS_HOME 沒設時 registry 一位元組不動。
- 暫存的 `scratch up --overlay-changed` 碰到「連結改成檔」會放錯地方；這次用線自己的腳本繞過（沒改 wf/tools/scratch）。

## updatable 要從 portable 拿的

- 三方比對的底（「原本那份」）也要用 `$AOS_HOME/…` 寫，換安裝路徑才不會被當成改過。
- 原始碼夾的工具、hook、.exec 都是小程式，指向安裝裡的同一名字；換版時它們不用動，變的是安裝裡的程式。
- 存檔讀不懂（AOS_HOME 沒設）是「不起、檔不動」；updatable 的版本握手照同一個樣子：讀不懂就停，說哪一版。

## 還開著

- 「自己找得回」只做到靠 kernel 的名單；本體夾自己記怎麼起（像 systemd unit）沒做，要他定要不要。
- 活樹換版後要看的，寫在進度 next-reinstall。
