# 交接書草稿：整理 proto8/thinking/2026-12/07/（補日索引；題 1 選刪時刪 AI 中間稿並把連結改成純文字）

← [入口](../2026-12-08-規範線盤點.md)｜照 [TEMPLATE.handoff](../../../TEMPLATE.handoff.md)｜盤點 [01](01-thinking-1207.md)｜題目 [05 題 1](05-裁題.md)

> 使用者答了題 1 之後，調度者把「題 1 答案」那格填上就可以派。

## 背景與唯一目標

12-07 那天的日索引只列了 22 項裡的 7 項，15 個調查夾 2.1 MB 是 AI 的中間稿（盤點見 01）。目標：**讓這天的入口列全，並照題 1 的答案處理中間稿**。題 1 答案：`＿＿（甲＝刪／乙＝不刪）`。

## 工作

1. 先讀規矩卡、`wf/workflows/tidy/README.md`、`content-trim.md`、本報告 01。
2. **批 1（不論題 1）**：日索引補 16 列（15 個調查夾＋`洞83到99-對過今晚的決定.md`），每列一句「題目、第幾段定案、定成什麼（寫進哪份規範）；想法草稿就寫未定」，照該夾 README 開頭寫，不自己推論；走 `commit-request --op day_upsert`（`{"op":"day_upsert","date":"2026-12-07","name":"<夾名>","link":"<夾名>/README.md","summary":"…"}`）。月索引那天的份數用 `{"op":"month_set","date":"2026-12-07","count":23}` 設成日索引的列數（批 1 後 23）。日索引與月索引的 README **不能放進 `--files`**。
3. **批 2（題 1＝甲才做）**：
   - 刪 `proto8/thinking/2026-12/07/*/0[1-4]-*.md`，**但 `依格式自動配調查-1207/`、`複合領域盟約調查-1207/` 整夾不動**（預期 94 檔）；另刪根層 `規範草稿-v008-1207.md`、`題單篩-1207.md`。用 `mv` 搬到 `/tmp/tidy-1207day-trash/`，不 `rm`；交件時列進 `--rm`。
   - 這天剩下的檔裡指到被刪檔的 markdown 連結（預期 120 條、23 個檔）改成純文字：只留連結的文字，後面加「（中間稿已刪，看 git 歷史）」；表格的「各檔連結」那幾列可以整列改成一句「中間稿（蒐集、匯總、方案、細化）12-08 刪，看 git 歷史」。只改連結，其他字一個不動。
   - 日索引裡那兩份根層檔的列用 `day_upsert` 改成「（已刪，看 git 歷史）」。
4. 批 1、批 2 各交一次 commit；訊息寫清楚刪了幾檔、改了幾條連結、使用者題 1 的原話。

## 硬性限制

- **禁區**：`agent介面-1207.md`、`呼叫格式-1207.md`（凍結／原話，一個字不動）；`依格式自動配調查-1207/`、`複合領域盟約調查-1207/`；這天以外的任何檔（UA、`proto9/spec/`、`proto9/docs/pages/`、`wf/ws/`、別天的 thinking 都不改，裡面提到被刪檔的字照「舊紀錄不回頭改」留著）。`_index.json` 是生成物，不手改。
- **可拿的鎖**：不取任何鎖；`claim` 一個檔一個檔給（中文檔名加引號）。
- **不 push**；commit 走 `wf/tools/commit-request`（`--line tidy-1207day`）。權限模式擋 `--rm` 時，寄回調度者請它上交。
- 暫存與丟棄物：`/tmp/tidy-1207day-trash/`；不要 `rm`。
- 整檔改寫用單一 Update。
- 子 agent 上限：0。

## 交付

| 產物 | 路徑 |
|---|---|
| 報告（含刪了哪些檔的清單、改了哪些連結的清單） | `/home/guanyu/repo/aos/proto8/thinking/2026-12/<動手那天>/tidy-1207day.md`（tidy 規矩：11-17 起報告寫進當天 thinking；用 `day_upsert` 登記） |

報告最後一段「以後任務書該點名的做法」。

## 驗收（就這 4 條）

1. `find proto8/thinking/2026-12/07 -name '0[1-4]-*.md' | grep -v -e 依格式自動配 -e 複合領域盟約 | wc -l` → 題 1 甲：`0`；乙：`94`。
2. 連結檢查（下面這段原樣跑）最後一行 → `BAD 0`：
   ```bash
   python3 - proto8/thinking/2026-12/07 <<'EOF'
   import os,re,sys,urllib.parse
   bad=0
   for dp,_,fs in os.walk(sys.argv[1]):
     for f in fs:
       if not f.endswith('.md'): continue
       p=os.path.join(dp,f)
       for t in re.findall(r'\]\(\s*<?([^)\s>]+)',open(p,encoding='utf-8').read()):
         if re.match(r'^[a-z]+:',t) or t.startswith('#'): continue
         if not os.path.exists(os.path.normpath(os.path.join(dp,urllib.parse.unquote(t.split('#')[0])))): bad+=1; print(p,t)
   print('BAD',bad)
   EOF
   ```
   （題 1 乙時預期 `BAD 1`，是 `timer調查-1207/01-蒐集-業界.md` 裡本來就有的 `Z|±hh:mm`，不用修。）
3. `git show --stat <批 2 的雜湊> | grep -c 'agent介面-1207\|呼叫格式-1207\|依格式自動配\|複合領域盟約'` → `0`。
4. 日索引表的列數：`grep -c '^| \[' proto8/thinking/2026-12/07/README.md` → `23`（原 7 列＋16 列；`agent-1207` 那列本來就在，算在 7 裡）。

**就這 4 條，不要做其他驗證。**

## 失敗怎麼收／回報

照範本。我是 `tidy-1207day`；回報對象 eca-aos（同機子 agent 用內建回報）；終局 STATUS 之一：DONE／BLOCKED／NEEDS-USER／FAILED。

## 用哪種模型

**opus**：寫 16 列摘要要讀懂各夾 README、判斷哪條連結指到被刪的檔；刪檔與改連結本身是機械活，但同一條線做比較不會漏。
