這份是 eca 規範的支線「護欄」：在 CLI 的 Bash 步驟跑之前擋三種失手的 hook、它的 mode、擋什麼與擋不到什麼、掛不上時怎麼辦。

# eca：護欄

← [eca](readme.md)

CLI、畫面、不在畫面的一輪、「不管的三樣」「轉接靠 AOS_AGENT_SELF」見主線。llm-self 見 aos規範/agent/llm-self。log 見 aos規範/proc。「使用者自己的 settings 不動」見 aos規範/agent/eca/claude 主線。下面的 X 是一隻 eca 的根基。

CLI 自己的工具不經過 agent（「不管的三樣」）。護欄是 eca 自己掛在 CLI 上的 hook：Bash 步驟跑之前看一眼，擋下面三種失手。它是 eca 的，不是哪個擴充的：帶不帶 claude、帶不帶 eca-a2a 的 eca 都有。

## CLI 的每一次起動

護欄管 CLI 的每一次起動：畫面與每一輪不在畫面的，是同一隻 agent，護得了這邊就要護得了那邊。

- 只在有「工具步驟前跑的 hook」的 CLI 上：Claude Code。別的 CLI（codex、pi、agy）沒有護欄；那裡有 mode 檔什麼也不變，也不算錯。
- steps 的事件檔照舊只在畫面（events 的「steps 的事件檔」）；護欄不是。

## mode

`X/eca/guard/mode` 寫一個字：

- `off`、沒這檔、或寫別的：什麼都不判。
- `log`：每個 Bash 步驟都判，從不擋。
- `block`：照判，判成 deny 的步驟擋下；CLI 收到一句給模型的話說為什麼。

改了 mode，畫面從下一個 Bash 步驟算。不在畫面的一輪是一次起動：起動時是 `off`（或沒有這檔）的，從下一次起動算；護欄已經掛上的，從下一個 Bash 步驟算。

## 擋什麼

只判 Bash 步驟；別的工具與事件一律放行。

- `no-destroy-outside-scratch`：刪掉或重設（`rm -r`、`find -delete`、`git reset --hard`、`git clean -f` 之類的），目標在暫存夾外。
- `no-heredoc-into-repo`：用 shell 把內容寫進 repo 的檔（`cat`、`echo`、`printf`、`tee` 寫進去）；該用 CLI 的 Write 工具。
- `no-bare-ls`：輸出會被讀的裸 `ls`（`$( )` 裡、管線左邊）；單獨一行只記一筆 note。

暫存夾與 repo 每隻 eca 可以自己設（實作）。

## 判到的步驟記一行

判到的步驟（deny、unsure、note）在 `X/eca/guard/` 底下護欄的紀錄檔記一行，`log` 與 `block` 都是。沒什麼可說的步驟不記。

## 拿不準就放行

規矩判不出來時放行，記一行。

## 護欄壞了就放行

讀不懂輸入、出錯、跑太久：放行，記一行。壞掉的護欄不能擋住做事的人。

## 擋不到的

- 寫進腳本檔再跑的指令。
- 用變數組出來的指令。
- 用 `cp`、`mv`、`sed -i` 之類的改 repo。
- CLI 的 Write 與 Edit 工具（那是對的做法）。

## 護欄掛不上時

護欄是經那次起動 aos 交給 CLI 的 settings 檔掛上的，掛給 CLI 轉接替它做事的那隻 agent。下面這些時候掛不上：

- CLI 的旗標自己帶 `--settings`：我們的什麼都不交（「使用者自己的 settings 不動」）。
- 一輪的 llm 呼叫會在沒有 `AOS_AGENT_SELF` 的情況下送出（agent 沒帶 llm-self）：轉接不知道是哪隻 agent（主線「轉接靠 AOS_AGENT_SELF」）。這由 agent 在那一通送出時看。compact 寫摘要那一通這時本來就不叫（[restart.md](restart.md) 的「沒有 AOS_AGENT_SELF 的不壓」）。

這時看 mode：

- `block`：不起 CLI。不在畫面的一輪算一次失敗的 llm 呼叫；`open` 退非 0，什麼都沒開。stdout 用英文說為什麼。該擋的護欄不能悄悄拿掉。
- `log`：不帶護欄起 CLI；每一次這樣的起動在 X/log 記一行 warning。
- `off` 或沒有 mode 檔：什麼都不做。
