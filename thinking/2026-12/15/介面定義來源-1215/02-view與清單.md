這份是介面定義來源計畫的第二份：`--view <名>` 拿定義做什麼（只當名單）、英文訊息、`normal` 撞名；`$AOS_HOME/iface/` 三版清單逐項、跟 doc/spec 重複的四種做法（12-15，【擬】）。

# --view 拿定義做什麼；iface/ 放什麼

← [入口](README.md)｜上一份 [01-定義與找法](01-定義與找法.md)｜下一份 [03-條文檔案先後](03-條文檔案先後.md)

## --view 拿定義做什麼：只當名單

做法：

1. `--view normal`（或不寫）：照舊，不找。
2. 其他字：先照 p9ft 的字形擋（現成）；再照 [01](01-定義與找法.md) 找定義。
3. 找不到：退 2，什麼都不建、不起。
4. 找到：照舊交給 p9ft 的 `--view <名>=<名>`；哪個節點合，照舊看節點自己的 `meta.json` 的 `"ext"`，沒登記再看同名的夾（`kernel` 看 `kernel/procs`）。找到的那個定義的內容不讀。
5. 找到了但整棵樹沒有節點合：照舊轉述 p9ft 那行 warning、照樣掛、退 0（樹裡現在沒有，不代表名字錯）。

英文訊息【擬】（stderr，開頭照 aos-mount 現成的 `error: aos-mount: `）：

```
error: aos-mount: --view agnet: no interface agnet defined (looked for agnet/ and agnet.md in: /x/defs, /home/u/aos9/home/iface)
error: aos-mount: --view agent: nowhere to look for interface definitions: set AOS_HOME (its iface/ folder) or AOS_IFACE_DEFS (absolute folders split by commas)
error: aos-mount: AOS_IFACE_DEFS: "defs" is not an absolute path (folders split by commas, each an absolute path)
error: aos-mount: AOS_HOME is not an absolute path: <值>
aos-mount: warning: AOS_IFACE_DEFS: /x/defs is not a folder; skipped
aos-mount: warning: /home/u/aos9/home/iface is not a folder; skipped (an install made before it had iface/?)
```

第一行把「找過哪幾個夾」照順序列出來，打錯字的人一眼看得到該去哪看有哪些名字（`ls $AOS_HOME/iface`）。

`--help` 跟著改三處：`--view` 那段寫「Any other word is the name of an interface defined in a folder of AOS_IFACE_DEFS or in $AOS_HOME/iface/ (<name>/ or <name>.md)」；env 那段加 `AOS_IFACE_DEFS`、`AOS_HOME` 多一個用途；`exit 2` 那串加「an interface name not defined」。

### 這個傾向對不對

對，理由三個：

- **他問的是名字從哪來。**「--view所收的介面名是來自於哪裡的」——答案是「來自定義」：名字要在定義裡有，才收。這句話本身不要求「由定義來判誰合」。
- **由定義來量每個節點，現在做不到。** 判法要靠檢查器（介面通用規範第1、4條），檢查器 12-14 他叫全刪了，重寫是開新工作；界面結構線今天也一個 `.exec`／`.iface` 都不放。p9ft 照第 354 段「先看登記、再看夾、不發任何呼叫」；每列一次夾就對每個節點跑一次程式，也會讓掛載很慢。
- **以後接得上。** 等某個定義的夾裡有了 `.iface`，再談「有檢查器的就用它量、沒有的照登記」；那時改的是 p9ft 的 `fits`，找定義這段不用動。

更貼近他那句話的另一個讀法（只記，不推薦這次做）：第 504 段「只看kernel界面，那你對我來說就是kernel」——view 就是「拿一個介面去看」，最終應該是定義說了算。這是上面第三點的方向，不是這次的範圍。

### `normal` 撞名

【擬】`normal` 照舊是保留字：`--view normal` 永遠是整棵不篩，**不去找定義**；哪個夾裡有 `normal.md` 或 `normal/` 也不管、不警告。`--help` 現成那句「An interface called normal cannot be picked here.」留著。理由：他說「normal同樣預設是有的，可以不寫」，不寫就等於 normal，不能讓一個夾裡多一個檔就改掉預設的行為。要選叫 normal 的介面，直接用 `lib/p9ft/p9ft --view x=normal`。規範裡現在沒有叫 normal 的介面。

## $AOS_HOME/iface/ 放什麼

### 三版清單

每一項都是相對連結，指到同一棵裡 `doc/spec/` 的那份（做法見下一節，題 2）。大小是連結本身；後面括號是它指到的規範多大（不帶 `map.md`）。

**四個（推薦）**

| 項 | 是檔還是夾 | 大小 | 從哪來 | 為什麼放 |
|---|---|---|---|---|
| `iface/agent` → `../doc/spec/agent` | 連到夾 | 17 bytes（指到的 87 KB） | `proto9/spec/aos/agent/` | install 的 `src/eca-claude`、`src/human` 起來都登記 `agent` |
| `iface/eca` → `../doc/spec/eca` | 連到夾 | 15 bytes（18 KB） | `proto9/spec/aos/eca/` | `src/eca-claude` 登記 `eca`；公司這台的樹有 9 個 |
| `iface/kernel` → `../doc/spec/kernel` | 連到夾 | 18 bytes（29 KB） | `proto9/spec/aos/kernel/` | 每個根、`src/kernel` 起的都是（看 `kernel/procs/` 夾） |
| `iface/webchat.md` → `../doc/spec/webchat.md` | 連到檔 | 22 bytes（12 KB） | `proto9/spec/aos/webchat.md` | install 裝 `bin/webchat`，起出來的節點有 `webchat/` 夾；公司這台的樹現在有一個（`webchat-maigpt`） |

合起來：一個夾加四個連結。`--view` 收這四個名字。

**三個（最少）**：上表去掉 `webchat.md`。只留 install 自己 `src/` 裡那幾個原始碼夾起得出來的。

**七個（完整）**：四個再加 `iface/wca.md`（13 KB）、`iface/llm`（17 KB）、`iface/proc`（11 KB）。wca 的原始碼夾 `defs/wca` 還在原型裡、install 沒裝；llm kernel 的原始碼夾有裝但公司這台的樹沒起；proc 是每個節點的底，卻沒人登記、也沒有 `proc/` 夾，`--view proc` 永遠是空的。

不列的（規範裡有，但不是節點會「是」的東西）：base、iface、req、ext-common、tooldef、hook、home、aos-cmd，和各子領域底下的擴充（goal、mail…）。tooldef 量的是工具不是節點；擴充登記在 `X/agent/meta.json`，`--view` 看不到。

推薦四個的理由：「不要塞太多」，又不讓公司這台現在就有的節點選不到。以後 wca 裝進 install，那時再列一次給他確認（每多一個都是往 `$AOS_HOME` 加東西）；等不及的人自己設 `AOS_IFACE_DEFS`（例如指到 repo 的 `proto9/spec/aos`，裡面全部的名字都算）。

### 跟 doc/spec 重複（題 2，他裁）

| 做法 | 後果 |
|---|---|
| **甲：連結到 doc/spec 那份（推薦）** | 零重複；`iface/` 只有幾個連結；讀 `iface/agent` 就是讀規範全文，跟 agent 讀的 `doc/spec/agent` 是同一份。以後 `spec/aos/<名>/` 有了 `.iface`，跟著 doc/spec 一起進來，install 不用多改。代價：doc/spec 是本體、`iface/` 只是名單，拿掉 doc/spec 這幾個連結就斷（install 是整棵一起裝，不會只拿掉一半） |
| 乙：整份再抄一份 | 四個約 146 KB 的字兩份；跟「不要塞太多」相反 |
| 丙：只抄入口（`README.md` 或那一個 `.md`） | 小；但入口裡指到分件的連結（例如 agent 的 `01-對話-ctl-history.md`）會斷，定義只剩一半；夾還會變成檔，樣子跟 spec 對不上 |
| 丁：從 doc/spec 拿掉、搬進 iface/ | doc/spec 的入口一覽（`doc/spec/README.md` 的 `[agent/](agent/README.md)` 那些）會斷，agent 照系統提示（`system.md`：「then the specs in $AOS_HOME/doc/spec/」）讀 doc/spec 時找不到這幾份規範。不推薦，不放進選項框 |

選甲時，install 的連結**不寫死是夾還是檔**：清單只寫名字（`agent eca kernel webchat`），install 看 `doc/spec/<名>/` 在就連夾、不然看 `doc/spec/<名>.md`、都不在就 `die`。他正在親手整理 `spec/aos`，`webchat.md` 哪天變成 `webchat/`，install 不用跟著改。

界面結構線的計畫（[03](../界面結構施工-1215/03-speccheck-install-exec.md) 最後一段）只記了「等第一個 `.exec`／`.iface` 出現時整夾抄到 `$AOS_HOME/iface/<短名字>/`」，那是還沒做、他沒裁的備忘；選甲就不用另外抄。兩邊都會碰到的同一個坑：`.exec` 若是連到夾外實作的連結，抄進 doc/spec 時要改指到 `$AOS_HOME` 裡那份——那時由放 `.exec` 的那條線處理。
