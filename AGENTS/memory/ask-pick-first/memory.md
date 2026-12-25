---
name: ask-pick-first
description: 家機窗口派工前先問 pick，當參考，試到 2027-01-01
type: project
---

派工（開子 agent、叫舊的接著做）前，把要派的工作從 stdin 給 `~/repo/aos-private/pick/pick ask`，回四行：給誰、第二選擇、為什麼、價錢。當參考，可以不照做；它說 `gave up` 就照自己的判斷派。
沒照做：`pick went last other <給了誰> <為什麼>`；做壞了：`pick went last bad <哪裡壞>`；順利就不記。收工時跑 `pick look`，把 `grow/picks.jsonl` 的新行交進 `aos-private`。
為什麼：沒有結果紀錄，它只學得到窗口的習慣，學不到對錯。
出處：他 12-25 17:24「好」（答「派工前先問它一次，當參考用一週」）；用法在 `aos-private/pick/README.md`。
