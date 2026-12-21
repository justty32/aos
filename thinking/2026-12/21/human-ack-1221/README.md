human 的固定句改成明說「已收到，不是回答，這次呼叫已結束」；用新人第三輪的原問法重跑，eca 沒再等信，也沒自行切模式。

# human-ack-1221：human 的固定句不是回答

← [12-21](../README.md)

依據：他 12-21「照你建議做，human 固定句派下去」。

## 為什麼改

新人第三輪（[newcomer-r3-1221](../newcomer-r3-1221/README.md)）兩隻全新 eca 把 `src/human` 的固定句當成「還沒回答」，各等信 2.4、5 分鐘。wca 建議 A（改固定句）加 B（補文件和測題）。

## 這輪改了什麼

`proto9/lib/llm/human-llm` 的 `ACK`：

- 舊句（22 字）：This is a human, not a model. Your message was received; the reply will come back by mail (agent mail), not here.
- 新句（42 字）：Automatic acknowledgement from a human agent, not an answer. This call is complete; nothing more will come back here. A human reply, if any, comes separately by agent mail. Report this and go on; wait for that reply only if told to.

- `proto9/spec/llm/impl.md` 的 `## human-llm`：ack 不是回答，呼叫已結束，不保證有人回信；park 的 `ask` 以返回碼 3 結束，不回固定句。
- `proto9/install/handbook/source.md`：在 `# what` 下加 `## human`，附兩個 Spec 指引。手冊和 `proto9/src/human/agent/system.md` 都寫明是人切到 park（“If the person switches it to park, ...”）。
- `wf/workflows/testing/04`：題丙要交回傳原文，並判斷是自動確認還是人的回答；加丙二「明說要等」。要單驗固定句，就用第三輪沒提示的原問法。
- 新增 `proto9/test/misc/p-human.sh`，由 `audit-misc` 跑：ack 返回碼 0，含 `not an answer` 和 `call is complete`，沒有信，desk 是空的；`hu mode park` 後 `ask` 返回碼 3、顯示 `waiting`、不回固定句，留一筆待答；`hu answer 42` 後 `listen` 收到 `42`，再切回 ack。

未參與的 sonnet 審過計畫；採用 park 的第二個 Spec 指引、用 `wait for that reply only if told to` 取代 `unless told to wait`，也採用測試細節，`testing/04` 維持在 8 KB 內。照 `AGENTS.md`，這條線不產中文規格頁。

## 真 CLI 驗證

在 scratch 複本、假 HOME 裡跑 haiku `eca-claude`。

| 案例 | 結果 |
|---|---|
| c1：第三輪原問法，手冊第一版 | 58 秒，返回碼 0。沒等信，但自行把 human 切到 park 想拿到真人回答。當時手冊寫 “Switched to park, ...”，所以後來把手冊和系統提示都改成「如果人切到 park」。 |
| c3：改字後，同一題 | 24 秒，返回碼 0。引用新固定句，說是自動確認，不是人的回答；查一次信，沒等，也沒改模式。過。 |
| c2：明說要等，最多 2 分鐘 | 188 秒，返回碼 0。等了約 2 分鐘，回報沒收到回信，沒把固定句當成人的回答。過。 |

## 測試

- `p-human`：改前的 home（HEAD 只疊上測試檔）ack 三條不過（`ack-not-an-answer`、`ack-call-complete`、`ack-again`）；改後 16 條全過。
- 整套 `proto9/test/run`（暫存複本，HEAD 疊這幾檔）：跟本線有關的 `check` 40、`mail` 22、`portable-move` 26、`llm-help` 25、`audit-misc` 裡的 human 16 都過。其他不過的（fit、fit-test、audit-misc 的 hookiso／imagegen／webchat、history-clear、eca-clear）在改前的複本一樣不過：是工作樹裡別線還沒交的測試對上 HEAD 的程式。機器負載 20～30，`hook-robust`、`audit-tails` 第一次各 4 條逾時，單跑全過；fit、fit-test 重跑後只多四格（`other/peer peer` 逾時；`am-branch`、`am-main`、`at2-attention` 是別線的 fixture），跟 human 無關。
- `end-check` 沒有這幾檔的問題。

## 隊員

sonnet 寫程式、測試、文件並跑整套；sol9 寫這份紀錄（一次 ask，照給的事實寫，沒多加，快）；opus 帶隊、審 diff、跑真 CLI。

## 收尾

開工與收尾各跑一次 `pgrep -u "$USER" -af "$HOME/aos/"`：自己起的（t、old、cli 三套暫存）一個不剩；活樹的沒少。暫存夾 `~/aos/scratch/human-ack-1221/` 留計畫、結果與 CLI 的回答。

## 還沒做的

- 固定句現在是 42 個英文單字，每次 `ask` 都會回這麼長，記下這筆成本。
- `hu` 的說明 `ack: every say/ask gets a fixed line at once` 沒改，意思仍然對。
