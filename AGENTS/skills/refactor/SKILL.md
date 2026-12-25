---
name: refactor
description: 只改結構、不改行為的重構、拆檔、搬移
walked: 2026-12-25 git log 2e531250c
---

# refactor — 重構 / 拆檔 / 整理結構

[WORKFLOWS](../index.md)

只改結構、不改行為。方法在 [structure](../../structure.md)，本檔只管流程。

**何時用**：STRUCTURE 門檻超標（單檔過大、資料夾雜亂），或使用者要求整理。
**何時不用**：順手改了行為 → [feature-dev](../feature-dev/SKILL.md)；還沒搞懂現況 → 只讀直接查、筆記寫進當天的 thinking。

## Done when

- [testing](../testing/SKILL.md) 的建置指令回傳 0；行為不變靠讀碼與手跑確認。

## 流程

1. 先跑驗證指令記下基準；紅的先修掉，別和重構混在一起。
2. 照 [structure](../../structure.md) 按職責拆／分類，不等分硬切。
3. 一次搬一塊，搬完就跑驗證。
4. 更新所有指向舊路徑的連結；搬過或職責變了的檔改檔頭那一句就好。

## 內容

| 檔案 | 內容 |
|------|------|
| [moving-things.md](moving.md) | 搬檔／改目錄名／拆 repo：六類會斷的東西與驗證程序 |

## 交接

- 結構就位後要加功能 → [feature-dev](../feature-dev/SKILL.md)；為什麼這樣拆 → [decisions](../decisions/node.json)。
