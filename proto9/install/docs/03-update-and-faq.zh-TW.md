裝好的樹怎麼換版，以及裝好以後常見的幾個問題。

[English](03-update-and-faq.md) | 繁體中文

← [入口](../README.zh-TW.md)｜涵蓋：換版、常見問題｜上一份 [02-model](02-model.zh-TW.md)｜下一份 [04-files-and-texts](04-files-and-texts.zh-TW.md)

## 換版

```sh
aos-shutdown R && rm -rf "$AOS_HOME" && proto9/install/install "$AOS_HOME" && aos-boot R
```

一定裝回同一個路徑（樹裡記的都是指進 `$AOS_HOME` 的絕對路徑）。先停再裝；沒停就裝，跑著的用舊程式到下次重起。退回＝checkout 舊 commit 再做一次。
從 commit `6368acd42` 或更舊的安裝換上來：那時固定連結 `R/kernel/srv/<角色>` 由 `kernel srv` 管，舊 kernel 停的時候自己拿掉；現在改由 `R/kernel/links.json` 這個檔記，沒有人會替你填。看換上後第一次 `aos-boot` 印的話（只有那一次看得出來）：它給出要放進檔裡的那一行。照著放，跑 `aos-link R`，再用 `aos-link --check R` 看一遍；不做的話走這些路徑的都找不到東西（例如 eca 找不到 eca kernel）。
舊的 agent 留著舊的系統提示與工具，要新的就重起一隻。只裝 commit 過的：`git archive HEAD proto9 | tar -x -C <暫存夾>`，跑那份的 `install --commit <雜湊> "$AOS_HOME"`。

開發者附註（在 repo 裡換版的人）：安裝程式末尾若印 `warning: … neither installed nor declared`（結束碼 3），是 `proto9/tool/` 有一套沒歸類，照訊息補進 `install` 的 `tool_installed` 或 `tool_not_installed`。
再跑 `AGENTS/tools/waiting-reinstall` 列出標了「等換版：」的進度條（條目的 `next` 以「等換版：」起頭），逐條改。

## 常見問題

- **eca 做事會問人嗎？** 不會：`agent/llm` 帶 `--dangerously-skip-permissions`。不要就 `aos req X agent llm set …` 換旗標。
- **第一次開畫面卡住？** Claude Code 在問信不信任這個夾：接畫面答一次，之前外面的話投不進去。
- **`exec --ns` 說缺 bwrap？** 把 proc 關進沙盒（`--ns`）要 bubblewrap：裝系統的 `bubblewrap` 套件。別的都不用它。
- **log 在哪？** 預設不寫；`kernel exec --log log.txt …`（最上層 `aos-boot --log log.txt R`）才寫進本體的 `log.txt`。
- **重起後 agent 沒回來？** 名單 `K/kernel/registry.json` 預設開；`K/kernel/conf.json` 寫 `{"registry": "off"}` 才關，關了就不叫醒。
- **另一個 Claude 帳號？** `aos req R kernel exec --name alt --env CLAUDE_CONFIG_DIR=$HOME/.claude-alt $AOS_HOME/src/kernel`，再往 alt 底下起 eca。
- **改了 `src/` 裡的東西？** 重裝會蓋回去：複製到外面再改，從那裡 `kernel exec`。
