← [回入口](index.md)｜下一份：[02-模型端點](model-endpoints.md)｜每台怎麼設、怎麼起樹：[03-換機](../../skills/setup-machine/SKILL.md)

## 跨機 / 離線差異

兩台輪流開發：家裡 Manjaro Linux、公司 WSL2 Ubuntu，repo 都在 `~/repo/aos`（家機使用者 11-13 晚「~/repo/aos」）。沒有 CI 差異，全部驗證都由 agent 跑。兩台都可能是當下這台，所以**開場先確認在哪台、LLM 走哪個端點**。

**跑起來的東西不跟著機器搬**：每台各跑各的活樹（兩台都是 `~/aos/run`，公司那台 12-16 起），見 [dev-env「proto9」](index.md#proto9裝起停換版現在跑的)；不跟著 git 搬（使用者 11-23「直接變成.stack，然後把它git ignore，就這樣。換機那一套就不用了。」）。殼設定與帳號看[每台設定說明書](../../skills/setup-machine/SKILL.md)。

**公司那台**：公司 WSL（Ubuntu），repo 在 `~/repo/aos`（唯一一份）；codex 直接叫 `codex`（`~/.local/bin/codex` 是指向新版原生執行檔的捷徑，見 [公司 WSL](company-wsl.md)），另有 `~/.local/bin/claude`（另一個帳號，設定夾 `~/.claude-alt`）。`~/projs/aos`（歷史改寫前的舊 clone）別用。這台 codex／claude 程序數要少（見 [公司 WSL](company-wsl.md)）。

**公司那台（Windows 側）補充**：

這台 Windows 上 repo 也在 `C:\code\mine\simple_tools\aos`（git bash `/c/code/mine/simple_tools/aos`）；在 WSL 建置用 WSL 裡的 clone `~/repo/aos`，不要在 `/mnt/c` 底下跑（見[入口](index.md)）。git bash 的 `python3` 是假捷徑，跑 python 走 `wsl -e bash -lc 'cd ~/repo/aos && …'`。

codex 在 Windows 的登入已失效（WSL 重新 `codex login` 後同帳號 refresh token 輪替、Windows 那份被撤銷），**固定走 WSL 那份**，別兩邊輪流登入。寫法：`wsl -e bash -lc "cd /mnt/c/code/mine/simple_tools/aos && codex exec --approve-for-me -m <slug> - < '<提示檔的 /mnt/c 路徑>' > '<log>' 2>&1; echo EXIT=\$? >> '<log>'"`，提示寫成檔用 `-` 從 stdin 讀（slug 見 [aos-teams](../../skills/dispatch/team-card.md)）。

`--approve-for-me` 已含 workspace-write 沙盒，**不能**同時給 `-s`；沙盒預設不給網路，要 HTTP 加 `-c sandbox_workspace_write.network_access=true`。Bash 工具背景工作上限 10 分鐘，更久的在 WSL 內 `setsid nohup bash queue.sh &` 脫離，等 log 出現 `^EXIT=`。會改同幾個檔的多個 codex 任務**串成佇列**（下一個先 `until grep -q '^EXIT=' 前一個.log; do sleep 10; done`），不並行。最終報告在 log 最後一個 `^codex$` 行之後。

**公司這台的本機模型**：LM Studio 由使用者自己開（使用者 11-06：「本地lmstudio我開起來了，可以用」），開著時 WSL 直接連 `http://localhost:1234/v1`（WSL 是 mirrored 網路；server 用 `lms.exe`〔`/mnt/c/Users/WG-Guanyu/.lmstudio/bin/`〕`server start -p 1234`，不用 `--bind`）。mirrored 網路下，連 127.0.0.1 上沒人聽的 port 不會立刻被拒，要等到逾時（沒設逾時的程式約 127 秒；`::1` 會立刻拒）。aos 的 llm_http 連線逾時預設 10 秒，可在 llm kernel 每個端點包設 `connect_timeout_s`；litellm 開機時探 ollama 也會撞到這個而變慢。**別長時間連跑**：這台跑模型推論會讓整台 Windows 當機（先黑屏，疑似內顯被推論卡死）；用完關不關由使用者決定（`lms.exe server stop`、`unload --all`）。真腦驗收不用這台的小模型，走 eca，見 [02-模型端點](model-endpoints.md)「公司機只用 eca 驗真腦」。**不用區網 `192.168.1.146` 的 ollama**（使用者 10-15：「那就都用本地的就好，別碰146」）。

## 外部工具與 env var

| 名稱 | 用途 | 怎麼取得 / 設定 |
|------|------|----------------|
| g++ ≥ 10、gcc、make、ar | 建 C++（`proto8/install.py` 必需；nlohmann json 是收進 repo 的單檔，不用 vcpkg、CMake）| 系統套件；`python3 install.py --check` 只查相依，選配工具只列表 |
| codex CLI（`/usr/bin/codex`）| 家機實測 9 個 slug 可用；清單、呼叫與沙箱見 [aos-teams](../../skills/dispatch/team-card.md) | 已裝；需要的登入由使用者做 |
| LiteLLM 代理（`localhost:4000/v1`）| 真模型實測的預設端點，見下方「模型端點」| 家機已架好（使用者自己的 `~/repo/llm_proxy`，`litellm --config ./litellm.yaml --port 4000`，不用 api_key）；公司 WSL 12-23 起是常駐的 systemd user unit `llm-proxy-4000.service`（跑 `~/repo/llm_proxy/start_litellm.sh`，litellm 1.87.5），歸 api-proxy 那隻 agent：別人不起、不停，連不上就回報；`/v1/models` 不用 key |
| LM Studio（`localhost:1234`）| 本機真模型（吃 GPU）| 使用者開著才在；換模型前先 unload 舊的；並行實測取鎖見 [resources](../team/resources.md) |
| 外部 LLM 帳號（Claude OAuth 等）| T5 agent loop 真模型實測 | 要使用者登入 → 新題當場問（他不在就只記進度；見 [common/user.md](../../user.md)），進度記在 [progress.json](../../progress.json)、標「等使用者」；金鑰不進 repo |
