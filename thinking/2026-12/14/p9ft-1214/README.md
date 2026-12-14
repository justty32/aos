線 p9ft-1214（p9ft 單一 --view 時不要頂層夾、途中加的 view 叫 @-名字）的入口：使用者的話、兩輪計畫、做到哪。

# p9ft-1214

- 使用者的話：原話第 661、665、670、671 段。第一輪設計（新旗標 `--notop`）12-14 16:20 被他否決，作廢；補丁 `~/.aos/scratch/p9ft-notop-1214.patch` 不要套。
- 現行：[計畫（第二輪）](計畫-第二輪.md)（fable 擬）→ [審查（第二輪）](審查-第二輪.md)（opus：要改才能做，必修都是小改，不必再送審；訊息英文已定稿）。
- **做到哪（12-14 16:37）**：opus 在暫存副本做完、測過。p9ft 測試 111→129 項全過；真的用 FUSE 掛 `--view t` 走過行為表（根沒有 `t/`、`@-have=agent` 通、`view ag=agent` 出 `@-ag`、`unview t` 被拒、`@-t` 通但不列）。`test-switch-p9ft.sh` 前後都是 18 過 1 錯（7.2「no mount: nothing said」，HEAD 原樣就錯、補丁沒碰 `install/`，原因沒查；上午另一隻跑同一套是 19/0）。**補丁 `~/.aos/scratch/p9ft-oneview-1214.patch`（`git apply --check` 過），還沒套進 repo**：換版工具與掛載直接跑 repo 工作樹裡的 p9ft，要等使用者換完版才 `git apply`、交件（動到 `proto9/tool/README.md` 與 `proto9/tool/p9ft/` 的 `README.md`、`ctl.py`、`p9ft`、`p9ft.sh`、`test-more.sh`、`test.sh`、`tree.py`；訊息：p9ft：單一 --view 時掛載點本身就是那棵樹，途中加的 view 與規則夾以 @-名字 放在最上層；view／unview 名字不帶 @-（使用者 12-14 第 670、671 段；線 p9ft-1214））；同一筆補一句到 `wf/ws/cmain/03-1214實況.md`（重掛後樹直接在 `~/aos9/mnt/agents`，沒有 `tree/`）。
- 落地後要告訴他：要 `down` 再照同一行 `up` 才看到新形狀；每日那行的 `--view tree` 要留著（拿掉會變回兩夾）。說明頁（artifact）講的是 `--notop`，要重做。
