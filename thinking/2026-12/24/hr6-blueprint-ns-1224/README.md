hr6-blueprint-ns-1224：藍圖寫得出「關進盒子」和「留 log」的 proc 了，建、重跑、拿掉都認得；停著的可以選擇叫起來或跳過，`llm-setup` 可以故意起第二隻、也可以換來源；`args` 還沒做，等第 4 條線。

# hr6-blueprint-ns-1224

← [12-24](../README.md)｜從 [hardrules-1224](../hardrules-1224/README.md) 施工計畫第 6 列（A12、B18）來

## 他的話

「乙 十條照順序全做」；「以後都不要寫死，就用預設」。

## 做成什麼

- 藍圖 `proc(…, ns=['/abs/box.json'], log='log.txt')`：就是 `kernel exec --ns`、`--log`。`build` 重跑、`destroy`、`read` 都認得。
- `aos-blueprint build --start`：停著或睡著、而且跟藍圖一模一樣的，叫起來再往下；有一點不一樣就不叫，只報。`--skip-stopped`：不碰它、底下不建，其他照建。都不給照舊停下。
- `aos-blueprint destroy --force`：藍圖的那隻裡面還有別的 proc 也拿掉，裡面的一起走，那一行印出名字。
- `llm-setup --second`：同一份名單故意起第二隻；`--source <夾>`：不從 `src/eca-claude` 起（夾裡要有 `agent/`）。

細節在 [tool/blueprint](../../../../proto9/tool/blueprint/README.md)、[tool/llm/docs/01](../../../../proto9/tool/llm/docs/01-steps.md)。

## 現有的東西有什麼不同

- 藍圖沒寫 log 或清單、樹上那隻卻有：`build` 現在多印一行 `differs`（以前只有 `destroy` 說）；退出碼不變。
- kernel 有共用清單 `K/kernel/ns.json`：`destroy` 以前把底下每一隻都當成不是藍圖的、留著；現在當成藍圖的、會拿掉。
- 用 `exec --stopped` 登記、從沒起過的那隻：看不到它的清單，所以 `destroy` 留著、說不知道（以前會拿掉）。
- 其他預設都沒變。

## 冷審抓到、已修

- kernel 剛叫起來、還在叫醒底下的時候，`--start` 會跟它搶、停在半路。
- 藍圖說要關、手動起的那隻沒關：`--start` 原本先叫起來才報；現在不叫。
- 只限 mem／cpu 的那隻，被當成跟「真的關起來」的藍圖一樣；現在會讀清單檔分辨。
- 根是連結時認不出共用清單；`--second` 沒起新的卻沒說；`--source` 的夾不在了，重跑就失敗。

## 沒做

- `args`：等第 4 條線（proc-set）讓 `kernel exec` 收參數。
- 藍圖不寫 kernel 的共用清單；`read` 只用註解提它。
- 每隻 llm kernel 的上限各算各的，起第二隻時打到上游的量最多兩隻相加；跟上限有關的都沒動。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪看、改 |
|---|---|---|---|
| 旗標名字用調查裡寫的 | `--start`、`--skip-stopped`、`--force`、`--second`、`--source` | 還不能設 | `--help` |
| `--force` 不拿的 | 不是藍圖的、呼叫的人在底下的、改過的 `src()` 夾 | 還不能設；自己 `kernel rm --kill` | [docs/03](../../../../proto9/tool/blueprint/docs/03-destroy.md) |
| `--skip-stopped` 跳過了、`--start` 沒叫起不一樣的 | 退出碼仍是 0，只印行 | 還不能設 | `--help` |
| 比清單只看路徑與順序 | 只限用量的看不到路徑，改看清單內容是哪一種 | 還不能設 | [docs/02](../../../../proto9/tool/blueprint/docs/02-how-it-works.md) |

## 驗

`blueprint-cli` 41、`blueprint-tree` 179（舊程式不過 13、54 以上）、`blueprint-link` 5、`p-llm-setup.sh` 16，都在 8e8b5b4d9 加這條線的檔、全新安裝上跑。`llm-setup` 兩個旗標另在暫存樹真的起過（不叫模型）。
