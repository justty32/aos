這份是介面定義來源計畫的第二份（第三版）：`--view <名>` 拿定義做什麼（只當名單）、英文訊息、`normal`，與最終的樹上哪些名字收、哪些退 2、`other` 怎麼算（三個做法交審查；12-15，【擬】）。

# --view 拿定義做什麼；收哪些名字；other

← [入口](README.md)｜上一份 [01-定義與找法](01-定義與找法.md)｜下一份 [03-條文檔案先後](03-條文檔案先後.md)

## --view 拿定義做什麼：只當名單

1. `--view normal`（或不寫）：照舊，不找。
2. 其他字：先照 p9ft 的字形擋（現成）；再照 [01](01-定義與找法.md) 找定義。
3. 找不到：退 2，什麼都不建、不起。
4. 找到：照舊交給 p9ft 的 `--view <名>=<名>`；哪個節點合，照舊看節點自己 `meta.json` 的 `"ext"`，沒登記再看同名的夾（`kernel` 看 `kernel/procs`）。p9ft 的 `fits` 不改，定義的內容不讀。
5. 找到了但整棵樹現在沒有節點合（例如樹裡沒有 wca）：照舊轉述 p9ft 那行 warning、照樣掛、退 0。

英文訊息【擬】（stderr，開頭照 aos-mount 現成的 `error: aos-mount: `）：

```
error: aos-mount: --view agnet: no interface agnet defined (looked for agnet/ and agnet.md in: /x/defs, /home/u/aos9/home/iface)
error: aos-mount: --view other: other is not a node interface name (README, map and other are not)
error: aos-mount: --view agent: nowhere to look for interface definitions: set AOS_HOME (its iface/ folder) or AOS_IFACE_DEFS (absolute folders split by commas)
error: aos-mount: AOS_IFACE_DEFS: "defs" is not an absolute path (folders split by commas, each an absolute path; a ~ after a comma is not expanded by the shell: write $HOME/...)
error: aos-mount: AOS_HOME is not an absolute path: <值>
aos-mount: warning: AOS_IFACE_DEFS: /x/defs is not a folder; skipped
aos-mount: warning: /home/u/aos9/home/iface is not a folder; skipped (an install made before it had iface/?)
```

第一行照順序列出找過的夾，打錯字的人知道去哪看有哪些名字（`ls $AOS_HOME/iface`）。第二行是 06 裁 A 之後 `other` 的訊息；`README`、`map` 也走這一行（第二版是走第一行，看起來像「漏了」，這版分開）。

`--help` 改三處：`--view` 那段「Any other word is an interface name (agent, kernel, eca, ..)」換成「Any other word is the name of a node interface: <name>/ or <name>.md at the top of a folder of AOS_IFACE_DEFS or of $AOS_HOME/iface/; which procs fit is still told by their own meta.json "ext" and folders」（06 必修 1：寫 node interface）；env 那段加 `AOS_IFACE_DEFS`、`AOS_HOME` 多一個用途；`exit 2` 那串加「an interface name not defined」。現成那句「An interface called normal cannot be picked here.」留著。

### 這個傾向對不對（第二版的理由，沒變）

- **他問的是名字從哪來**：「--view所收的介面名是來自於哪裡的」。答案是「來自定義」；不要求「由定義來判誰合」。
- **由定義來量每個節點，現在做不到**：檢查器 12-14 全刪了；p9ft 照第 354 段「先看登記、再看夾、不發任何呼叫」。
- **名單擋掉一個真的錯**：每個跑著的節點都有 `X/ext/`（放 `.sock`），`--view ext` 照夾判會整棵都留下；第一層沒有 `ext`，退 2。spec-tidy 線核過第一層沒有 `ext`、`log`、`state`。
- **以後接得上**：等節點介面的夾裡有了 `.iface`，改的是 p9ft 的 `fits`，找定義這段不用動。

### `normal`

`normal` 照舊是保留字：`--view normal` 永遠是整棵不篩、不去找定義；哪個夾裡有 `normal.md` 或 `normal/` 也不管。他說「normal同樣預設是有的，可以不寫」。要選叫 normal 的介面，直接用 `lib/p9ft/p9ft --view x=normal`。

## 最終的樹上：收哪些、哪些退 2

裝好的 `$AOS_HOME/iface/` 第一層正好是 `README.md agent eca kernel llm other wca webchat`（spec-tidy 07 實裝、這次暫存區再裝一次都一樣）。

| `--view` 的字 | 結果 | 為什麼 |
|---|---|---|
| agent、eca、kernel、llm、wca、webchat | 收 | 第一層的夾；都是節點會合的介面 |
| tooldef、base、iface、req、hook、ext-common、proc、aos-cmd、home | **退 2**「no interface … defined」 | 在 `other/` 底下，只看第一層。第二版說它們「收、掛出空的、印 warning」，不再對 |
| goal、compact、tools-call、timer、mail、agent-src、llm-self、aos-mcp、eca-a2a、as-kernel、llm-kernel、iface-check | 退 2 | 在節點介面的夾裡（第二層以下），而且登記在 `X/agent/meta.json` 這類，`--view` 本來就看不到 |
| user、tool-shell | 退 2 | 在 `other/`，而且已拿掉 |
| other | A：退 2（推薦）／B：退 2／C：收、掛空的 | 見下一節 |
| README、map | 退 2 | 不算名字 |
| ext、log、state、打錯的字 | 退 2 | 沒有定義 |

**退 2 比掛空的對**：上面退 2 的名字沒有一個是節點會合的介面（`proc` 是每個東西的底，舊審查已判「不會合」；`tooldef` 量的是工具不是節點）。掛出空的只會讓人以為「篩了、剛好沒有」。**有沒有人受影響**：repo 裡（`thinking/` 以外）沒有人用這類 `--view`；p9ft 底層照舊收任何字，要硬掛可以直接用 `lib/p9ft/p9ft`。

## `other` 怎麼算（06 審查裁 A）

`other/` 在第一層、是個夾，但不是介面：入口與 `other/README.md` 都寫它「本身不是介面、沒有檔頭」。

| 做法 | 怎麼做 | 評 |
|---|---|---|
| **A：列為不算的名字（推薦）** | 跟 `README`、`map` 一樣，`other` 直接當「不是介面名」，退 2（上面第二行訊息） | 依據是條文：安裝佈局第6條自己寫「第一層一個節點介面一夾……其餘在 iface/other」，`other` 是第6條定的收納夾名，不是哪份規範的代號。只多一個字、不讀檔。新條文第16條寫「照第6條的樣子擺」，`AOS_IFACE_DEFS` 的夾也同一套。缺點：別人自己的定義夾裡若真有一份叫 `other` 的介面，選不到（照 normal 的辦法直接用 p9ft） |
| B：看檔頭判 | `<名>/README.md`（或 `<名>.md`）前 15 行有 `aos <名稱> x.y.z（` 這樣的規範檔頭才算；`other/README.md` 沒有，就不算 | speccheck 第 1 筆（`28a2eb863`）認「收納夾」就是這個判法，不寫死名字。缺點：要讀檔（第二版說「內容不看」）、`aosiface` 多十來行；把規範檔頭的格式綁進 `aos-mount`，格式一改（或使用者自己的定義夾不寫檔頭）就判錯；跟 speccheck 是兩份寫法 |
| C：收，掛出空的 | 第二版的推薦，不改 | 零程式；但 `other` 明明不是介面卻收，跟「名字要在定義裡有」的意思相反 |

第二版否決的「寫死一張排除名單（base、req…）」跟 A 不同：那是內容的名字，會跟著規範增減；`other` 是第6條定的結構名，只有一個。

審查若選 B，[01](01-定義與找法.md)「內容不看」那句改成「只讀檔頭那一行」，`aosiface` 估約 60 行，第16條草稿第三行換成「有規範檔頭的才算」。
