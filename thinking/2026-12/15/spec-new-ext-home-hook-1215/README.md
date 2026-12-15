這夾是擴充通用規範、hook 介面、安裝佈局從 `proto9/iface/other/` 搬進 `proto9/spec-new/base/` 的紀錄入口：新檔樹、先後順序、刪改幾處、還提到後面規範的地方、新名字、審查結果；逐條對照與清單在分檔（已施工，沒 commit）。

# ext、hook、home 搬進 spec-new（12-15 晚）

← [2026-12-15](../README.md)｜fable 規劃兼施工、opus 審一輪；日索引那一列沒加（窗口加）

## 依據（使用者 12-15 晚，家機；都是窗口轉來的原文）

- 「ext,home,hook也搬進base」
- 互相需要：「有互相需要的，那就將共通的東西提取出來，就像是寫java的時候那樣」
- 之後改口：「算了，改一下吧：改成"盡量"不要互相引用」

寫法照 `proto9/spec-new/writing.md`，擺法照 `structure.md`；條文重寫、意思不動。前兩輪的過程在 [spec-new-base-1215](../spec-new-base-1215/README.md) 與 `spec-new-req-1215`。

## 結論

1. 三份都是 base 的子領域：`base/ext/`（舊 ext-common）、`base/hook/`、`base/home/`。
2. 順序：base → iface → req → ext → hook → home。ext、hook 要用請求，所以在 req 後；home 誰都不擋，排最後。三份彼此不提到對方。
3. 舊的條都搬了，一條一個標題，沒有併條：ext 7 條、hook 13 條、home 15 條。home 第1條（AOS_HOME 在 env 裡）上一輪已搬進 base 主線，home 只留一句指過去。
4. 刪 18 處（版號與「需要」、舉例、旁註），改寫 10 處，規則都沒變。
5. 還有 7 處提到排在後面的 agent、kernel、llm kernel、tooldef 與「原始碼夾、本體」。都是帶規則的句子，照「盡量」留著，記在 02。沒有要他裁的衝突。
6. 試過抽共通的三樣（原始碼夾與本體、hook 最後一條、home 對 kernel 與 tooldef 的要求），都沒抽：不是要新寫定義，就是會改寬規則。
7. 新名字一個：夾名 `ext`。
8. `base/readme.md` 沒動（別隻在改）；要加的三列寫在 03。

## 新檔樹（bytes）

```
proto9/spec-new/base/
├── ext/
│   ├── readme.md        簡介、夾裡有什麼                         1048
│   ├── main.md          主線七條：ext、ls、add、rm、原始碼夾、本體、登記   4004
│   └── main-detail.md   add、rm、原始碼夾裡怎麼寫、本體裡的清單的邊角      3280
├── hook/
│   ├── readme.md        簡介、夾裡有什麼                         1008
│   ├── main.md          主線十三條                               2702
│   └── main-detail.md   add、只通知的、擋得下的、叫不起來的邊角         1874
└── home/
    ├── readme.md        簡介、夾裡有什麼                         1021
    ├── main.md          主線十五條                               2148
    └── main-detail.md   lib/、程式不往裡寫、安裝、AOS_IFACE_DEFS 的邊角   1357
```

都在上限內（readme 4 KB、其他 8 KB）。三份都沒有支線、沒有會跑的。

舊夾三份入口（`proto9/iface/other/ext-common/README.md`、`home/README.md`、`hook/README.md`）第一行各補了「已搬到 proto9/spec-new/base/<名>，這裡凍結。」。別的舊夾、程式都沒動。

## 先後順序（理由在 03）

| 子領域 | 用到前面的誰 |
|---|---|
| ext | base 的 meta 與 `.aosm`、iface 的 `"meta"` 物件寫法、req（`ext` 是一個請求） |
| hook | base 的 exec 與 metatable、req（`R D hook …`、發請求的小殼） |
| home | base 的 AOS_HOME、iface 的介面定義與檢查器 |

req 的主線有一句舉例提到 hook（「還沒跑的定義、工具、hook 本來就是程式」），是 req 提到後面的；req 那隻已經記了。除此之外 req 與這三份沒有互相需要。

## 還提到後面規範的 7 處（細節在 02）

- ext：整份用「原始碼夾、本體、起來、停了再起」；「例如 agent、kernel；agent 也寫」。
- hook：最後一條「一個物件同時是 agent 和 llm kernel」。
- home：「每支合 tooldef 介面」、「kernel 是指令，放 bin/；src/ 放能被 kernel exec 起的原始碼夾」、「停掉用它的 kernel」、節點介面與 `iface/other`。

以後 agent、kernel、tooldef、proc 搬進來時可以回頭看：home 那三句可以改由它們那邊寫；原始碼夾與本體可以那時抽進 base。

## 之後要注意的

1. **home 的 `iface/` 寫的是舊夾的擺法**（第一層節點介面、其餘 `iface/other`）。install 現在仍裝舊夾，條文照舊；install 改裝 spec-new 那天，「iface/」與「照名字找節點介面的定義」兩條要重寫。
2. **「擴充」這個詞**：structure.md 把寫規範時的擴充都叫支線；ext 講的是跑著的東西帶的擴充，詞照舊。兩邊怎麼對沒寫。
3. 被刪的舉例整理成一張「後面的規範可以撿回去」的清單，在 02。

## 審查

opus 獨立對過舊檔與新檔（只讀）：三份每一條都找得到對應的標題，邊角（返回碼、警告不警告、退不退回預設、誰為準、叫不起來與算擋的分界、`AOS_IFACE_DEFS`）都對。提的都改了：

- ext：`add` 已經帶了的回 0 不做事，原本只掛在 `rm` 那句後面、會讀錯，補進 `add` 的細項。
- ext：「本體沒有那個領域就沒有那個夾」寫寬了，改回「就不寫 `X/<領域>/meta.json`」。
- hook：細項裡跟主線重複的一段刪掉；警告例子全換成佔位字；「改不到」照舊句。

審查另提的「base/readme.md 沒列這三份、spec-new/readme.md 還寫只搬了 base 與 iface」是留給窗口的，見 03。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-逐條對照](01-逐條對照.md) | 三份的舊條號 → 新標題、細項放了什麼 |
| [02-刪改與互相提到](02-刪改與互相提到.md) | 刪的 18 處、改寫的 10 處、還提到後面的 7 處、試過抽共通的、可以撿回去的舉例、拿不準的 |
| [03-先後順序與新名字](03-先後順序與新名字.md) | 順序與理由、要加進 base/readme.md 的列、新名字表、自己定的、還沒跟上的 |
