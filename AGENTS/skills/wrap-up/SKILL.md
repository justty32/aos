---
name: wrap-up
description: 收工或 compact 前的交接與檢查
walked: 2026-12-23 git log c0691562f
---


# 收工與 compact

什麼時候用：他說「收工」「我要 compact」，或窗口的 context 快到換手的點。

規矩在 [user.md「compact 與收工」](../../user.md#compact-與收工)，先讀那一節。

1. 改寫 [handoff.md](../../handoff.md)：只留一條，不累積。
2. 沒做完、在等人的事，用 `tools/commit-request` 的 `--op progress_set`／`progress_append`／`progress_delete` 記進 [progress.json](../../progress.json)。
3. 收工時跑 `AGENTS/tools/repo-check`。
4. 收工時照 user.md 那一節，在 [濃縮版原話](../../../thinking/quotes/aos-濃縮版原話/README.md) 接階段總結。
5. 交件照 [commit](../commit/SKILL.md)，再請他 compact 或回報收工了。
