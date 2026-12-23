review-1223：把 12-23 交的程式重新審一遍（沒看過的人來看）：找到 30 個問題，修了 23 個；最重的是忘了給名字的 `aos-kernel --log`、`aos-boot --log --help` 仍會起 kernel（後者起的是活樹的根），和看門狗寫不了狀態檔時會無限重起。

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
| R24 | `watchact.py:375` | 信寄不到這句話印在 stdout，cron 把它丟掉 | 重 | 沒修，`p-watch.sh` 被 agent-ops-1222 的舊 claim 占著 |
| R25 | `aos-watch:88` | kernel 重起後叫不醒的 proc，看門狗當成沒事 | 重 | 要他定，見下 |
| R26 | `kernreg.py:12` | kernel 被硬砍兩次後，會在還活著的舊行程旁邊再起一隻 | 中 | 沒修，code-tails-1223 正在改這檔 |
| R27 | `aos-top:152` | 停著的 proc 在 WATCH 欄寫 ok | 中 | 沒修，要一起改的 `aos-watch` 由 code-tails-1223 占著 |
| R28 | `watchact.py:108` | 狀態檔壞了，那個 kernel 整個沒人看，只有 log 知道 | 中 | 留著 |
| R29 | `p-watch.sh:208` | 機器忙時會偶爾不過 | 輕 | 沒修，同 R24 |
| R30 | `aos-refs` | `--root ""` 當成沒給，`--do` 會改到活樹 | 中 | 沒修，tree-tools-1223 還在做 |

沒修的都把改法寫在 findings-watch.md。

## 驗過什麼

暫存安裝裡跑（一次一棵，都經過 heavy）；「舊」是把程式換回修之前、跑同一支新測試，看它真的會不過。

| 測試 | 新 | 舊 |
|---|---|---|
| p-kernel-args | 18 過 | 8 項不過 |
| p-llm-setup（新的） | 10 過 | 6 項不過 |
| peer-setup-kernel | 18 過 | 5 項不過 |
| p-top | 51 過 | 5 項不過 |
| p-watch-fail | 32 過 | 6 項不過 |
| test_spec_zh_call（新的） | 7 過 | 沒跑 |

另跑 peer-link 5、kernel-race 11、p-watch 59、p-watch-taken 17，都過。整套沒跑（要交給 duet）；`aos-peer-setup`、`llm-setup` 的測試用假的請求，修完沒有在真的樹上架過一次。

## 要他定的

1. **`aos req ""` 要不要擋？** 空字串現在當成目前的夾，所以殼裡變數沒設時，`aos req "$X" ctl stop` 會停掉你站著的那隻 proc。擋在 `aos_req.find` 一處，`aos-fork`、`eca-usage`、`webchat-llm` 大多一起好；代價是有人真的用 `""` 指目前的夾就得改寫 `.`。建議擋。
2. **`aos write --append f` 這種不認得的選項要不要拒絕？** 現在不吭聲丟掉、把 `f` 整個蓋掉。建議拒絕（退 2）；代價是現在亂帶選項也能跑的腳本會停下來。
3. **listed 的 proc 在 kernel 重起後叫不醒，看門狗要怎麼做？**（R25）現在不起、不寄信，最可能發生在剛換版後。
   - 甲：等過寬限時間就寄信，不自己起。建議這個：叫不醒通常是檔不見或設定壞了，再起也一樣。
   - 乙：照當掉處理，起到額度用完再寄信；會多試幾次，信晚一點到。
