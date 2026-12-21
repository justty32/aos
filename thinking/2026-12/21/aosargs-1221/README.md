工具箱第 4 項收尾：真的在重寫 aosargs 的只有 oaicli 與 decl-check；aosargs.UsageError 加 why，oaicli 改用 aosargs.AP（輸出逐字不變，這段跟 image-gen-1221 的 oaicli 一起交）；decl-check 改了每次多 40～80 ms 載入，放回；其餘照留，理由逐檔記下。

# aosargs-1221：印用法與解析參數改用 aosargs.py

線 aosargs-1221，alt 派，opus 帶；sonnet 掃檔、寫碼，sol6 審碼、寫筆記。釘在 d319899c3。

## 「8 檔」是哪 8 檔

12-19 數重複的腳本（`token-cost/c5/an.py`）沒留下，名單只剩三個例子：timercmds.py、oaicli.py、agentcalls.py。這次重數（sonnet 唯讀掃 lib、tool、src），找到 24 個自己印用法或自己數參數的地方，分四種：

- 甲、自己包一層 argparse 或自己定 UsageError，等於 aosargs 的 `AP`／`UsageError` 再寫一次：**oaicli.py**（函式裡的 `class AP`）、**decl-check**（`class UsageError`）。
- 乙、直接用 argparse、接 SystemExit：webchat-llm、tool/quotes/quotes。
- 丙、手寫的旗標迴圈：decl-check、aoschecker.py、aos-boot、aos-shutdown、mail_wrap、eca-run、ecaopts、fake-llm、human-llm、llmkconf、llmkbase、tool/p9ft、tool/peer、tool/llm……
- 丁、只有一句用法字串或 `usage()`：timercmds（它的用法從 timerusage 的 help 表來，一處寫、兩處用，本來就是對的做法）、agentcalls 的各句。

## 做什麼、不做什麼（判準：輸出、結束碼逐字不變）

做（甲）：

1. `aosargs.UsageError` 多帶 `why`：argparse 自己那句（只有 `AP` 給，其他地方是空字串）。`str(e)` 不變，現有 40 個用 UsageError 的檔不受影響。要自己措辭整行的呼叫端（oaicli）才用得到。
2. oaicli.py：拿掉 `parser()` 裡自己的 `class AP`，改用 `aosargs.AP(prog, allow_abbrev=False)`，接 `UsageError` 後照舊 `die(f'{e.why}; {usage}', 2)`。
   oaicli.py 這段還沒交：image-gen-1221 同時在改 oaicli.py（新的 start() 已經建在這段上面），整檔交會帶走他們還沒做完的東西；本線放掉 oaicli.py 的 claim，這段留在工作樹，跟 image-gen-1221 的 oaicli 一起交。aosargs.py 先交，他們交的時候 e.why 已在。

不做，理由：

- 甲的 decl-check：試過改用 `aosargs.UsageError`，後來放回自己的兩行 class。匯入 `aosargs` 會拉進 `aospath` 和 `argparse`，每次啟動實測多 40～80 ms。
  `importtime`：`aospath` 14 ms、`aosargs` 27 ms；各跑 20 次，179 → 235 ms，負載 35 時 207 → 289 ms。
  每個 `require` 限時 2000 ms，其中每個巢狀檢查都會跑一次 `decl-check`，不值得為了刪兩行付這個成本。
- 丙的手寫迴圈換成 argparse 一定改行為：argparse 收 `--spec=Y`、把 `--spec -v` 當缺值、允許重複旗標（aoschecker 不准）、旗標可放在位置參數後（aos-boot 只認第一個字）、
  eca-run 在第一個非旗標字停並逐字驗值、fake-llm 故意放過不認得的旗標。call-abi 說拼法照 argparse，但這批不是規範點名要改的，硬改就不是「不改行為的重構」。要不要改成 argparse 拼法是另一件事，留給他。
- webchat-llm：argparse 出錯時印在 stderr 的兩行與 `-h` 的說明是現在的輸出；`AP` 不印、不准 `add_help`，改了反而要手抄 argparse 的字，沒省到東西。
- tool/ 底下（quotes、p9ft、peer、llm-setup）：模組路徑上沒有 lib/base，照 ws/impl now 的「tool/ copies left on purpose」不碰。
- agentcalls、agenteca、agentbasecheck、human-llm：別的線（agent-clear-1221、human-ack-1221）正改著，也都屬丙或丁。
- timercmds：丁，`usage()` 讀 help 表，留著；`rm` 的 `len(rest) != 1` 換 AP 會把 `rm -x` 從「沒有這個 timer（1）」變成用法錯（2）。

## 怎麼驗

- 差分：同目錄的 [`argdiff.sh`](argdiff.sh)，舊版是 `git archive d319899c3`，新版是目前 repo。同一組 argv 與 stdin：`openai-text`、`openai-image` 各 24 例，`decl-check` 14 例。
  stdout、stderr（路徑與計時欄先正規化）與結束碼逐位元組比對：62 SAME、0 DIFF。
- Python 檢查：`AP(...).parse_args(["--bad"])` 拋出的例外，`why` 是 `unrecognized arguments: --bad`，`str(e)` 和 `e.args` 都與舊版相同；`UsageError().args` 仍是 `()`。
- scratch：只疊本線改動的程式檔；不用 `--overlay-changed`，以免帶入其他線尚未提交的改動。
  `wf/tools/scratch up --line aosargs-1221 --commit d319899c3 --overlay proto9/lib/base/aosargs.py proto9/lib/llm/oaicli.py --base d319899c3`
  用 `proto9/test/run` 比較新 home 與舊 home。

## 結果

- 差分在 scratch 的兩個 home 上再跑一次（新 home 只差 `aosargs.py` 與 `oaicli.py` 這段）：62 SAME、0 DIFF。
- 全套 `proto9/test/run`（機器負載 35～49，8 核）：新 home 2210 過 83 不過，舊 home 2235 過 58 不過；不過的全在 fit，都是 `require` 的 2000 ms 逾時，其餘 harness 兩邊 0 不過。
- 同時跑兩邊 fit（同樣負載）：新 1456 過 156 不過，舊 1462 過 150 不過，每條不過的都是逾時；`decl-check` 不匯入 `aosargs`，這次改動不在 fit 的路上。
- sol6 審碼：本線這段沒有會改輸出或弄壞呼叫端的地方；指出的 help 改成 `sys.exit(0)` 是 image-gen-1221 的改動，不是本線的。
- 收尾：`scratch down --rm`，`pgrep` 前後一樣。
