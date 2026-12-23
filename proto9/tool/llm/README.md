`llm-setup` 一行架好 `llm-proxy` 這個物件（一隻 agent，同時是 llm kernel）；這夾另有它系統提示的草稿；不裝，從 repo 直接跑。

# proto9/tool/llm：llm-proxy 的架設程式

← [proto9/tool](../README.md)｜規範：[spec/llm/kernel/as-llm](../../spec/llm/kernel/as-llm.md)
｜規劃：[llm-proxy-shape-1218](../../../thinking/2026-12/18/llm-proxy-shape-1218/README.md)（05 是這支程式）、[cost-llm-1217](../../../thinking/2026-12/17/cost-llm-1217/README.md)

## 這個物件

- X 是 `<上層>/kernel/procs/<名字>`（`--under`、`--name`；預設就是 `<根>/kernel/procs/llm-proxy`）。llm-proxy 是物件的預設名，公司那台 12-23 起叫 `api-proxy`。
- X 是從出廠的 `src/eca-claude` 起的一隻 eca，在它自己的 repo 做事，再帶上 llm（`ext add llm`），清單是 `agent`、`eca`、`llm`。
- llm 那一面是一支程式：這台的 fsm 打 `llm call` 都經過它，擋下或轉給 `localhost:4000` 的 litellm（樹外，使用者的）。agent 那一面是模型（「員工」），看線、按按鈕。
- 兩面共用一個位址、一個 `state`、一份 log（llm 的行以 `llm:` 開頭）、一個信箱。

## 一行

```sh
# 公司
AOS_HOME=~/aos/home proto9/tool/llm/llm-setup --root ~/aos/run/root --repo ~/repo/llm_proxy \
    --conf <名單檔> [--window <窗口的根>] [--env CLAUDE_CONFIG_DIR=<夾>] \
    --under ~/aos/run/root/kernel/procs/llms --name api-proxy
# 家機（根就是頂層 kernel 本身）
AOS_HOME=~/aos/home proto9/tool/llm/llm-setup --root ~/aos/run --repo ~/repo/llm_proxy --conf <名單檔>
```

- 路徑都寫絕對路徑（殼會展開 `~`）。`--root` 給掛載出來的路徑（`~/aos/mnt/…`）也行：先沿 `@real` 換成真的路徑再做；`--window`、`--under` 也一樣換。
- `--under`（起 X 的那個 kernel，預設 `--root`）只能是 `--root` 或它底下一串 `kernel/procs/<名字>`；`--name` 預設 `llm-proxy`，要合 `[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}`。給了空字串算用法不對。
- 名單檔放哪是節點自己定的（在它的 repo 裡），這支程式只建連結指過去。
- `--env` 只在第 1 步起 X 時交給 `kernel exec --env`（例如選模型跑在哪個 Claude 帳號）；X 已經在就用不到，會說一句。

## 五步

| 步 | 做什麼 | 已經做過時 |
|---|---|---|
| 1 | 在 `--under` 的 kernel 底下起 `--name`（預設在 `--root` 起 `llm-proxy`）：`$AOS_HOME/src/eca-claude`，cwd 是 `--repo`，log 在 `X/log` | 說「there already」跳過；X 在但沒在跑（stopped、sleeping）就停下、回 1，印怎麼起它 |
| 2 | 建連結 `X/llm/conf.json` → `--conf`。名單要在、要讀得成 JSON，不然停在這步、回 1（第 1 步起的 X 留著） | 同一條連結：跳過。是別的連結或檔：照說、不動、回 1（要換就自己刪掉再跑；llm 在 `ext rm`／`add llm` 時才重讀名單） |
| 3 | `aos req X ext add llm`，接著問 `X llm models` 一次 | `ext ls` 已經有 llm：跳過。失敗就停、回 1，前面的留著 |
| 4 | 有 `--window`：把 `"window"` 寫進 `X/llm/window.json`，其他鍵照留 | 一樣就跳過；不一樣就換，印原本的。沒給 `--window`：檔不動，說它有沒有窗口（沒有就什麼都不寄，只進 log 與告訴 X） |
| 5 | 印出還要人做的：每隻要走這條線的 fsm 換哪一行 llm（寫真的路徑：`'$AOS_HOME/bin/aos' req <X> llm call <preset>`（不用 `--from`：agent 在 stdin 裡自己報名））、`agent llm timeout 600`、這條線有哪些 preset、提示草稿在哪 | 每次都印 |

重跑：每一步先看做過沒有，所以可以一直重跑。X 已經在就**不重起它**，對話、信、帳都不碰。起的時候給過 `--under`、`--name`，重跑要照給；沒給對（那裡沒有 X 的夾，而樹裡往下一兩層別的 proc 的 `llm/conf.json` 已經連到同一個 `--conf`）就回 2、什麼都不做，並印該給哪兩個。公司那台的 X 已經在、只差 llm，所以只會做第 2、3 步（有 `--window` 再加第 4 步）。

返回碼：0 架好；1 某一步失敗（英文說哪一步、為什麼），前面做好的留著；2 用法不對（含上面那種會起出第二個 X 的），什麼都沒做。輸出都在 stdout、英文。

## 不做的

- 不開、不關 litellm；不叫模型。
- 不往 `--repo` 寫任何東西：名單、hook、提示都是 X 自己放在它的 repo。
- 不改任何 fsm 的 llm 行，只印出來（那一步要使用者在座）；也不改 X 自己的 llm 行與系統提示。
- 不寫 `$AOS_HOME`。

## X/llm/ 底下的檔

| 檔 | 是什麼 | 誰寫 |
|---|---|---|
| `conf.json` | 模型名單；通常是連結，指到節點自己 repo 裡的檔；名單裡的相對路徑從真的那個檔的夾算 | 節點；`llm-setup` 建連結 |
| `hooks.json`、`ledger/`、`status`、`models`、`presets` | 照舊 | L（llm 那一面的程式） |
| `limits.json` | 上限表 | 節點；`llm limit set` 改一列的 `max` |
| `hold.json` | 停線狀態（誰、從何時、到何時或沒寫、理由）；跨重起留著；沒有這個檔＝沒停 | L |
| `notify.json` | 員工能改的門檻（積壓幾顆、排頭等幾秒…）；缺的鍵用預設 | 節點 |
| `window.json` | `{"window": "<根>", "hold_first": 600, "hold_every": 21600, "bad_first": 1800, "bad_every": 7200}`；缺檔或缺鍵用這些；沒有 `"window"` 就什麼都不寄 | `llm-setup --window`、窗口 |
| `outbox.json` | 還沒寄出去的給窗口的信（最多 50 封，每 60 秒重試，空了就刪） | L |

`llm quiet`（免打擾）只在記憶體，重起就結束。

## 帳有兩本

| 哪一本 | 記什麼 |
|---|---|
| `X/llm/ledger/`、`X llm tokens` | 別人經過這條線問了多少 |
| `X/eca/usage.jsonl` | X 自己的模型花了多少（它的薪水，不經過這條線） |

問「這個物件花了多少」是第二本。兩本不加在一起。

## 不為省錢停它（07 第 2 題，12-18 裁的）

帶著 llm 的物件，不為了省錢、也不因為員工閒著去停它或 `sleep` 它：它一停，所有靠它想事情的 fsm 都停在那一輪。要停之前先看 `aos req X llm queue`。以後做 eca-sleep、列「閒著的 agent」清單時跳過它。這一條只是規矩，程式不擋（規範 `as-llm` 的「Not stopped to save」）。

另外兩條：X 自己的模型（`X agent llm`）不可以指到 X 自己；刪 X（`kernel rm --kill`）會把帳、停線狀態、上限表一起刪掉，這支程式能把殼重建，帳救不回。

## 提示草稿

[prompt.md](prompt.md)（英文，正本）與 [prompt.zh.md](prompt.zh.md)（中文對照）：身分那一句、19 的七句、每個按鈕一行、兩本帳、「自己的模型不指到自己」。由窗口定稿，放進 X 自己的 repo；這邊的線不寫那個 repo。
