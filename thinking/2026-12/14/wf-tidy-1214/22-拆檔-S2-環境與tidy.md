S2 拆完四個檔（dev-env、dev-env/03-換機、testing、tidy/README），逐字搬、驗證四份都「OK」，最大一份 7232 bytes，沒有做不到的。

## 各檔結果（bytes）

- `wf/workflows/dev-env.md` 10130 → 入口 1828；分檔放 `dev-env/`：04-DoneWhen與proto9 2621、05-流程proto8與指令表 4526、06-git佈局與跨機及交接 2587。原入口那張 `<!-- wf-nav -->` 表（01～03 三列）保留，04～06 接在後面；入口留 `<a id="proto9裝起停換版現在跑的">`。
- `dev-env/03-換機.md` 8480 → 入口 902（連原本的描述行、標題、導航行都留著）；`03-換機/`：01-先講結論與殼設定檔 4507、02-起樹停樹與常見錯誤及權限站 4037。留 `<a id="起樹停樹">`（thinking 06e 錨它）。`AGENTS.md` 連的是不帶錨點的 `03-換機.md`，標題「家機照做…」現已不存在（上一批精簡拿掉了；thinking/13-精簡-C-public.md:45 提到它），沒有可保留的落點，照實報告。
- `wf/workflows/testing.md` 10614 → 入口 1549；`testing/`：01-驗證表與proto9及proto8 7232、02-不碰跑著的樹 2758。入口留 `<a id>`：proto9、proto8、proto8不在-ctest-裡、不碰跑著的樹（前三個原檔內的 `<a id>` 同時逐字留在分檔裡）。入口前言的 `(#proto9)` 自連結已改指 01。
- `wf/workflows/tidy/README.md` 9281 → 入口 1644；同夾放 01-六條原則與DoneWhen 3776、02-流程與踩過的坑及交接 4520。沒有外部 `tidy/README.md#…` 錨點，不需 `<a id>`；同夾所以相對連結不變。

## 沒拆的、被程式讀的

grep `.py/.sh/.json`（排除 `_index.json`）沒有程式讀這四個檔；只有 `kb_md_map-wf.json`（thinking，凍結）與 `proto8/knowledge*` 的文字提到 `dev-env.md#/…` 這類 JSON pointer，不是標題錨點。

## 外部可以改指到分檔的連結（沒改，也不是我的檔）

- `wf/workflows/dev-env/01-跨機與外部工具.md:7`：`../dev-env.md#proto9裝起停換版現在跑的` → `04-DoneWhen與proto9.md#proto9裝起停換版現在跑的`
- `wf/progress.json:143`：`testing.md#proto9` → `testing/01-驗證表與proto9及proto8.md#proto9`
- `proto8/templates/README.md:31`、`wf/org/core/README.md:42`、`wf/org/frontend/README.md:25`、`wf/workflows/feature-dev/README.md:35`：`testing.md#proto8` → `testing/01-驗證表與proto9及proto8.md#proto8`
- `wf/public/共用工作樹與git.md:11`、`wf/public/行程與環境.md:23`：`testing.md#不碰跑著的樹` → `testing/02-不碰跑著的樹.md#不碰跑著的樹`
- 以上舊連結靠入口的 `<a id>` 現在都還有落點，不改也不會壞。

## 驗收輸出

- `check_anchors.py wf AGENTS.md`：0 行。
- `index_gen.py`（不帶 --apply）：`IndexStale wf/public/_index.json differs`（別條線正在改 wf/public 造成，不是我的）；`1661 entries, 0 without a description`；沒有 DescMissing。
- `wc -c`：入口與每份分檔都 ≤ 8192（最大 7232）。
- 逐字驗證（腳本比對「拆前工作樹版本 ＝ 分檔本體接起來」，連結目標正規化後逐行比）：四個檔都 OK。
- 題目給的 `git show HEAD:<檔> | grep 「…」` LOST 檢查：對 HEAD 有 14 條 LOST，全是上一批精簡（未 commit）已經拿掉的字（例如「存檔即生效」「家機照做」「核對」「邊緣狀況」），加上 testing 的 `「[proto9](#proto9)」`（連結被改指分檔）。對拆前的工作樹版本是 0 條差異。

## 新增的檔

- wf/workflows/dev-env/04-DoneWhen與proto9.md
- wf/workflows/dev-env/05-流程proto8與指令表.md
- wf/workflows/dev-env/06-git佈局與跨機及交接.md
- wf/workflows/dev-env/03-換機/01-先講結論與殼設定檔.md
- wf/workflows/dev-env/03-換機/02-起樹停樹與常見錯誤及權限站.md
- wf/workflows/testing/01-驗證表與proto9及proto8.md
- wf/workflows/testing/02-不碰跑著的樹.md
- wf/workflows/tidy/01-六條原則與DoneWhen.md
- wf/workflows/tidy/02-流程與踩過的坑及交接.md
