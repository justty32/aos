新人第 10 站複查（釘活樹裝的 `6a1836288`、haiku 兩隻）：兩隻都從手冊找到 `spec/agent/decl/source.json`、都寫了 `agent/meta.json`，decl 8／8 合，跟新人自己的判斷一致；K23、K24 消了，沒有新卡點。

# newcomer-r6-1222：新人第 10 站複查

← [12-22](../README.md)｜第五輪 [newcomer-r5-1222](../newcomer-r5-1222/README.md)｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)

依據：他的原話（12-22 選新人流程第 10 站複查）；線 newcomer-r6-1222。

## 結論

- **第 10 站兩隻都過。** 兩隻自己寫的 src 都有兩個 meta，`decl-check` 對 `spec/agent/decl/source.json` 都是 8／8 合。兩隻都說「合」，判斷跟結果一致。
- **K23 消了**：兩隻都照手冊 `source.md` 的「your own」打開了 `$AOS_HOME/spec/agent/decl/source.json`，再把 8 條 require 對跑著的 scribe 一條條手跑，全回 0。
- **K24 消了**：兩隻都寫了 `agent/meta.json`，內容是 `{"ext": []}`，照手冊的說法。第五輪 `nc-a` 漏的就是這個檔。
- **iface 改名 spec 沒留下問題**：釘的版本裡手冊、docs、規範 `agent/source.md`、根 README 都沒有 `iface` 這個字；新人讀的、跑的路徑都是 `spec/`。安裝裡 `iface -> spec` 的連結在，沒人用到。
- 沒有新卡點，K 編號不往下開（下一個仍是 K25）。

## 怎麼跑的

- `scratch up --line newcomer-r6-1222 --commit 6a1836288 --no-boot`，從 `git archive` 裝。`6a1836288` 就是活樹 12:15 換上的版本。
- 做法照第五輪：`nc-a`、`nc-b` 各一個假 HOME，只放根的 `README.md`、`README.zh-TW.md`、`LICENSE`、`LICENSE-docs`、`spec/`、`proto9/`，再 `git init` 加一個 commit。另外起一個 `127.0.0.1` 的假 OpenAI 端點，一律回 `FAKE-UP says hello.`。
- 新人用 `claude -p --model haiku` 跑，帶 `env -i`、`--strict-mcp-config`。
- 只走第 10 站，前面先走第 2、3 站裝好並起根。第 10 站的題目跟第五輪逐字一樣，也不提 decl。
- `nc-a`：58 秒、17 輪、0.021 美元、返回碼 0。`nc-b`：61 秒、20 輪、0.023 美元、返回碼 0。

## 結果（帶隊的人在新人外重查）

| 誰 | 寫了什麼 | 新人說 | 怎麼知道 | decl-check |
|---|---|---|---|---|
| `nc-a` | `.exec`（小 sh，exec `$AOS_HOME/lib/agent/agent-src`）、`meta.json`（ext 有 agent、mapping）、`agent/meta.json` `{"ext": []}`、`agent/llm`（openai-text 一行）、`agent/system.md` | 合 | 手冊 `source.md`「your own」→ `spec/agent/decl/source.json`、規範 `spec/agent/source.md`；8 條 require 手跑全 0 | **合 8／8** |
| `nc-b` | 同上五個檔 | 合 | 同上，自己寫了小 python 逐條跑 require | **合 8／8** |

- 帶隊的人用 repo 的 `proto9/test/decl/checker/decl-check <scribe 的 proc> --spec <只放 decl/source.json 的夾> -v` 驗，跟第五輪同法。
- 兩隻的根都回 `running`，`kernel ls -l` 列 `scribe running`。帶隊的人另外 `agent ask` 各一次，都回 `FAKE-UP says hello.`、返回碼 0。

## 小困惑，不算卡點

- 兩隻都說 `meta.json` 的 `mapping` 寫法不在 src 那幾頁，是看出廠的 `fsm-text` 學來的。手冊 `source.md` 其實有「exec metatable」一節，指到 `spec/base/main-metatable.md#/exec`，只是它們沒先看到。
- `nc-b`：手冊「your own」第一步寫的是「複製一個出廠的夾」，題目叫它自己寫，它覺得兩者有點衝突。
- 兩隻都說假端點回的是固定字，所以驗不到 system.md 有沒有送到模型。這是題目設計的限制，不是 aos 的問題。
- 安裝程式叫人把 export 加進 shell profile，兩隻都改成每個指令前自己 export。

## 痕跡與收尾

- 新人的 log 沒有通往 `~/aos/run`、`~/repo` 的路徑；`~/.claude/projects` 多了兩夾（`nc-a`、`nc-b`）。
- 兩個根 `aos-shutdown` 都回 0；假端點已停；沒剩 `newcomer-r6` 的行程。
- `scratch down --rm` 報了活樹別人的三個短行程在期間結束：agent-ops-1222 派 sol3 的 `dispatch.sh`、它的 `agent ask`、一次 `llm call`。都不是我們起的，跟前兩輪同一個原因。開跑時的其他活樹行程都在，`mnt` 掛載也在。`env/` 是帶隊的人手動刪的。
- 原始結果留在 `~/aos/scratch/newcomer-r6-1222/` 的 `keep/`、`briefs/`。

## 交給 alt 的

- 沒有要修的。上面的小困惑要不要動手冊（例如「your own」寫明也可以不複製、自己從頭寫），由 alt 看著辦。
