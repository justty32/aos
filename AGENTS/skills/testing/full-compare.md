這份是 proto9 的「整套驗法」清單：換版或搬夾前後，在暫存夾裝兩份、照同一張 65 個呼叫的單子各走一遍、輸出要一行不差；腳本不進 repo，照這份在各台暫存夾重做。

← [入口](SKILL.md)

依據：使用者 12-15（experiments-audit 第 2 題照推薦）「腳本不回 repo；repo 放一份整套驗法清單，搬夾前後各跑一遍」；12-17（公司）promote-1217 第 5 題選甲。由來與第一次實跑見 [promote-1217/05](../../../thinking/2026-12/17/promote-1217/05-整套驗法.md)。它不驗規範對不對，只看「裝得起來、每一種東西叫得動、前後一樣」。

## 怎麼比

```sh
T=~/aos/scratch/<這次的夾>
git archive <commit> proto9 | tar -x -C $T/g        # 只取 commit 過的（工作樹的改動：用一份丟棄的 GIT_INDEX_FILE 做 tree 再 archive）
$T/g/proto9/install/install --commit <commit> $T/h   # 裝到暫存夾，不碰活樹
walk.sh $T/h $T/r > after.txt                       # 65 個呼叫，約七秒
diff base.txt after.txt                             # 要一行都不差
```

- `base.txt` 用改之前的 commit 存。故意改了行為的那一次，交完重存。
- 先證明尺是穩的：同一個 commit 分開裝兩份（路徑不同）各走一遍，兩份要一樣。

## 走一遍的規矩

1. 環境清乾淨：每個呼叫都 `env -i`，只留 `HOME`、`PATH`（`<home>/bin:/usr/bin:/bin`）、`AOS_HOME`，碰不到活樹（[02](isolation.md)）。殼的 alias 指著活樹，腳本用 bash 跑、寫完整路徑。
2. 在暫存夾起一棵小樹，照下面的單子叫，每一次印「`## 叫了什麼`、輸出（含 stderr）、`[rc N]`」。stdin 不給就接 `/dev/null`。
3. 輸出替換（順序照寫）：工作夾 → `WORK`；home → `HOME`；根 → `ROOT`；`20YY-MM-DDT…`（`Z` 或 `+hh:mm` 結尾）→ `TIME`；`HOME/lib/<任意層的夾>/` → `LIB:`（搬夾前後印的路徑比起來一樣）；`pid 數字` → `pid N`。
4. 最後 `aos-shutdown`。只收自己起的，不叫真模型。跑完查 `pgrep -af <暫存夾>` 沒有留下行程。

## 單子（65 個）

名字：根 `R`；`k`＝`R` 底下的 kernel；`a`、`b`＝`k` 底下兩隻 `src/human`；`m`＝`R` 底下的 llm kernel（`src/llm`）。

| 段 | 叫什麼 | 幾個 |
|---|---|---|
| 起樹 | `aos-boot R`；`kernel exec --name k <home>/src/kernel`；`k` 底下 `kernel exec --name a --cwd <工作夾> <home>/src/human`、`b` 同樣；`R` 底下 `kernel exec --name m <home>/src/llm`；之後 `sleep 1` | 5 |
| 每一級的 help | `aos help` 問 `R`、`k`、`a`、`m`；問 `R` 的 `kernel`、`kernel exec`、`kernel ls`；問 `a` 的 `agent`、`agent say`、`agent history`、`agent llm`、`agent tools`、`agent hook`、`agent timer`、`agent mail`、`agent ctl`、`ext`、`agent ext`；問 `m` 的 `llm`、`llm call`、`llm models`、`proc hook`（最後這個回 2，當「該回 2」的樣本） | 22 |
| 看 | `R` 的 `kernel ls -l`；`k` 的 `kernel ls -j`；`a` 的 `state`、`src`、`cwd`、`ext ls`、`agent ext ls`、`agent llm` | 8 |
| 對話 | `a` 的 `agent ask -t 20 hello`（人當 llm 的固定回話）；`agent llm set <home 裡的 fake-llm> --model fake`（用 `find <home>/lib -name fake-llm -type f` 找，不寫死夾） | 2 |
| 工具 | `agent ext add tools-call`；`agent tools add --name add <home>/tool/demo/add`；`agent tools ls`、`ls -j`；`agent tools call add`，stdin 給 `{"a": 2, "b": 3}`（回 5）；`agent ask -t 20 'use add {"a": 2, "b": 3}'`（回 `tool results: 5`） | 6 |
| hook | `agent hook done add --name note -- /bin/sh -c "cat > <工作夾>/hook-ran"`；`agent ask -t 20 "show tools"`；`sleep 1`；`ls <工作夾>/hook-ran`；`agent history ls`、`agent tokens`；`agent hook ls -a` | 6 |
| 信 | `a` 的 `agent mail send --to <b> hi`，stdin 給 `a letter`；`sleep 1`；`b` 的 `agent mail ls`、`agent mail show --keep 1` | 3 |
| timer | `a` 的 `agent timer add --name t1 --after 3600 -- <a> agent emit tick`；`agent timer ls` | 2 |
| llm kernel | `m` 的 `llm models`（列出假模型） | 1 |
| 該失敗的 | `a` 的 `agent bogus`、`bogus`；`R` 的 `kernel bogus`（都回 2）；`R/nowhere` 的 `state`（回 127）；`k` 的 `kernel kill nobody`（回 1） | 5 |
| 停了再起 | `aos-shutdown R`；`aos-boot R`；`sleep 1`；`k` 的 `kernel ls -l`（都醒了）；`a` 的 `agent history ls`（對話還在）；`aos-shutdown R` | 5 |

預期（HEAD `5784a39ce`，12-17 公司實跑）：338 行；59 個回 0，回 2 的 4 個、回 1 的 1 個、回 127 的 1 個。

## 走一遍看不到的，另外查

| 查什麼 | 怎麼查 |
|---|---|
| 裝出來的樹沒變 | 前後各裝一份，`diff -r --no-dereference`，只該差 `doc/installed-from` |
| 寫進 run 樹的程式路徑都指得到 | 走完掃那棵小樹：每條連結、每個 json 裡 `…/lib/…` 的路徑，檔在不在、能不能跑 |
| 舊路徑還能用（搬夾時） | 做一個 `.exec` 指到舊路徑的原始碼夾，起得來、答得出 |
| 籠子 | 有 bwrap 的機器起一隻 `--ns` 的，問 `state` |
| eca | 起 `src/eca-claude` 不講話，看 `eca/mcp.json`、`eca/a2a/settings.json` 裡每個路徑都在 |
| 規範 | `proto9/spec/spec/.exec` 兩棵樹 |
| 真模型、真畫面、真網頁 | 換活樹之後由窗口做，agent 在暫存夾驗不到 |

## 掃活樹記著的路徑（只讀）

```sh
cd ~/aos/run
find . -type l -printf '%l\n' | grep -o 'lib/[a-z0-9-]*/[A-Za-z0-9_./-]*' | sort | uniq -c
grep -rIoh --exclude='*.jsonl' --exclude='*.log' 'lib/agent-1207/[A-Za-z0-9_./-]*\|lib/aos/[A-Za-z0-9_./-]*' . | sort | uniq -c
```

換版前跑一次存起來，換版後再跑一次比。`*.jsonl` 與 log 是舊紀錄，不算。
