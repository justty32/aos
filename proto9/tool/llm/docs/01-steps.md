`llm-setup` 做哪五步、重跑會怎樣、返回碼與它不做的事。

← [README](../README.md)

## 五步

| 步 | 做什麼 | 已經做過時 |
|---|---|---|
| 1 | 在 `--under` 的 kernel 底下起 `--name`（預設在 `--root` 起 `llm-proxy`）：`--source`（預設 `$AOS_HOME/src/eca-claude`），cwd 是 `--repo`，log 在 `X/log` | 說「there already」跳過；X 在但沒在跑（stopped、sleeping）就停下、回 1，印怎麼起它 |
| 2 | 建連結 `X/llm/conf.json` → `--conf`。名單要在、要讀得成 JSON（起 X 之前就先讀；讀不成什麼都不起、回 1） | 連到同一個檔的連結：跳過。是別的連結或檔：照說、不動、回 1（要換就自己刪掉再跑；llm 在 `ext rm`／`add llm` 時才重讀名單） |
| 3 | `aos req X ext add llm`，接著問 `X llm models` 一次 | `ext ls` 已經有 llm：跳過。失敗就停、回 1，前面的留著 |
| 4 | 有 `--window`：把 `"window"` 寫進 `X/llm/window.json`，其他鍵照留 | 一樣就跳過；不一樣就換，印原本的。沒給 `--window`：檔不動，說它有沒有窗口（沒有就什麼都不寄，只進 log 與告訴 X） |
| 5 | 印出還要人做的：每隻要走這條線的 fsm 換哪一行 llm（寫真的路徑：`'$AOS_HOME/bin/aos' req <X> llm call <preset>`（不用 `--from`：agent 在 stdin 裡自己報名））、`agent llm timeout 600`、這條線有哪些 preset、提示草稿在哪 | 每次都印 |

重跑：每一步先看做過沒有，所以可以一直重跑。X 已經在就**不重起它**，對話、信、帳都不碰。起的時候給過 `--under`、`--name`，重跑要照給；沒給對（樹裡別的 proc 的 `llm/conf.json` 已經連到同一個名單檔，而 X 不是「在跑、自己也連著它」）就回 2、什麼都不做，並印該給哪兩個（也說：故意要起第二隻就給 `--second`）。X 在跑但不是 agent（`ext ls` 沒有 `agent`）就回 1、什麼都不改。公司那台已經全部架好（現在是 `llms/api-proxy`），用同樣的選項（含 `--under`、`--name`）重跑只會一路跳過、印出第 5 步。

共用的那一隻架好後，在根的 `kernel/links.json` 加一項 `"kernel/srv/api-proxy": "<它相對於根的位置>"`，跑一次 `aos-link <根>`（`llm-setup` 不做這步）；之後大家寫根的 `kernel/srv/api-proxy`。

## `--second`：同一份名單故意起第二隻

旗標，不帶值。給了就不因為「別的 proc 已經連到這份名單」而拒絕，改印一行說是哪一隻也在用；沒有別人在用時什麼都不多印。兩隻只共用名單這個檔：佇列、帳、上限表各在自己的 `llm/` 底下。名單裡的並發上限與上限表也是各算各的，所以打到上游的量最多是兩隻相加。重跑第二隻時不給 `--second` 也行（它在跑、自己連著名單）。X 已經在時給 `--second`，印一行：它已經在、沒起新的，要另一隻就用 `--name` 換名字。

## `--source <夾>`：X 從哪起

絕對路徑，或 `$AOS_HOME/…`（`$AOS_HOME` 可以加單引號原樣給，程式自己展開）；預設 `$AOS_HOME/src/eca-claude`。只在起 X 時用。X 還不在時，做任何事之前先看：夾裡要有 `agent/`（X 要是 agent），沒有就回 2；X 已經在就不看夾，照舊說它是從哪起的，跟 `--source` 不同時再說一句沒套用。

## 返回碼

返回碼：0 架好；1 某一步失敗（英文說哪一步、為什麼），前面做好的留著；2 用法不對（含上面那種沒給 `--second` 卻會起出第二個 X 的），什麼都沒做。輸出都在 stdout、英文。

## 不做的

- 不開、不關 litellm；不叫模型。
- 不往 `--repo` 寫任何東西：名單、hook、提示都是 X 自己放在它的 repo。
- 不改任何 fsm 的 llm 行，只印出來（那一步要使用者在座）；也不改 X 自己的 llm 行與系統提示。
- 不寫 `$AOS_HOME`。
