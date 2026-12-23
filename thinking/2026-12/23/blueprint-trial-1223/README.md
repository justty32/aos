blueprint-trial-1223：用藍圖在暫存樹建一隊臨時節點、讓最便宜的真模型（luna）做一件真的小任務、再拆掉，整條走得通：7 次呼叫、23 秒做完，四句引文都是原文，拆得乾淨。

# blueprint-trial-1223

← [12-23](../README.md)｜進度條目 `blueprint-gaps`｜工具 [proto9/tool/blueprint](../../../../proto9/tool/blueprint/README.md)

只跑一輪，沒有為了好看重試。先用假模型走過一次（`fake.sh`），這次才接真模型。

## 建了什麼

一份藍圖 `trial.py`，在 `scratch up`（只用已提交的程式，沒疊工作樹的改動）起的樹裡建出：

- 一個 kernel `trial`，底下兩隻：`lead`（沒有模型，只寄任務信、收回報）、`clerk`（fsm，luna）。
- `clerk` 自己的原始碼夾（`src()`，只換 llm 那行）。
- 一封任務信，`clerk` 起來就收到、自己開工。

| 步驟 | 結果 |
|---|---|
| `show` | 退 0 |
| `build` | 退 0，約 1 秒，五行都是 `done` |
| 再 `build` 一次 | 退 0，都是 `there`，沒有寄第二封信 |

## 任務與回答

任務：讀 12-22 的三份 README（agent-ops-1222、cost-step2-1222、cost-step3-1222），把寫著「沒做、沒驗、留待補」的地方照抄列成一個檔，再回信說幾行。

`clerk` 寫了四行，回信的數目也對（2、1、1）：

| 線 | 它抄的原文 |
|---|---|
| agent-ops-1222 | （eca 的 7b 在做） |
| agent-ops-1222 | 還沒做：top 的 `--watch` 欄、lib/README 的兩列 |
| cost-step2-1222 | 怎麼驗（空一行）（測完填） |
| cost-step3-1222 | 沒驗：活樹（要窗口重裝、重起 eca-kernel）。 |

- **腳本能不能驗**：原本的檢查腳本報「找到 3、沒找到 2」。那 2 是同一筆：它把標題與下一段一起抄，中間有換行，「一筆一行」的格式就斷成兩行。改成容許換行再查，四句都逐字在原檔裡。所以內容沒有編造，格式有一筆沒守。
- **我自己讀三份的判斷**：四筆都真的是當時沒完的事；任務書點名一定要有的兩筆都在。算漏的是 cost-step2 裡兩處：Q6 的期限「這步不做」、時間型別的洞「這步不改」，那是刻意留給後面的，信裡沒說要不要算。

## 花費

- 模型呼叫 7 次（上限約 20）；輸入 54,872 token（其中快取讀 12,160）、輸出 827。
- 從 `build` 開始到檔寫好 20 秒、回信到 23 秒。
- 等機器的重活閘門約 18 分鐘，不算在上面：兩個名額當時都被別條線卡住的測試占著。

## 拆除

- `destroy` 退 0，四行 `done`（兩隻、kernel、原始碼夾）；再拆一次退 0，只印 `not there`。
- `scratch down --rm` 退 1：說活樹有一個行程不見了。那是活樹上一個剛好結束的一次性請求（`llm call`），跟試跑無關。樹已停、沒有留下行程，但夾沒被刪，我確認沒有行程與掛載後手動刪掉。

## 不順手的地方

每行最後是要改的檔。這次都沒改。

1. `scratch down` 把活樹上本來就會結束的一次性請求（`aos req …`）當成「活樹行程不見」，退 1、不刪夾；重跑也一樣，因為比的是開頭那份名單 → `wf/tools/scratch`
2. `build` 送出信就結束，沒有「等到這隊做完」的辦法，要自己寫迴圈問 `agent status`、看檔出現沒 → `proto9/tool/blueprint/aos_blueprint_run.py`
3. 再 `build` 時，信那行整個不印，看不出是「信沒有再寄」還是漏了 → `proto9/tool/blueprint/aos_blueprint_run.py`
4. `show`、`build` 把整封信的內文印在一行裡，信一長就很難看 → `proto9/tool/blueprint/aos_blueprint_run.py`
5. `build`、`destroy` 每次都要重給一模一樣的 `--src` 與三個 `--var`（`build` 不留紀錄），只好另寫一個小檔存著 → `proto9/tool/blueprint/aos-blueprint`
6. 任務信沒說「引文不可含換行」，檢查腳本也不容許換行 → 試跑的 `trial.py` 與任務書（都在暫存夾，不在 repo）
7. 閘門沒有時間上限，兩個卡住的測試就讓全機排隊 → `~/aos/scratch/alt-1223/heavy`

## 證據

在公司機 `~/aos/scratch/live-steps-1223/`（暫存，可清）：`blueprint/`（藍圖、任務書）、`round.log`、`down.log`、`trial-result/`（它寫的檔、回信、token 數、整段對話）。
