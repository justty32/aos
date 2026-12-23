review-1223：把 12-23 交的程式重新審一遍（沒看過的人來看）：找到 30 個問題，全修完（三個由別的線修）；最重的是忘了給名字的 `aos-kernel --log`、`aos-boot --log --help` 仍會起 kernel（後者起的是活樹的根），和看門狗寫不了狀態檔時會無限重起。

# review-1223

← [12-23](../README.md)｜細節（英文，含沒修的同類清單）：[findings.md](findings.md)

審的 commit：c664b6470、3c65694a7（kernel 的參數）、387ca5a0b、5c40af854（`aos-top -q`）、c4e6bedf4（`aos-peer-setup`）、9ba1e0e83（`llm-setup`）、9541a3b90（`spec-zh`），加上後來交的 992f6437b、ce317a3af、43a9bcaac、d2e432492（這四個沒找到問題）、5fa27b9ef 與 e05713286（看門狗、`aos-top --watch`）、138b8f9c4（`aos-refs`）。審到 138b8f9c4 為止。

| 號 | 哪裡 | 什麼輸入會出什麼事 | 輕重 | 結果 |
|---|---|---|---|---|
| R1 | `kernel:41` | `aos-kernel --log`（忘了給名字）在 `./--log` 起 kernel | 重 | 修了，80fad9aaa |
| R2 | `kernel:47` | `aos-kernel ""` 在目前的夾起 kernel | 重 | 修了，80fad9aaa |
| R3 | `aos-boot:114` | `aos-boot --log --help` 起預設的根，也就是活樹 | 重 | 修了，80fad9aaa |
| R4 | `kernel:43` | 不認得的選項只在 stderr 說，規範要在 stdout | 輕 | 修了，80fad9aaa |
| R5 | `peer-setup:369` | 連結不見了，不帶選項重跑，同一個港口會起第二隻 agent | 重 | 修了，20ba1653f |
| R6 | `peer-setup:230` | 連結指到已經不在的 proc，它教人去起那一隻 | 中 | 修了，20ba1653f |
| R7 | `peer-setup:216` | 說「什麼都沒改」，其實已經寫了檔 | 輕 | 修了，20ba1653f |
| R8 | `peer-setup:132` | 一次讀不到 llm 行，就悄悄拿掉 `--eca-kernel` | 中 | 修了，20ba1653f |
| R9 | `peer-setup:300` | `--repo --no-timer`、`--window ""`、`--name help` 都收 | 中 | 修了，20ba1653f |
| R10 | `llm-setup:125` | 名單路徑換個寫法，或 X 在第三層，就起第二個 X | 重 | 修了，20ba1653f |
| R11 | `llm-setup:165` | 名單壞的，X 已經起了才發現 | 中 | 修了，20ba1653f |
| R12 | `llm-setup:148` | 舊的停著、新的在跑時，教人把舊的起來 | 中 | 修了，20ba1653f |
| R13 | `llm-setup:146` | `--name llms`（不是 agent）也被當成 X 改下去 | 中 | 修了，20ba1653f |
| R14 | `llm-setup:244` | 選項的問題同 R9 | 輕 | 修了，20ba1653f |
| R15 | `llm-setup` | 沒有測試 | 輕 | 補了 10 項，20ba1653f |
| R16 | `spec_zh_call.py:71` | 新舊位置都沒有時不說 | 輕 | 修了，8e65d9110 |
| R17 | `aos-top:48` | 新位置的 eca-kernel 停著，就不看在跑的舊位置，也不說 | 中 | 修了，473130020 |
| R18 | `aos-top:27` | 兩個位置寫死，沒有選項可以蓋掉 | 中 | 修了（`--eca-kernel`），473130020 |
| R19 | `p-top.sh` | 舊位置那項測試，沒讀到也會過 | 輕 | 修了，473130020 |
| R20 | `aos-top:58` | 根用符號連結給時，看不到誰在等名額 | 輕 | 修了，473130020 |
| R21 | `watchact.py:270` | 狀態檔寫不進去時，額度永遠不會滿，每分鐘重起一次 | 重 | 修了，43356db9a |
| R22 | `watchact.py:303` | 額度用完後又卡住的 proc，被砍掉就不再起來 | 重 | 修了，43356db9a |
| R23 | `watchact.py:220` | 時鐘往回跳，掛掉的 proc 沒人起、也沒有信 | 中 | 修了，43356db9a |
| R24 | `watchact.py:375` | 信寄不到這句話印在 stdout，cron 把它丟掉 | 重 | 修了，ad0dd6087 |
| R25 | `aos-watch:88` | kernel 重起後叫不醒的 proc，看門狗當成沒事 | 重 | 修了（他裁「甲：只寄信」），ad0dd6087 |
| R26 | `kernreg.py:12` | kernel 被硬砍兩次後，會在還活著的舊行程旁邊再起一隻 | 中 | code-tails-1223 修了，78a495e29 |
| R27 | `aos-top:152` | 停著的 proc 在 WATCH 欄寫 ok | 中 | code-tails-1223 修了，78a495e29 |
| R28 | `watchact.py:108` | 狀態檔壞了，那個 kernel 整個沒人看，只有 log 知道 | 中 | 修了，ad0dd6087 |
| R29 | `p-watch.sh:208` | 機器忙時會偶爾不過 | 輕 | 修了，ad0dd6087 |
| R30 | `aos-refs` | `--root ""` 當成沒給，`--do` 會改到活樹 | 中 | tree-tools-1223 修了，5a035ffea |

同類的 11 列（空字串、「-」開頭的字被當成根或名字）：修完 9 列、1 列修一半（`eca-usage` 沒修），7eb38b974；留下的與原因在 findings.md。測試因 stdin 不結束而卡住：b578c0dd3。

## 驗過什麼

暫存安裝裡跑（一次一棵，都經過 heavy）；「舊」是把程式換回修之前、跑同一支新測試，看它真的會不過。

| 測試 | 新 | 舊 |
|---|---|---|
| p-kernel-args | 18 過 | 8 項不過 |
| p-llm-setup（新的） | 10 過 | 6 項不過 |
| peer-setup-kernel | 18 過 | 5 項不過 |
| p-top | 51 過 | 5 項不過 |
| p-watch-fail | 32 過；第二輪 109 過 | 6 項；第二輪 47 項不過 |
| p-watch | 62 過 | 4 項不過 |
| p-empty-words（新的） | 19 過 | 16 項不過 |
| p-harness-stdin（新的） | 1 過 | 1 項不過 |
| test_spec_zh_call（新的） | 7 過 | 沒跑 |

另跑 peer-link 5、kernel-race 11、p-watch 59、p-watch-taken 17，都過。整套沒跑（要交給 duet）；`aos-peer-setup`、`llm-setup` 的測試用假的請求，修完沒有在真的樹上架過一次。

## 定了的

沒有要他定的了。原本三題：

1. `aos req ""` 退 2，要指目前的夾就寫 `.`：照慣例定。
2. `aos write` 不認得的選項退 2、不寫：照慣例定。
3. 重起後叫不醒的 proc（R25）：他 12-23 裁「甲：只寄信」。
