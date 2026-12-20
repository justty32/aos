重裝後（c2710b86d）活樹上 decl-v1 與暫存樹上 eca-override、eca-interject 的檢查，四項都過，活樹與行程沒動。

# decl-v1（活樹，唯讀）
- 14 個本體都跑：根 kernel、llm-proxy、peer-comp-wsl、repo-aos、user 四個 kernel／agent，加 repo-aos 下 argon、astra、fable、fsm-claude、main、opus、spec-translator，user 下 butler、tg。
- `aos decl --check`：14 個全部 0 mismatch、0 not declared、0 unresolved、0 clash（每個 agent 有 4 條 `agent hook <event>` 因為鍵裡有 <name> 被略過，不算錯）。
- `aos decl --claims`：14 個都有 aos-spec/proc。
- `x.json`：14 個都只有 decl、from、include（aos-spec/proc，kernel 另有 base/ext）與 calls 的額外條；tg 沒有額外條。
- `aos help X agent timer`：有 agent 的 11 個本體（llm-proxy、peer-comp-wsl、user、argon、astra、fable、fsm-claude、main、opus、spec-translator、butler）都正常印；兩個 kernel 與 tg 沒有 agent 這個字，退 2 是預期。

# eca-override（暫存樹 verify-1220，真 Claude Code haiku）
1. `agent history rm 1` 在 eca 上：退 2，一行 error（「this agent is an eca … history rm is refused (nothing changed)」）。
2. 刪掉 `eca/claude/system.json`（像 main）後畫面外一輪：CLI 的 argv 有 `--resume <sid> --system-prompt-snapshot off`，並寫回 sha=unknown。
3. 開畫面（tmux -L）投一輪 `sleep 60`，`ctl cancel` 退 0；pane 出現「⎿ Interrupted · What should Claude do instead?」，歷史裡這一輪被丟掉。

# eca-interject
畫面關著，一輪跑 `sleep 20 && echo done`，跑到第 6 秒再 say「Also tell me the word BANANA.」：歷史是 user｜user｜assistant（「The command printed `done`. BANANA.」），usage.jsonl 這一輪只一列，同一個 CLI 行程。

# 收尾
`scratch down --rm` ok；前後 pgrep 25 行、行程號與內容都一樣。開畫面時有一個「信任這個夾」的問答，在暫存夾裡按了 Yes。
