出廠的 llm 是假的；這份說手上有 API 端點或 CLI 時怎麼接一個真的模型。

[English](02-model.md) | 繁體中文

← [入口](../README.zh-TW.md)｜涵蓋：先接一個模型（出廠的 llm 是假的）｜上一份 [01-tree-and-run](01-tree-and-run.zh-TW.md)｜下一份 [03-update-and-faq](03-update-and-faq.zh-TW.md)

## 先接一個模型（出廠的 llm 是假的）

出廠的 [`src/llm`](../../src/llm/llm/conf.json) 是 **fake**：只有假模型 `fake`，不連網，只回 `echo: <你說的話>`；`fsm-text` 要的 `smart-good` 它也沒有。要真的用，**至少準備一項**：

| 你有的 | 怎麼接 | 要改的檔 |
|---|---|---|
| 能打通的 OpenAI 相容 API 端點（加金鑰） | 甲：起 `src/fsm-text` 後換它的 llm（下面第一行）；乙：自己做一隻 llm kernel 登記 `smart-good`，fsm 起時給 `--env AOS_LLM_KERNEL=<它的根>` | [fsm-text/agent/llm](../../src/fsm-text/agent/llm)、[llm/conf.json](../../src/llm/llm/conf.json) |
| eca 支援的 CLI 之一（裝好、登入過）：Claude Code、codex、pi、agy | Claude Code 直接起 `src/eca-claude`（[01](01-tree-and-run.zh-TW.md)「起停」第二行）；agy 起範例 `proto9/example/agy`；codex、pi 照甲起 `src/eca-claude` 再 `agent llm set $AOS_HOME/bin/aos-eca-llm codex`（或 `pi`） | [eca-claude/agent/llm](../../src/eca-claude/agent/llm)、[example/agy/agent/llm](../../example/agy/agent/llm) |

```sh
# 甲：起一隻 fsm-text（沒給 AOS_LLM_KERNEL 也起得來），換它的 llm；金鑰檔放 $AOS_HOME 外面
aos req ~/aos/run/root kernel exec --name f1 --cwd <工作夾> $AOS_HOME/src/fsm-text
aos req ~/aos/run/root/kernel/procs/f1 agent llm set $AOS_HOME/lib/llm/openai-text --url https://<主機>/v1/chat/completions --model <上游的真名> --key-file <金鑰檔>
# 乙：$AOS_HOME 外面開夾 L：抄出廠的 llm 夾（.exec 小程式、meta.json 的 mapping、llm/conf.json），改 L/llm/conf.json，再 kernel exec L
cp -r $AOS_HOME/src/llm L
# L/llm/conf.json 改成（以下一行）：
{"models": [{"name": "smart-good", "about": "…", "openai": {"url": "https://<主機>/v1/chat/completions", "model": "<上游的真名>"}, "key_file": "<金鑰檔>"}], "presets": []}
```

還沒有模型？用假模型看它答一句（`fsm-text` 要的是 `smart-good`，假的沒有這個名字）：

```sh
aos req ~/aos/run/root kernel exec --name llm $AOS_HOME/src/llm
aos req ~/aos/run/root kernel exec --name f1 --cwd <工作夾> $AOS_HOME/src/fsm-text
aos req ~/aos/run/root/kernel/procs/f1 agent llm set $AOS_HOME/bin/aos req ~/aos/run/root/kernel/procs/llm llm call --model fake
aos req ~/aos/run/root/kernel/procs/f1 agent ask -t 20 hello   # 印出 echo: hello
```

`agent llm set` 只改那一隻。之後新起的（包括它底下的）還是用原始碼夾寫的 llm：各自設一次，或像乙那樣用 `--env AOS_LLM_KERNEL=<它的根>` 起。

金鑰檔只能自己讀（`chmod 600 <金鑰檔>`），別人讀得到就不用（甲、乙都一樣）；端點不用金鑰就別給 `--key-file`，檔裡寫什麼，答案裡的那個字都會被遮成 `***`；甲的 `agent llm set` 不查，第一次 `agent ask` 才查、退 3。`agent llm set` 成功時不印字（退 0）；用 `aos req ~/aos/run/root/kernel/procs/f1 agent ask -t 60 "Say OK in one word."` 問一句，驗接上沒。

**本機小模型**（約 1 到 3 B，用 llama.cpp 的 `llama-server` 或別的會照 JSON schema 出字的伺服器跑）很少自己叫工具。甲那行把 `openai-text` 換成 `$AOS_HOME/lib/llm/openai-step`，旗標一樣：它一次只帶模型走一小步，答案到 400 token 就停。要留在 `openai-text` 就加 `--max-tokens 400`：不給上限，小模型可能一直重複到上下文滿。`openai-text` 自己不設上限，因為大模型可能真的要長答案。

乙抄的 `L/.exec` 是讀 `AOS_HOME` 的小程式（不是連結），L 放哪都行、安裝搬了也照跑；`llm models` 對一次名字；`fsm-image` 要 `smart-and-can-see-image` 加 `"media": ["image"]`；`fsm-image-gen` 要 `smart-and-can-draw-image` 加 `"media": ["image"]` 與 `"media_out": ["image"]`（規範 `llm/kernel/impl/main.md`）。
