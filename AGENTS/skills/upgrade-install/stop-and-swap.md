涵蓋：停樹換檔的做法

## 停樹換檔的做法

proto8 那一代不抄樹（路徑-6 A，使用者裁定）：樹裡的程式直接指 repo，`AOS_HOME` 就是 repo 的 `proto8`，不抄 lib／templates／knowledge 進樹、不用 git worktree。換版本的做法＝[重建步驟單](../../../thinking/2026-11/17/重建步驟單.md)的「更新五步」（停樹與起樹由使用者下指令）：

1. 停樹：`aos-daemon-ctl -d <樹的 stack> shutdown`（有 llm kernel 的再關那台）。
2. 換 repo：`git -C ~/repo/aos pull`（或 checkout 要的 commit）。
3. 重裝：`python3 ~/repo/aos/proto8/install.py`（不管改的是 C++ 還是 Python 都要；先清再裝）。
4. 範本改了的，把樹裡過時的抄本重抄（`diff -r` 範本與樹自己比；commit 訊息會寫要重抄哪些）。
5. 重新起樹。

- 釘 pin 時查這次要換的 commit 有沒有改到存在 stack 裡的帳或名冊的格式（例：`subagents.json`）；有就在停樹前收子或重建，並列成步驟表的一步。
- 有停樹時刻的日子，每條線要有一個「趕不上就還原乾淨」的時刻（[派線與任務書](../dispatch/brief-lessons.md#有截止點的日子每條線要有趕不上就還原乾淨的時刻)）。
