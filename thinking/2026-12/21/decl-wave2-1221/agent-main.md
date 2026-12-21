這份交接記錄 agent-main（agent/main 四頁加 agent/from、tokens）test/ 檢查的內容、驗證結果與沒查的規則。

## 檔案與配置

- 六組檔都在 `proto9/spec/agent/test/`（照 lead 改版：main/ 不能有 test/）：`main`（say/ask/listen/合併與 `--queue` 回合/chat）、
  `ctl`（pause 逾時、history 增改、system、clear、cancel）、
  `llm`（argv、工具、失敗、retry、-k、chat 失敗）、`detail`（旗標與文字、範圍）、`from`、`tokens`；
  `check.sh` 共用正探、fixture 守門與復原。
- `proto9/test/fit/tree-test-agent-main.sh` 建三個私有 fsm-text agent，全用 fake-llm：am-main（main、ctl）、am-branch（from、tokens）、am-llm（llm、detail）；`tests-agent-main.tsv` 三列，spec 都是 `agent`。
- 不是自己那個物件的檔過了正探就 exit 0（跳過）。三物件分工是為了每格 CPU 約 4–7 s，不超 10 s。
- AM_* 由 builder export，fit-test 子行程繼承，實跑確認三格都真的跑（不是空過）。

## 實測（scratch w2-am，負載 30 與 7 兩種）

- 單檔（負載 30，wall / CPU user+sys）：main 5.4 / 2.0、ctl 6.4 / 3.0、llm 7.1–12 / 2.6–3.7、detail 3.5 / 1.6、from 4.1 / 1.4、tokens 4.3 / 1.9。
- 整格 decl-check（負載 30）：am-main 14.9 s、CPU 6.0；am-branch 10.6 s、4.7；am-llm 15.5 s、7.3。
- fit-test `--spec agent`（負載 7）：am-main 6.3 s、am-branch 3.1 s、am-llm 4.9 s；233 過 0 不過。
- 負載下穩定：poll 1→6 s、aos req 上限 3→6 s、模型 gate 4→8 s；taken ask `-t` .65→2.5、`-k` .45→1。
  timeout_ms：llm 15000、main/ctl 12000，其餘 10000。pause `--timeout .2` 與 queue 撤回 `.25` 靠 gate 或暫停，不受負載影響。沒砍檢查。

## 改了什麼

- 照 lead 搬 main/test/* 到 agent/test/，from/tokens 的 source 路徑改成同資料夾 check.sh；沒動 md 與索引。
- 加第三物件 am-llm 與上列時間參數。實作沒有不合的規則；草稿語意經實跑都成立（含 detail 範圍字串、clear 保留 total）。

## 證明

- 放在 folder、stopped、bare proc：六檔都在 requires/0 與正探失敗（0 過 12 不過）。
- 注入失敗（ctl 在 system set 後、llm 在工具與 cwd 改後、main 在 taken ask 背景執行時、detail、from）：復原後 idle、llm 回 fake-llm 原值、history 空、tools 空、cwd 與 system 原樣、hook 清空；證據資料夾留在 am/decl-test-*；之後整格重跑仍過。
- 已用 id／答案／total 無法還原，只留在一次性 am 物件；沒對 X 做 stop／restart／sleep。
- scratch 完整建置兩次卡在 tree-proc-portable 的 `agent timer add`（別線 builder，req 不回）；殺掉該 req 就繼續，不屬本線。

## 沒查（留散文）

stop／restart／sleep、CLI 或 webchat、長預設逾時、多個已停回合重試順序、暫停跨多步、chat 外人插話、各種 clear 門檻、工具無法讀與夾型工具、歷史工具顯示模式、usage 五鍵各類壞值、compact 或重起後的 token。
