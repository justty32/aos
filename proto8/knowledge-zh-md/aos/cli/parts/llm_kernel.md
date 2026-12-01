# `knowledge/aos/cli/parts/llm_kernel.md` 的中文映照版，給人看；正本是 `knowledge/` 那份

> 正本：`proto8/knowledge/aos/cli/parts/llm_kernel.md`，跟到正本 commit `c74a56b41`（正本這頁最後一次改動）。英文譯成繁體中文，鍵名、指令、路徑、程式碼、錯誤代號照原樣；每個標題前一行的粗體 `#/…` 是那一節在正本裡的尋址，別頁寫的 `aos/cli/parts/llm_kernel.md#/…` 對的就是它。改請改正本，再照 [README](../../../README.md) 的做法跟上這份。

---

**`#/kernel_llm: one round of the llm kernel`**

# kernel_llm：llm kernel 的一輪

跑一次 = 一輪，然後結束：它是工具夾 `$AOS_HOME/lib/tools/aos/kernel_llm`，由 `aos-exec` 執行（`aos-exec $AOS_HOME/lib/tools/aos/kernel_llm [--enable-counters] kernel.json`）；你不用手動跑它。一個 loop 會一次又一次跑它：`{"exec": {"argv": ["aos-exec", <kernel_llm>, <kernel.json>]}, "interval_ms": 300}`，所以從一輪結束到下一輪開始至少隔 300 ms。這個 loop 要嘛是某個 daemon 自己的 `exec` 身體（範本 `templates/kernels/llm-kernel` 的 daemon.json），要嘛是掛在你已經有的 daemon 上的一個會循環的 proc（一個有同樣兩個鍵的 loop.json；例如某棵樹的 `kernels/llm-gpt` 就是以 proc 跑在 ws daemon 上）。每一輪都是新的程序，都會重讀 kernel.json，所以改了 kernel.json 從下一輪起生效，不用重啟。它自己的錯誤以 `kernel_llm:` 開頭。把 kernel 當成獨立專案啟動：

```sh
cp -r $AOS_HOME/templates/kernels/llm-kernel llms/def
cd llms && aos-exec --stack stacks/llm def      # then point agents at it: AOS_LLM_KERNEL=/abs/llms/stacks/llm
aos-daemon-ctl -d stacks/llm shutdown           # stop it
```

每一輪它會回覆已經完成的腦呼叫，並從 `$AOS_STACK/requests/` 替 `kernel.json` 裡的端點包挑出最該處理的等待中的信（slots、優先順序、預算）。壞掉的信會得到錯誤回覆；那不是 kernel 的錯誤。沒有 `AOS_STACK` 卻手動跑 = `StackMissing`。kernel 停著時，agent 只會等（不會失敗）。

slots：`slots`（`kernel.json` 的最上層）是同時跑幾個腦呼叫。`reserved` `{"high": N}` 留 N 個只給帶 `"priority": {"level": "high"}` 的信：沒有這個等級的信只拿得到 `slots` 減 N 個。內建的 agent 範本不送優先順序，所以 `"slots": 2` 配 `{"high": 1}` 平常一次只跑一個呼叫。主要的 kernel 範本（`templates/kernels/llm-kernel` 和 `templates/starts/start-api/llm` 裡的那份）是 `"slots": 4` 配 `{"high": 1}`：一般的呼叫最多同時 3 個。`reserved.high` 必須比 `slots` 小；值不對會讓每一輪都以 `CfgBad` 失敗，所有的信都在 `requests/new/` 裡等，直到檔案改好（不用重啟）。`aos-llm ls` 最後印出整個 kernel：`# kernel: slots N, reserved for high R, in flight F, queued Q`（slots 和 reserved 取自 kernel 每輪寫的 `slots.json`，第一輪之前是 `-`；in flight = `requests/cur/` 裡的信，queued = `requests/new/` 裡的信）。

會呼叫 `llm_http` 的包（範本的包）的逾時：`connect_timeout_s`（連線、TLS 和送出；預設 10）和 `read_timeout_s`（沒有收到任何回覆資料最久等多久；預設 900），單位是秒，寫在包裡 `url` 和 `model` 旁邊；0 = 不設限。逾時是 `EndpointFailed`，`retry` 為 true。

腦呼叫在哪裡跑：有設 `$AOS_KERNEL` 時，每個呼叫都是送給它的一封 add 信，否則送到 `$AOS_DAEMON` 的 ctl 信箱（kernel 沒有 `next`）。所以啟動 llm daemon 的那個 shell 要 `unset AOS_KERNEL`，除非你是故意的。hook（`before_verdict`、`after_verdict`、`before_reply`）放在 `kernel.json` 旁邊的 `kernel_hookeds.json`（由它的 `interfaces.json` 裡的 `"hookeds"` 指名），寫法跟 kernel station 一樣（aos/kernel.md）：exit 10 擋下，失敗的 hook 會以 `HookFailed` 停掉這一輪；`kernel.json` 沒有 `hooks`：那裡舊的最上層 `"hooks"` 鍵會被忽略（kernel 照跑，那些 hook 一個都不跑），stderr 會出一行警告，在 `kernel.json` 改動之前只出一次（記號是 `$AOS_STACK/hooks_key_warned.txt`）。kernel station（`aos/kernel.md`）也一樣。範本的 `interfaces.json` 也指名了 hook 點宣告（`"hooks": "kernel_hooks.json"`，只供閱讀），並有 `"kernel": {}`。範本的 daemon.json 用了 `$AOS_HOME`，所以啟動時必須設好 `AOS_HOME`。
