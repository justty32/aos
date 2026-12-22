這夾是線 title-word-rm-1222 的紀錄：信的標題不再靠開頭詞（DONE:、BLOCKED:、NEEDS-USER:、REQUEST、PROGRESS、FAILED:），程式不讀、文件不要求，attention 改用 `re` 與寄件人分收據。

# title-word-rm-1222：拿掉信標題的開頭詞

← [12-22](../README.md)

## 他的原話（12-22）

- 關於 mail-v2-1220 自己加的標題開頭詞：「拿掉吧，開一條小線改」

## 定下的慣例（照 email 的前例：程式看結構、不看字）

- attention 轉信：一封信的 `re` 指向 attention 寄出的信、而且寄件人就是那封信的收件人（那個 ask 的發問者）→ 收據（計數、標已讀、不給他看）。其他每封信都成為 kind `open` 的 ask（他可答可丟）。要選項、kind、期限就用 `attention ask`（或 `user_ask`）；只想告知用 `attention notify`。
- 為什麼要比寄件人：peer 港口退回 attention 寄出的信時，`re` 也指向那封；不比寄件人就會被當收據藏掉。
- 管家的註記（`[裁]`、`[報備]`…，standard.json 的 `note_marks`）照舊，這是可設定的、管家與 attention 之間的格式，不在本線範圍；管家的註記沒有標記就是一則 note。
- 程式寄的信：標題直接講事實，不加字：`ask <id> expired with no answer`、`not delivered to <addr>: <why>`、`not carried to <peer>: <why>`。attention 的過期信本來就帶 `"attention": "expired"` 鍵。
- wf 文件：終局（完成、卡住、要使用者裁、失敗）還在，第一句寫明，但標題不必以哪個詞開頭；inbox 檔名去掉開頭詞（同一分鐘再一封加 `-2`）。

## 改了哪些

- 程式：`proto9/lib/agent/attention/attention_fwd.py`（拿掉 BY_HABIT、RECEIPT，加 `is_receipt`）、`attention_item.py`（刪 `habit()`）、`attention_user.py`（過期信標題）、`proto9/tool/peer/peerload.py`、`peerunload.py`（退信標題）、`proto9/lib/agent/mail/mail_gate`（註解例子）。
- 規範（英文）：`proto9/spec/agent/attention/as-attention.md`、`main-user.md`、`test/as-attention.sh`、`proto9/spec/agent/mail/impl.md`、`proto9/spec/other/peer/main.md`、`main-detail.md`。中文頁沒產，他要時跑 `wf/tools/spec-zh sync`。
- 安裝：`proto9/install/eca-butler-system.md`、`handbook/mail.md`、`handbook/readme.md`；`proto9/tool/peer/docs/03-files.md`。
- 測試：`proto9/test/misc/p-attention.sh` 加三項（任何標題都成 open ask；發問者回的是收據；別人回的不是收據）。
- wf：TEMPLATE.handoff、inbox.json、dispatch/README、driving-cli-agents、aos-teams 05／07-03／09、team-model/02、testing/03、resources、public/recipes、public/gate與鎖、ws/main/README。

## 怎麼驗

- 暫存樹（`scratch up --overlay-changed`）跑全套 `proto9/test/run`：2901 過、36 不過；35 個是 `fit` 在機器負載高時的 `timeout 2000ms`（agent、eca-kernel、llm-port 那幾格，跟信無關），1 個 `eca-kernel-line` 的 cpu 欄，重跑 14/14 過。受影響的：audit-misc 265/0（含 p-attention）、fit-test 294/0（含 as-attention.sh）、mail 22/0、mail-pointer 16/0、peer-link 5/0、timer 全過。p-attention 另在暫存 home 直接跑：22 過 0 不過。
- end-check：本線的檔只剩 `wf/workflows/dispatch/README.md` 超過 4 KB，改之前就超（7438 → 7446 位元組）。

## 沒做、留給別人

- `wf/workflows/common/user.md`「被派出去的 agent」第 7 條還寫 `DONE: …`／`BLOCKED: …`／`NEEDS-USER: …`：user-md-trim-1222 正在改這檔，本線沒碰，要請那條線或窗口改。
- aos-private（他的私庫，本線不改）：
  - `chores-wsl`、`chores-home` 的 `agent/hooks/timer_failed/notify/mail-window` 第 11 行：`"FAILED: chores timer %s %s"` → `"chores timer %s %s"`（例：`chores timer morning exited 1`）。
  - `butler/agent/system.md`、`tg/butler-system.md`：照本線 `proto9/install/eca-butler-system.md` 的改法，拿掉 habit word 那幾處（第 10、26、28、43 行一帶）。
  - `sol/agent/system.md` 第 12 行：回報「starting with DONE:, BLOCKED: or NEEDS-USER:」改成「one short sentence that says the outcome」。
  - `tg/fake/test-route.sh`、`test-tree-line.sh`、`test-tree-more.sh` 用 DONE／NEEDS-USER／REQUEST／PROGRESS 當標題字；換版後沒有管家時每封信都是 open ask，要看這些 fake 測試的期待值有沒有依賴舊分法。
- 活樹換版後：已轉進 attention 的舊信不受影響；之後沒管家時每封信都是 open ask。
