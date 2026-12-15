這夾是請求規範從 `proto9/iface/other/req` 搬進 `proto9/spec-new/base/req/` 的紀錄入口：新檔樹、四塊怎麼分、收請求放哪、刪改幾處、還提到後面規範的地方、新名字、自己定的；逐條對照與刪改清單在分檔（已施工，沒 commit）。

# 請求規範搬進 spec-new（12-15 晚）

← [2026-12-15](../README.md)｜fable 規劃兼施工；日索引那一列沒加（窗口加）

## 依據（使用者 12-15 晚，家機；都是窗口轉來的原文）

- 「接著讓fable把req搬進spec-new」
- 位置：「req放到base/req」
- 互相需要：「有互相需要的，那就將共通的東西提取出來，就像是寫java的時候那樣」
- 之後改口：「算了，改一下吧：改成"盡量"不要互相引用」

寫法照 `proto9/spec-new/writing.md`，擺法照 `structure.md`；條文重寫、意思不動。上一輪的過程在 [spec-new-base-1215](../spec-new-base-1215/README.md)。

## 結論

1. 請求規範是 base 的子領域，夾是 `proto9/spec-new/base/req/`，排在 `base/iface` 後面。`base/readme.md` 的「夾裡有什麼」加了一列。
2. 舊的八條（第1、3、4、6、7、9、10、11條）都搬了，一條一個標題，沒有併條。第2、5、8條本來就只剩「已拿掉」，沒有標題。
3. 收請求的判法（上一輪從 iface 的 callable 拿掉的）放在支線 `callable.md`。
4. 第9條（根基的頂層怎麼擺）判成支線 `layout.md`：它是建議，只有在擺根基頂層時才要讀。
5. 刪 14 處（舉例、旁註、版號、空殼），改寫 5 處，規則都沒變。
6. 還有 4 處提到排在後面的 proc、kernel、agent、mail。試過抽共通的，抽得勉強，照「盡量」留著，記在 02。沒有要他裁的衝突。

## 新檔樹（bytes）

```
proto9/spec-new/base/
├── readme.md            加一列 req/                       1197
└── req/
    ├── readme.md        簡介、夾裡有什麼                   1183
    ├── main.md          主線七條                           4407
    ├── main-detail.md   「發請求的兩種方式」「返回碼與框」的邊角   4137
    ├── callable.md      支線：callable 認收請求（含自己的細項）   1897
    └── top.md           支線：根基的頂層怎麼擺（含自己的細項；審後由 layout.md 改名） 1296
```

都在上限內（readme 4 KB、其他 8 KB）。舊夾 `proto9/iface/other/req/README.md` 第一行補了「已搬到 proto9/spec-new/base/req，這裡凍結。」

## 四塊

| 塊 | 放了什麼 |
|---|---|
| 簡介 | 一次請求＝根基＋argv＋stdin，得到回覆與返回碼；發、收、轉發的程式都要讀 |
| 主線 | 請求是什麼、發請求的兩種方式、在哪收請求由各領域寫、返回碼與框、請求過去的只有 argv 與 stdin、不替人挑邊、附的程式是包裝 |
| 支線 | callable 認收請求；根基的頂層建議包好 |
| 細項 | 第一行的引號、轉發 argv、收拾的邊角、開 sock 的順序、框頭的寫法、轉發回覆、被跑的程式裡面發請求、回覆不完整時那行英文；兩條支線各自的細項在自己檔尾 |

## 收請求放哪

支線 `callable.md`，兩個標題：

- 「收請求的形狀」：sock；資料夾裡有 `.sock`，或 `.in` 與 `.out`；旁邊有 `<名字>.sock`，或 `<名字>.in` 與 `<名字>.out`。
- 「callable 也認收請求」：照這條判時，callable 是「跑得動或收請求」；只看型態，不連線、不寫入；`"."` 時那幾個名字算被點到。判的順序與 not callable 那行英文在檔尾細項。

判成支線的理由：只有寫介面與做檢查程式的人要讀，發請求、收請求的人不用。它提到 aos規範/base/iface，iface 排在前面，可以提；iface 那邊沒動。

## 新名字（交審）

| 名字 | 放什麼 | 來由 |
|---|---|---|
| `req/` | 請求規範的夾 | 使用者指定「base/req」，也是舊夾的名字 |
| `callable.md` | 支線：callable 認收請求 | 沿用 iface 那個鍵的名字 `"callable"` |
| `layout.md` | 支線：根基的頂層怎麼擺 | 沿用檢查程式的名字 layout-check。要注意：iface 的 meta 也有一個鍵叫 `"layout"`（比佈局用的），同字不同義；審的人覺得會混的話，備選 `top.md` |

條的標題是照舊條的內容取的：在哪收請求由各領域寫、請求過去的只有 argv 與 stdin、附的程式是包裝、收請求的形狀、callable 也認收請求。其餘沿用舊條文的字。

## 自己定的

1. **callable 支線怎麼生效**：寫成「照這條判時…」與「只照 aos規範/base/iface 判的檢查程式不認收請求」。舊規範是 iface 一律認；拆開以後沒有「聲明用哪條支線」的機制，這裡沒有發明一個。
2. **第9條當支線**：理由見結論 4。別的規範引用它（舊 kernel 第26條、proc 第9條）不受影響，引用時寫標題名。
3. **第11條的標題叫「附的程式是包裝」**：舊 eca 規範引用它時就說「請求規範第11條說的包裝」。
4. **後面的規範怎麼稱呼**：proc、mail 還沒搬，寫「proc 規範」「mail 規範」，沒有路徑。
5. **沒動 `proto9/spec-new/readme.md`**：窗口說不加列。它裡面「base 與 base/iface 已經搬進來」「base 與 base/iface 以外的規範仍在 proto9/iface」兩句現在少了 req，另一隻 agent 也在搬 ext、home、hook，留給窗口一次改。

## 還沒跟上的（這次不動）

- install、speccheck、iface-check 仍讀舊夾；iface-check 的 callable 仍照舊規範一律認收請求。
- 別的舊規範引用「請求規範第N條」的地方沒改，它們搬進來時換成標題名（對照在 01）。
- 沒有另外派人審。新名字與 callable 支線的生效寫法建議交審。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-逐條對照](01-逐條對照.md) | 舊條 → 新檔與新標題；第3、6、9條逐句；收請求逐句；換了的用字 |
| [02-刪改與互相提到](02-刪改與互相提到.md) | 刪的 14 處、改寫的 5 處、還提到後面規範的 4 處、req 與 proc 沒抽共通的原因、跟 ext／home／hook 的先後 |

## 審後改（12-15 晚）

照 [03-審查](03-審查.md) 改，沒 commit：

- 必修一：`callable.md` 拿掉「照這條判時」與「只照 iface 判的不認」，改成 `"callable"` 列到的名字是收請求的形狀也算過，一律生效（照舊正本）。另採可選：`base/iface/main-detail.md` callable 底下加一句不點名的「別的規範可以替 `"callable"` 多認別的形狀，上面兩種不是全部」。
- 必修二：`layout.md` 改名 `top.md`（檔還沒進 git，直接改名）；`req/readme.md` 那一列、`main-detail.md`「收拾」的連結跟著改。`base/readme.md` 沒有提到這個檔，不用動。
- 建議採了：「這版／這一版」改「目前」（callable、iface 細項兩處、base 細項兩處、ext 一處）；`req/main.md` 第一行與 readme 主線那列改成七條的標題名；ext 過時的指路改指 aos規範/base；domain 的兩句（定義、以實際為準）。
- 建議「主線『其餘』含寫錯」：併進 domain 第 1 題一起改了，記在 `../spec-new-domain-1215.md`。
- domain 四題：1、2 照使用者答、3 照推薦、4 不動，同記在 `../spec-new-domain-1215.md`。
