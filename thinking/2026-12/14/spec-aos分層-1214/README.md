計畫（只擬、還沒動檔）：把 `proto9/spec/aos/` 整理成「領域／子領域／擴充」三層（使用者 12-14 第 683 段，例 `aos/agent/goal`），列新樹、新名字、連結與程式的影響、要他定的題。

← [2026-12-14](../README.md)

線：spec-aos-tree-1214。依據：第 683 段「proto9/spec/aos底下，派opus去整理，弄成領域/子領域/擴充這樣的方式，也就是aos/agent/goal這樣的」；第 680、684 段（連結斷了就先斷著，不修）；第 585 段（新名字要先寫進計畫、別的 agent 審過才動）。

## 一句話結論

`proto9/spec/aos/` 這夾本身就是「領域 aos」；第二層是子領域（proc、kernel、agent、eca、wca、webchat、llm、iface）與全領域共用的通用規範；第三層是子領域底下的東西（擴充、子領域的子領域）。**只搬 16 項（其中 2 項是分件夾），不改檔名、不拆不併；沒有新造的字**，只多三個夾 `eca/`、`llm/`、`iface/`（都是現成的系列名），`ext/` 搬空後拿掉。主文照這夾現在的樣子放在 `agent.md`，跟 `agent/` 並排。

## 怎麼分層（讀法）

- **第一層＝領域 aos**：就是 `proto9/spec/aos/` 這夾。全領域都要守或會用到的通用規範直接放這一層（`base`、`req`、`iface`、`ext-common`、`tooldef`、`hook`），還有安裝佈局 `home`、工具包 `aos-cmd`、兩份已拿掉的空殼。
- **第二層＝子領域**：照各檔檔頭的「領域爲X」與跑起來時的樣子（擴充通用規範第1、5、6條：X 這一級帶 agent、kernel、eca…，每一級有自己的 `meta.json`）。檔頭寫「領域爲 agent／kernel／eca／wca／webchat／llm／iface」的各成一個子領域；proc 是每個東西的底（「本身是一個aos proc」），也算一個。
- **第三層＝子領域底下的**：擴充（goal、compact…）與子領域的子領域（timer、mail）。使用者第 420 段說「擴充與子領域在概念上是同一種東西」，所以放同一層；mail 留在 agent 底下照第 307 段（「讓mail保持在agent子領域中」），timer 照它自己的檔頭（「agent 的子領域 timer」）。
- 子領域底下沒有東西的（tooldef、hook、wca、webchat、req…）維持一個 `<名>.md`，不為了一致硬開一個只有一個檔的夾。

## 一、新樹（舊路徑 → 新路徑）

路徑都從 `proto9/spec/aos/` 算。「不動」＝路徑不變。

```
proto9/spec/aos/                         領域 aos
├── README.md                            不動（內容照新樹改「檔案一覽」，見第二節）
├── base.md   base/01-概念.md 02-呼叫.md 02-操作.md 03-版本號.md      不動（基礎通用規範）
├── req.md                               不動（請求規範）
├── ext-common.md                        不動（擴充通用規範）
├── tooldef.md                           不動
├── hook.md                              不動（hook介面）
├── iface.md                             不動（介面通用規範，也是子領域 iface 的主文）
├── iface/                               新夾
│   ├── iface-check.md                   ← iface-check.md
│   └── iface-check/01-定位與check.md 02-規則與kind.md   ← iface-check/（整夾）
├── proc.md   proc/01-stop-pause.md 02-log與歸proc.md   不動
├── kernel.md                            不動
├── kernel/
│   ├── 01-exec-kill-add.md … 05-rename.md   不動（kernel 的分件）
│   └── as-kernel.md                     ← ext/as-kernel.md
├── agent.md                             不動（agent・執行中的本體的入口）
├── agent/
│   ├── 01-對話-ctl-history.md … 07-llm上限.md   不動（本體的分件）
│   ├── agent-src.md                     ← agent-src.md
│   ├── timer.md                         ← timer.md
│   ├── mail.md                          ← mail.md
│   ├── mail/01-寄件人與投遞.md 02-號碼寄讀與事件.md   ← mail/（整夾）
│   ├── goal.md                          ← ext/goal.md
│   ├── compact.md                       ← ext/compact.md
│   ├── tools-call.md                    ← ext/tools-call.md
│   ├── llm-self.md                      ← ext/llm-self.md
│   └── aos-mcp.md                       ← ext/aos-mcp.md
├── eca.md                               不動
├── eca/                                 新夾
│   └── eca-a2a.md                       ← ext/eca-a2a.md
├── wca.md                               不動
├── webchat.md                           不動
├── llm.md                               不動（llm介面，也是子領域 llm 的主文）
├── llm/                                 新夾
│   ├── llm-kernel.md                    ← llm-kernel.md
│   └── llm-kernel/01-定位與模型名單.md 02-金鑰-用量-hook.md   ← llm-kernel/（整夾）
├── home.md                              不動（安裝佈局；install 會抄它，不能搬）
├── aos-cmd.md                           不動（aos指令，工具包）
├── user.md   tool-shell.md              不動（已拿掉的空殼）
├── map/                                 整夾不動（見第三節）
└── ext/                                 拿掉：七個擴充搬走後只剩 ext/README.md，刪它（它的表 README.md 本來就有一份）
```

第二層從 32 項變 26 項。三層以內；只有三份分件（`agent/mail/`、`llm/llm-kernel/`、`iface/iface-check/`）的分件檔在路徑上是第四層，見第六節第 3 題。

搬移清單（給施工的線直接用，`舊<TAB>新`，資料夾整夾搬）：

```
agent-src.md	agent/agent-src.md
timer.md	agent/timer.md
mail.md	agent/mail.md
mail	agent/mail
ext/goal.md	agent/goal.md
ext/compact.md	agent/compact.md
ext/tools-call.md	agent/tools-call.md
ext/llm-self.md	agent/llm-self.md
ext/aos-mcp.md	agent/aos-mcp.md
ext/as-kernel.md	kernel/as-kernel.md
ext/eca-a2a.md	eca/eca-a2a.md
llm-kernel.md	llm/llm-kernel.md
llm-kernel	llm/llm-kernel
iface-check.md	iface/iface-check.md
iface-check	iface/iface-check
ext/README.md	（刪）
```

### 新名字（第 585 段要審的）

沒有新造的字；出現在他眼前、以前沒有的路徑只有這三個夾，都用現成的系列名：

| 新名字 | 放什麼 | 為什麼用這個字 |
|---|---|---|
| `iface/` | 介面檢查程式（`iface-check.md` 與它的分件） | 介面檢查程式的檔頭寫「領域爲iface」；`iface.md` 已經是這個字 |
| `eca/` | eca 的擴充 eca-a2a | eca 的檔頭寫「領域爲eca」，擴充通用規範第1條「X eca ext …：eca那一級的擴充」 |
| `llm/` | llm kernel（`llm-kernel.md` 與它的分件） | llm kernel 的檔頭寫「領域爲llm」；`llm.md` 已經是這個字 |

拿掉的名字：`ext/`（擴充改放到各自的子領域底下）。檔名一個都不改（例如 `agent/agent-src.md` 不改成 `agent/src.md`，少一個要審的新字）。

### 各檔歸哪一層、為什麼

| 項 | 放哪 | 理由 |
|---|---|---|
| base、req、ext-common、tooldef、hook | 第二層的檔 | 通用規範／介面：好幾個子領域的檔頭都列它（誰需要誰見 README.md），不屬於哪一個子領域 |
| iface＋iface-check | `iface.md`＋`iface/` | iface 是通用規範，介面檢查程式「領域爲iface」，放它底下 |
| proc | 第二層，`proc.md`＋`proc/`（分件） | 每個東西都是一個 proc；沒有擴充 |
| kernel＋as-kernel | `kernel.md`＋`kernel/` | as-kernel 是「X這一級多帶的平級領域kernel」（第 314 段），講的就是 kernel 這個領域怎麼帶上；連帶解掉洞 232 的一半（「搬出 ext/」），改不改名那一半不動 |
| agent＋agent-src、timer、mail、goal、compact、tools-call、llm-self、aos-mcp | `agent.md`＋`agent/` | 五個擴充本來就是 agent 的擴充（ext/README.md 那句）；timer、mail 是 agent 的子領域（第 307 段、timer 檔頭）；agent-src 是 agent 的另一半（原始碼） |
| eca＋eca-a2a | `eca.md`＋`eca/` | eca-a2a 是 eca 的擴充；eca 放第二層的理由見第六節第 1 題 |
| wca、webchat | 第二層的檔 | 各自「領域爲wca／webchat」，底下沒有擴充（wca 第17條：這版還沒有） |
| llm＋llm-kernel | `llm.md`＋`llm/` | llm kernel「領域爲llm」 |
| home、aos-cmd | 第二層的檔 | 不是哪個子領域的；`home.md` 被 install 抄，搬了會壞 |
| user、tool-shell | 第二層的檔 | 已拿掉的空殼，原地留著 |

## 二、每個夾怎麼進

- **主文放 `<名>.md`，跟 `<名>/` 並排**（`agent.md`＋`agent/`、`kernel.md`＋`kernel/`、`eca.md`＋`eca/`…），不改成 `agent/README.md`。理由：
  1. 這夾現在就是這個樣子（`agent.md`＋`agent/`、`kernel.md`＋`kernel/`、`base.md`＋`base/`），`wf/tools/index_gen.py` 也認「同名 `夾.md` 的分檔夾」當那一夾的說明；
  2. 七份主文不用搬，主文連到自己分件的連結、外面連到主文的連結都不斷（改成 README 的做法，斷的連結從 70 條變 164 條，見第四節）；
  3. `proto9/` 不在 index_gen 的範圍，這些夾不會因為沒有 README.md 被報。
- 第三層有分件的（`agent/mail.md`＋`agent/mail/`）照同一個樣子。
- 新夾 `iface/`、`eca/`、`llm/` 旁邊都已經有同名 `.md`（`iface.md`、`eca.md`、`llm.md`），由它進；不另寫 README.md。
- **README.md 要改的**（這是入口的內容，不算修連結）：第一行（「擴充在 `ext/`」改成「擴充放在各子領域的夾裡」）；「檔案一覽」照新樹重排成「通用規範／子領域（每個子領域一列，底下的擴充、子領域跟在後面）」，版號、需要照各檔頭抄（不改任何版號）；把 ext/README.md 那段「每一級帶了哪幾個看擴充通用規範、agent 的見 agent・原始碼第7條、eca 的見 eca 第11條、wca 見 wca 第17條」搬進來；「誰需要誰」不用改（寫的是系列名，不是路徑）。
- **各檔第一行那句**：講到自己在 `ext/` 的要改（現在只有 `agent.md` 第一行「在 ext/」）。只改那一句、不動條文，所以不升版號（README 規矩：升版號的是改條文）。
- `_index.json` 不用管：`proto9/` 不在 index_gen 的範圍，這夾現在也沒有。

## 三、拆與併

- **不拆、不併**：16 項都是原樣搬。沒有哪個檔同時講兩個子領域到要拆的程度（agent.md 的分件 05 講「接上 timer、mail、ext」，那是 agent 本體這一邊的條文，留著）。
- **`ext/README.md` 刪掉**：內容跟 README.md 的擴充表重複，多出的一段搬進 README.md（見上）。這是刪檔，算在這份計畫裡請他點頭。
- **`map/` 整夾不動**：`map/` 照系列名取檔名（`map/timer.md`、`map/ext-goal…`），不照路徑；搬了只會多斷連結。`map/` 裡寫著 `ext/goal.md` 這類舊路徑的小標題（`map/agent/03`、`04`）先不改，跟斷掉的連結一樣先放著。`map/agent/03-拿不準與需要.md` 第 10 項（洞 232）可以順手刪掉「搬出 ext/」半句，只留「改不改名」——要不要做由施工的線照 README 規矩判斷，不是這次必做。

## 四、連結的影響（只記數字，照第 684 段不修）

數法：掃 `git ls-files` 的 `.md`、`.html`，取所有相對連結，用上面的搬移清單模擬搬完後還指不指得到（2026-12-14 晚的工作樹）。

| 從哪連 | 連到或連出這夾的連結 | 搬完會斷 | 會斷的在哪 |
|---|---|---|---|
| 這夾裡面 | 533 | 70 | README.md 13（改「檔案一覽」時一起換掉）、ext/README.md 8（檔刪掉）、map/ 下 48、agent-src.md 1 |
| 外面（不含 thinking 與原話） | 87 | 29 | `proto9/experiments/agent-1207/README.md` 18、`…/docs/各輪紀錄.md` 8、`proto9/tool/README.md`、`proto9/tool/lualib/README.md`、`proto9/tool/tg/README.md` 各 1 |
| thinking | 19 | 2 | 舊的討論紀錄 |
| 原話 | 12 | 0 | — |

對照：主文改成 `<名>/README.md` 的做法，會斷 164（裡面）＋55（外面）＋4（thinking）。

**不修**（第 680、684 段）。以後他要修，一次就修得完：`python3 wf/tools/fix_moved_links.py --root <repo> --prefix proto9/spec/aos moves.tsv`（先不帶 `--apply` 看），`moves.tsv` 就是第一節那份清單（刪的那列拿掉）；它會連搬走的檔自己裡面的相對連結一起重算，指到 archive 的只列不改。

## 五、讀規範路徑的程式

grep `proto9/` 裡所有非 `.md` 的檔找 `spec/aos`、`"spec", "aos"`：

| 程式 | 讀什麼 | 搬完 |
|---|---|---|
| `proto9/install/install` 第 197 行 | `cp proto9/spec/aos/home.md → $AOS_HOME/doc/home.md` | **不壞**：`home.md` 不搬（另一條線正在改這支，本計畫不碰它） |
| `proto9/tool/speccheck/`（規範檢查，只讀） | `model.py` 的 `_find` 只看夾的頂層與 `ext/`；`c_versions.py` 讀 `README.md`、`ext/README.md` 的表；`c_map.py` 認 `map/ext-<短名>.md` 對 `ext/<短名>`；`names.tsv` 的說明寫 `ext/compact` | **會亂報**：在抄出的複本照清單搬完跑，error 從 68 變 205（版號表 17、需要 11、條號 47——把 `agent/timer.md` 這些當成 agent 的分件、重號——、連結多 62；另有 map 孤兒 8 條 warning）。沒有別的程式叫它，不會讓別的東西壞 |
| `proto9/py/iface-check`、`ifacejudge.py` | 只有註解寫 `spec/aos/iface-check.md`、`iface.md` | 不壞（工作樹裡 `proto9/py/` 正被別的線刪） |
| `proto9/experiments/agent-1207/agentwca.py` | 註解寫 `spec/aos/wca.md` | 不壞（wca.md 不搬） |
| `proto9/install/guide/aos9-使用指南.html` | 內文寫 `spec/aos/aos-cmd.md` | 不壞（不搬） |
| `proto9/tool/quotes/` | 只讀 `spec/aos-原話*` | 不相干 |
| `iface-check`、`layout-check` | 檢查的是跑著的東西的佈局（`X/agent/…`），不讀規範夾 | 不相干 |

`wf/tools/` 沒有寫死這夾路徑的程式。

**speccheck 怎麼辦**：跟搬檔同一個 commit 改它認新樹，約 30～40 行——`_find` 往下走各子領域夾：一個 `.md` 前 15 行有 `aos <名> x.y.z` 檔頭的就是一份規範，`<名>.md` 旁同名夾裡**沒有自己檔頭**的才算它的分件；規範的代號用檔名（`goal`、`timer`、`as-kernel`，不帶夾），所以 `names.tsv`、`allow-dup.tsv`（只寫 `base/01-概念.md`，不搬）、`map/` 的對檔照舊；`c_map` 的 `ext-<短名>` 對到短名；`c_versions` 的表檔只剩 `README.md`。另外：第 680 段「測試連結斷掉與否的程式也刪掉」——speccheck 的 `links` 那類就是在測連結；要不要連它一起拿掉，由派這條線的窗口照第 680 段的範圍判斷，本計畫只保證搬完它不亂報別的類。

## 六、要問使用者的（三題，各附推薦）

1. **eca、wca 放第二層（跟 agent 並排），還是放進 `agent/` 底下？** 推薦**第二層**：跑起來時 eca 是 X 這一級的一個領域（擴充通用規範第1條「X eca ext …」、第7條原始碼夾最上層清單寫 eca），它自己還有擴充 eca-a2a；放進 agent/ 底下，eca-a2a 就變第四層。缺點是「eca 承繼 agent 規範」這層關係在目錄上看不出來（檔頭照舊寫著）。
2. **通用規範（base、req、iface、ext-common、tooldef、hook）直接放在 aos 這一層，還是收進一個新夾？** 推薦**直接放在 aos 這一層**：它們是「領域 aos 自己的規矩」，放這層剛好；收進新夾要取一個新名字（例如 `common/`），還多斷一批連結。
3. **分件（`agent/mail/01-…`、`llm/llm-kernel/01-…`、`iface/iface-check/01-…`）在路徑上多一層，算不算超過三層？** 推薦**不算**：分件是一份規範切成幾片（同一個版號、同一個入口），照這夾現在 `x.md`＋`x/` 的樣子放；另一條路是把這三份的分件併回一個檔（mail 約 14 KB、llm kernel 約 13 KB、介面檢查程式約 11 KB），路徑就只有三層，但檔變長、也多改了檔。

## 施工時（他點頭之後）

1. claim：第一節清單裡的舊路徑與新路徑、`README.md`、`agent.md`、`proto9/tool/speccheck/` 下要改的檔（`model.py`、`c_map.py`、`c_versions.py`、`names.tsv` 說明行）。
2. 照清單搬（`--files` 帶新路徑、`--rm` 帶舊路徑），刪 `ext/README.md`，改 README.md 的第一行與「檔案一覽」、agent.md 第一行，改 speccheck；連結不修。
3. 驗：`speccheck --only versions,needs,numbering,map` 沒有新的 error（links 類會多約 60 條，照第 684 段接受）；`git diff --stat` 只有搬移與上面幾個檔；`proto9/install/install` 讀的 `spec/aos/home.md` 還在。
4. commit 訊息寫第 683、684 段。不升任何規範的版號（沒改條文）。

## 做完（9c877371a）

- 照第一節清單搬完 16 項，`ext/` 拿掉（`ext/README.md` 併進 README.md 後刪掉）；三題照推薦（審查同意，窗口定，沒問使用者）。審查必改 1～3 都做了：speccheck 改成往下走各夾、「擴充 X」別名看檔頭、map 小標題 `ext/goal.md` 對到短名；README.md 加「整個 aos 夾裡不重複」與分件那句；洞 232 的「搬出 ext/」那半由 as-kernel 進 `kernel/` 定了，`map/agent/03` 第 10 項同一個 commit 刪掉那半句。
- speccheck 全類（含 `citations`）：搬前 6 errors、78 warnings，搬後 6 errors、78 warnings，逐條相同、只差路徑。審查寫的基準是 5 個 error，開工時量到 6 個（多的是 `experiments/agent-1207/wcbase.py` 的 `webchat rule 13`，跟這次搬檔無關）。
- 跟計畫不一樣的地方：`map/agent/03` 第 10 項除了刪半句，「檔還叫 `ext/as-kernel.md`、放在擴充夾」也改成「檔還叫 `as-kernel.md`（現在放在 `kernel/` 底下）」，不然那一項講的跟樹對不上。連結照第 684 段都沒修。

## 12-14 晚改：有夾就不放同名 .md（線 spec-aos-readme-1214）

使用者 12-14 第 696、697 段（「spec/aos底下檔案還是太多了，有資料夾，就不需要.md了，把.md合並進資料夾啊」）推翻第二節第一條（「主文放 `<名>.md`，跟 `<名>/` 並排」）：**子領域＝`<名>/README.md`＋同夾的分件與擴充**。凡是 `X.md` 旁邊有同名夾 `X/` 的都搬成 `X/README.md`，共 11 對（`llm kernel agent base proc iface eca iface/iface-check map/agent agent/mail llm/llm-kernel`；夾裡原本都沒有 README.md，不用合）；規範夾頂層從 26 項變 19 項。條文一字不動、不升版號；搬過去的檔自己裡面的相對連結、repo 裡連到這 11 個舊路徑的連結機械式改了（凍結的 `proto9/user-advice/`、`map/history/` 與原話不碰）；README.md 的分層說明與表照改；speccheck 改成認 `<名>/README.md` 當主文（搬前搬後都是 6 errors、78 warnings，逐條相同、只差路徑）。
