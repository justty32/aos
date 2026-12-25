---
name: decisions
description: 記下決定：為什麼選 A 不選 B
walked: 2026-12-23 thinking/2026-12/23/rulings-1223/README.md
---


# 記決定

什麼時候用：他說「記個決定」「為什麼選 A 不選 B」，或實作中被迫下了新的裁決。

細節在旁邊的 [node.json](node.json)：記在哪、誰能裁、完成條件。用 `json_get`、`index_view` 讀，或直接打開。

1. 方向性的裁決是他的。還沒裁的題先照 [ask-user](../ask-user/SKILL.md) 分類。
2. 記在那次討論的 thinking 檔「決定」段：他的原話逐字，加決定編號。
3. 影響概念或規範的，照 `node.json` 的 `local/where` 在同一個 commit 同步。
4. 在當天的 thinking 日索引那一列寫一句定了什麼。
5. 交件照 [commit](../commit/SKILL.md)。
