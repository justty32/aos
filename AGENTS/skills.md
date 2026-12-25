# skills 的用法

使用者一句話背後的整套流程。格式規定在 [structure.md](structure.md)，內容規則在 [rules.md](rules.md)。

## 什麼時候查

使用者要你做某件事，而你不知道那是什麼，或不確定實際要做到哪裡，就來這裡找。

1. 看 [skills/index.md](skills/index.md)（窗口開場已經讀過）。名稱或說法對得上就打開那個 `SKILL.md`。
2. 不確定是不是它，看 [skills/index-detail.md](skills/index-detail.md)。
3. 都對不上就問使用者。做完後問一句要不要記成 skill。

打開 skill 不等於使用者同意了裡面的每一步：原本要先問的事照樣先問（見 [user.md](user.md)）。

## 什麼時候新增

只收真的走過至少一次的流程，沒走過的步驟標【沒試過】。一次收一個，不整包匯入範本。

## 怎麼新增

改三個地方：

1. 那一頁：`skills/<名稱>/SKILL.md`，要用的範本或腳本放在旁邊，並從 `SKILL.md` 連過去。
2. `skills/index.md` 加一行。
3. `skills/index-detail.md` 加一節。

改完跑 `AGENTS/tools/end-check`。
