# tools 的用法

指令清單在 [tools/_index.json](tools/_index.json)。下面的路徑從 repo 根算；參數看各支的 `--help` 或檔頭。

## 交件與收工

| 指令 | 做什麼 |
| --- | --- |
| `AGENTS/tools/commit-request` | 交件排隊：`claim`、`submit`、`--op progress_set` |
| `AGENTS/tools/hand-in NAME` | 檢查 `~/aos/scratch/NAME.files` 與 `NAME.msg`，過了才交件 |
| `AGENTS/tools/end-check` | 收工檢查改到的檔，只印不過的 |
| `AGENTS/tools/push-main` | 拿交件的同一把鎖把 `main` 推到 origin；窗口用 |

## 進度與巡查

| 指令 | 做什麼 |
| --- | --- |
| `AGENTS/tools/progress-view` | 看進度摘要；`freeze` 看凍結的，給類名或鍵看全文 |
| `AGENTS/tools/waiting-reinstall` | 列出在等下次換版的進度條目 |
| `AGENTS/tools/repo-check` | 印一頁 repo 現況 |
| `AGENTS/tools/tree-check` | 用唯讀請求走遍一棵 aos 樹，印一頁樹況 |
| `AGENTS/tools/tree-draw` | 把 aos 樹畫成文字圖，可另出一頁 HTML |
| `AGENTS/tools/scratch-sweep` | 列出很久沒動的暫存項目，`--apply` 才刪 |

## 暫存環境與對樹發請求

| 指令 | 做什麼 |
| --- | --- |
| `AGENTS/tools/scratch` | `up --line <線>` 起一套暫存 aos，`run <env> -- <指令>` 在裡面跑，`down <env> [--rm]` 收掉 |
| `AGENTS/tools/aos-clean` | 只留 HOME、PATH、AOS_HOME 再跑 `aos`，窗口對樹發零星請求用 |

## 子資料夾

| 路徑 | 放什麼 |
| --- | --- |
| `AGENTS/tools/codemap/` | `codemap --ws impl\|keep\|main` 重產工位的 `map.md`；`codemap <夾>…` 看任一夾的地圖 |
| `AGENTS/tools/spec-zh/` | 中文規範的產生與同步，見 [notes/dev/spec-zh.md](notes/dev/spec-zh.md) |
| `AGENTS/tools/tidy/` | `aos-mv`（搬 proc）、`aos-refs`（找誰指著某個 proc）、`tabledb.py`（讀寫資料檔）、`fix_moved_links.py`、`find_big_lists.py` |
| `AGENTS/tools/agent/` | `agents-check`：檢查 `AGENTS/`，`end-check` 會呼叫它；`lib-find`：用關鍵字找 library 的葉子 |
| `AGENTS/tools/normal/` | 共用小工具，見下表 |

`tools/normal/` 裡：

| 工具 | 做什麼 |
| --- | --- |
| [waitdone](tools/normal/waitdone/README.md) | 在背景等 agent-fsm 的 agent 回答完 |
| [doc-run](tools/normal/doc-run/README.md) | 照跑教學頁裡的指令來測那一頁 |
| [scan](tools/normal/scan/README.md) | 發布前掃私人值與金鑰 |
| [fsm-guard](tools/normal/fsm-guard/README.md) | agent-fsm 的 before_tool 守門程式 |
| [quiet](tools/normal/quiet/README.md) | 安靜時間的說明頁；它指的 `quiet.py` 今天不在 repo 裡 |

## 改了工具之後的測試

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s AGENTS/tools -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s AGENTS/tools/spec-zh -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s AGENTS/tools/agent/agents-check -p 'test_*.py'
```

這些單元測試不需要跑著的 aos。proto9 的全部測試是 `proto9/test/run <home> [--base <舊 home>]`。
