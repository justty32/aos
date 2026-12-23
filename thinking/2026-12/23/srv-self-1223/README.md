srv-self-1223：服務起來時自己掛門牌（`kernel/srv/<角色>`）、停了收走，由它的 kernel 代辦，kill -9 也收得掉；做完了，活樹等換版後照 runbook 給三個角色。

# srv-self-1223：服務自己掛門牌

← [12-23](../README.md)｜上一步：[tree-links-1223](../tree-links-1223/README.md)、[fixed-addr-1223](../fixed-addr-1223/README.md)

依據：他 12-23 選項框「甲 就叫 srv」「甲 先只有服務」「乙 服務自己掛、自己收」。opus 帶隊，sonnet 收資料與寫，argon 與另一隻 opus 反駁設計，再一隻 opus 冷讀。

- [design.md](design.md)：設計（英文一頁）；[review.md](review.md)：反駁挑出的毛病、收了哪些；[plan.md](plan.md)：步驟與測試。
- [runbook.md](runbook.md)：窗口在公司、家機的活樹上照做的指令，含退回。

## 做出來的

- `aos req K kernel srv <id> <角色>`：說這個 proc 是哪個角色，一次就好；`srv --rm <id>` 收回。在跑的不必重起。
- 它起來就有門牌，停、當掉、kill -9 就沒有。kernel 自己被 kill -9 之後服務才死的，最頂的 kernel 兩秒掃一次收掉。
- 角色名只收他點頭的三個（`proto9/lib/base/aos_srv.py` 的 `ROLES`）；同一個角色整棵樹只准一個 proc 有，停著的也算。
- 沒給角色的 proc，kernel 完全不碰門牌：手放的照舊。
- `aos-srv check` 多一欄說是 kernel 管的還是手放的，有角色卻沒門牌的也會報；`aos-mv` 把角色一起搬。
- `aos-srv`、`aos-refs` 沒給 `--root` 時不再一律當成活樹。

## 做不到的與沒證明的

- 最頂的 kernel 自己不在時（被 kill -9，或重開機到 `aos-boot` 之前），那段時間死掉的服務，門牌會留到它再起來。那時叫的人馬上被拒絕，`aos-srv check` 看得出來。
- 服務停著時，寄到門牌的信會被拒絕，不會先收著；寄信寫服務自己的位置。
- 沒在活樹上跑過，家機沒看過；關在沙盒裡的 kernel、兩個 kernel 同時搶一個角色，只讀過程式、沒有測試。全套測試沒跑。
