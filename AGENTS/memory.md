# memory 的用法

最先查的一層：單層、一件事一則、每則很短。不夠用再去 [notes.md](notes.md)，坑與資料去 [library.md](library.md)。格式規定在 [structure.md](structure.md)，內容規則在 [rules.md](rules.md)。

使用者的長期偏好在 [user.md](user.md)，那份維持一頁、不拆。memory 只放 user.md 沒有的事。

## 怎麼查

- [memory/index.md](memory/index.md)：每則一行，窗口開場已經讀過。那一行跟手上的事有關，就打開那一則。
- [memory/index-detail.md](memory/index-detail.md)：每則一小段，說明什麼時候用得到。

## 什麼時候記

使用者糾正你、說了偏好，或做了以後都算數的決定時，**當場記**：

- 這個偏好會改掉 user.md 裡的某一行：改 user.md。
- 其他情況：記一則新的 memory。

踩到不知道就會再踩一次的雷也可以記；屬於 shell、建置這類坑的放 [library](library.md)。不要記：只跟眼前這件事有關的（放 [handoff.md](handoff.md)）、一整套流程（放 skills）、別處已經寫了的。

## 怎麼記

先看有沒有同一件事的，有就改那則。新增時改三個地方：

1. 那一頁：`memory/<名稱>/memory.md`。
2. `memory/index.md` 加一行。
3. `memory/index-detail.md` 加一節。

改完跑 `AGENTS/tools/end-check`。
