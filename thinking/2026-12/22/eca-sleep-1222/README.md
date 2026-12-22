線 eca-sleep-1222 的入口：查了 eca-sleep 剩下的事，結論是補連結不是小修、要使用者先選，這裡列選項，程式沒改。

# eca-sleep-1222

- 起因：進度 `after-promote-fixes` 第 4 條（eca-sleep 要被叫成 `X/eca/bin/sleep` 才生效，沒人做連結、規範沒寫）。使用者 12-17「eca-sleep不急著做。」，12-22「都派出去」。
- 背景：[p9-sleep-1214](../../14/p9-sleep-1214/README.md) 的[計畫](../../14/p9-sleep-1214/計畫.md)與[審查](../../14/p9-sleep-1214/審查.md)。

## 查到的

1. 四步計畫：① agent 在 `X/agent/status` 寫 `pending:` 行 ② `eca-sleep` 本身 ③ 接上（做 `X/eca/bin/sleep` 連結、`eca-llm` 與畫面把 `X/eca/bin` 放 PATH 最前）④ PreToolUse hook `eca-wait-hook`。
2. 只做了第 2 步（`d2714721d`），現在在 `proto9/lib/agent/eca/eca-sleep`、`ecasleep.py`。它的測試 `34r-eca-sleep.sh` 在 12-14 使用者要刪全部測試時一起刪了（`7c5891250`），現在沒有測試。
3. 第 1 步沒做：`proto9/lib` 裡沒有誰寫 `pending:`。
4. 規範 `proto9/spec/agent/eca/` 沒提 sleep；只有 `lib/agent/eca/README.md` 一行說「這棵樹裡沒有誰幫 agent 做這個連結」。

## 為什麼不是小修

只補連結（第 3 步）會改 agent 的行為，又沒有第 1 步撐著：
- 30～600 秒的 sleep 永遠叫不醒（沒人寫 `pending:`），只是換成 python 照睡；
- 超過 600 秒與 `infinity` 改成立刻退 75，agent 原本能跑的腳本會壞。

所以「接上」就是第 1、3 步，是新行為；連結、PATH、規範要一起定。沒派 sol4，沒改程式。

## 要使用者選

- **甲：照計畫做第 1、3 步**（不做第 4 步 hook）。agent 寫 `pending:`、eca 起 CLI 時做連結並放 PATH 最前、規範 eca 加一節、補測試（替身 claude）。要另外放行：換版後用真 CLI 驗審查列的六項（PATH 第一項、Claude Code 自己擋前景 sleep 的門檻、模型會不會改用 timer 等）。審查也提到 Claude Code 的 Bash 工具已擋前景 sleep，實際收益可能比 12-14 想的小。
- **乙：甲但先不拒長的**：超過 600 秒照睡，只做「叫得醒」。改計畫語意，風險小一點。
- **丙：收掉**：刪 `eca-sleep`、`ecasleep.py` 與 README、docs 那兩行，進度這條刪掉；要時從 `d2714721d` 拿回。
- **丁：維持不急**：程式留著不接，進度這條照留。

推薦：要這功能就選甲；不想再花力氣就選丙（現在是沒人叫、沒測試的程式）。
