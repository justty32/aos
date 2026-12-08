# 交接書草稿：wf/progress.json 收掉已結的 1 條，照題 4 把 28 條 proto8 尾巴收進留底

← [入口](../2026-12-08-規範線盤點.md)｜照 [TEMPLATE.handoff](../../../TEMPLATE.handoff.md)｜盤點 [03](03-progress.md)｜題目 [05 題 4](05-裁題.md)

> progress 是活狀態，照 `common/user.md`「工作模式」那格調度者可以親手做；要派就照這份。題 4 答案：`＿＿（甲＝收成一條＋留底／乙＝直接刪／丙＝都留）`。丙只做第 2 步。

## 背景與唯一目標

`wf/progress.json` 55 KB、32 條，28 條是 11-25 以前 proto8 時期的事（清單在本報告 03）。目標：**progress 只剩真的開著的，收掉的原文一字不掉地留在一份可讀的底**。

## 工作

1. 先讀規矩卡、本報告 03、`wf/progress/README.md`、`wf/public/patch-and-commit.md`（progress 只能走 `--op`）。
2. 刪已結的 `proto9-iface-v01`：`{"op":"progress_delete","key":"proto9-iface-v01"}`。commit 訊息寫理由（12-08 `proto9/spec/aos/` 與 tag `spec-1208` 做完；剩的三件在 `proto9/spec/aos-原話.md`「先放著的」）。
3. （甲）寫留底 `proto8/thinking/2026-12/<動手那天>/progress-proto8尾巴留底.md`：第一行一句話；一條一節，標題＝鍵，內容是那一條的整段 JSON，用 `python3 -c` 以 `json.dumps(條目, ensure_ascii=False, indent=2)` 印出（放 ```json 區塊，逐字，驗收第 4 條靠這個格式比對）；`aos-compile`、`overview-page` 兩條的 `$ref` 內文、`改寫前-aos-hook-iface.md`、`改寫前-design-tails-1113.md` 接在對應那節後面；`prompt-cost-cache.md`、`改寫前-decisions-1118-night.md` 放檔尾「沒有條目的兩份」。用 `day_upsert` 登記進那天日索引。
   28 個鍵：norms-text、wrapup-1115、overview-page、eca-rest、design-tails-1113、arcagi、aos-compile、subuid-1119、aos-ns、aos-inherit、aos-htop-1119、aos-hook-iface、aos-kres、compact-improve、kb-md-leftovers、waiting-1121、aos-user-home、sol-high-pack、mine-arena-dir-1123、idle-polling、ops-feedback-1124、arena-feedback-1124、fs-tmpfs-1124、relative-paths-1124、eca-bg-mail-1124、narr-amber-fb-1124、aos-goals-1124、refactor-tidy-inventory。
4. （甲）加一條 `progress_upsert`：鍵 `proto8-tails`，status `暫停`，title「proto8 時期的尾巴 28 條（12-08 收進留底）」，what 一句「方向轉 proto9 後沒動；回 proto8 時從留底挑回來；含 mine_arena／ops 的回信對象」，see 指留底；再對 28 個鍵各下一個 `progress_delete`（同一份 `--ops-file`）。
5. （甲、乙）`wf/progress/` 的 6 份 md（`aos-compile.md`、`overview-page.md`、`prompt-cost-cache.md`、`改寫前-aos-hook-iface.md`、`改寫前-decisions-1118-night.md`、`改寫前-design-tails-1113.md`）`mv` 到 `/tmp/tidy-progress-trash/`，交件列 `--rm`（題 4 選甲或乙＝使用者同意刪這 6 份）。權限模式擋 `--rm` 時寄回調度者上交。
6. （乙）跳過第 3、4 步的留底與新條，直接 28 個 `progress_delete`；commit 訊息照 12-05 `462751cae` 的寫法列出 28 個鍵與一句理由。

## 硬性限制

- **禁區**：progress 裡 `arknights-kb`、`org-1123`、`workspace-stack-alloc` 三條不動；`wf/progress/README.md` 不動；別處提到 `progress/*.md` 的 thinking 舊紀錄不改。
- `wf/progress.json` 不放進 `--files`，只用 `--op`／`--ops-file`。
- 不 push；commit 走 `wf/tools/commit-request`（`--line tidy-progress`）。不 `rm`。
- 子 agent 上限 0。

## 交付

| 產物 | 路徑 |
|---|---|
| 留底（甲） | `/home/guanyu/repo/aos/proto8/thinking/2026-12/<動手那天>/progress-proto8尾巴留底.md` |
| 回報 | 直接寫在回報裡（刪了哪些鍵、progress 前後 bytes），不另開報告檔 |

## 驗收（就這 4 條；丙只跑第 1 條，預期 31）

1. `python3 -c "import json;print(len(json.load(open('wf/progress.json'))['open']))"` → 甲 `4`、乙 `3`。
2. `wc -c < wf/progress.json` → 小於 `8000`。
3. （甲）每個收掉的鍵都在留底：`for k in <上面 28 個鍵>; do grep -qF "## $k" <留底> || echo MISSING $k; done` → 0 行。
4. （甲）原文沒丟：`git show <雜湊>^:wf/progress.json | python3 -c "import json,sys;d=json.load(sys.stdin)['open'];[print(k) for k in d if k not in ('arknights-kb','org-1123','workspace-stack-alloc','proto9-iface-v01') and json.dumps(d[k],ensure_ascii=False,indent=2) not in open('<留底>',encoding='utf-8').read()]"` → 0 行（留底的 JSON 要用 `indent=2`、`ensure_ascii=False` 印，跟這條比得上）。

**就這 4 條，不要做其他驗證。**

## 失敗怎麼收／回報

照範本。我是 `tidy-progress`；回報 eca-aos；終局 STATUS 之一。

## 用哪種模型

**sonnet**（或調度者自己做）：判斷已經在報告裡做完，剩下是逐字搬運與下 `--op`。
