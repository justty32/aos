`llm-setup` 一行架好 `llm-proxy` 這個物件（一隻 agent，同時是 llm kernel）；這夾另有它系統提示的草稿；不裝，從 repo 直接跑。

# proto9/tool/llm：llm-proxy 的架設程式

← [proto9/tool](../README.md)｜規範：[spec/llm/kernel/as-llm](../../spec/llm/kernel/as-llm.md)
｜規劃：[llm-proxy-shape-1218](../../../thinking/2026-12/18/llm-proxy-shape-1218/README.md)（05 是這支程式）、[cost-llm-1217](../../../thinking/2026-12/17/cost-llm-1217/README.md)

## 這個物件

- X 是 `<上層>/kernel/procs/<名字>`（`--under`、`--name`；預設就是 `<根>/kernel/procs/llm-proxy`）。llm-proxy 是物件的預設名，公司那台 12-23 起叫 `api-proxy`。
- X 是從出廠的 `src/eca-claude`（`--source` 可換成別的有 `agent/` 的夾）起的一隻 eca，在它自己的 repo 做事，再帶上 llm（`ext add llm`），清單是 `agent`、`eca`、`llm`。
- llm 那一面是一支程式：這台的 fsm 打 `llm call` 都經過它，擋下或轉給 `localhost:4000` 的 litellm（樹外，使用者的）。agent 那一面是模型（「員工」），看線、按按鈕。
- 兩面共用一個位址、一個 `state`、一份 log（llm 的行以 `llm:` 開頭）、一個信箱。

## 一行

```sh
# 公司
AOS_HOME=~/aos/home proto9/tool/llm/llm-setup --root ~/aos/run/root --repo ~/repo/llm_proxy \
    --conf <名單檔> [--window <窗口的根>] [--env CLAUDE_CONFIG_DIR=<夾>] \
    --under ~/aos/run/root/kernel/procs/llms --name api-proxy
# 共用的那一隻：在根的 kernel/links.json 加一項 "kernel/srv/api-proxy": "kernel/procs/llms/kernel/procs/api-proxy"，再放連結
aos-link ~/aos/run/root
# 家機（根就是頂層 kernel 本身）
AOS_HOME=~/aos/home proto9/tool/llm/llm-setup --root ~/aos/run --repo ~/repo/llm_proxy --conf <名單檔>
```

- 路徑都寫絕對路徑（殼會展開 `~`）。`--root` 給掛載出來的路徑（`~/aos/mnt/…`）也行：先沿 `@real` 換成真的路徑再做；`--window`、`--under` 也一樣換。
- `--under`（起 X 的那個 kernel，預設 `--root`）只能是 `--root` 或它底下一串 `kernel/procs/<名字>`；`--name` 預設 `llm-proxy`，要合 `[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}`。給了空字串算用法不對。
- 名單檔放哪是節點自己定的（在它的 repo 裡），這支程式只建連結指過去。
- 同一份名單故意要第二隻：加 `--second`（各有自己的佇列、帳、上限；細節與 `--source` 見 [docs/01-steps](docs/01-steps.md)）。
- `--env` 只在第 1 步起 X 時交給 `kernel exec --env`（例如選模型跑在哪個 Claude 帳號）；X 已經在就用不到，會說一句。

## 不為省錢停它

帶著 llm 的物件，不為了省錢、也不因為員工閒著去停它或 `sleep` 它（全文見 [docs/02-files](docs/02-files.md#不為省錢停它07-第-2-題12-18-裁的)）。

## 其餘各段

> 超過 4 KB，按 `##` 標題拆開；本檔留前言、「這個物件」與「一行」，其餘各段在 `docs/` 的分檔。

| 分檔 | 涵蓋的段 |
|---|---|
| [docs/01-steps](docs/01-steps.md) | 五步（含重跑與返回碼）、不做的 |
| [docs/02-files](docs/02-files.md) | `X/llm/` 底下的檔、帳有兩本、不為省錢停它、提示草稿 |
