本檔記下子線 attention（agent/attention 四頁，不含 butler）的 test/：檢查什麼、留給散文什麼、實作不合的規則、格子時間與反證（已在 scratch w2-att 跑過並證實）。

## 測試

- `main`：item 原樣存、check 不入列不計數、重複 ask 同 ID、record 不入列只計數、notify --replace 換新舊、撤回時等候中的 listen 退 1 `withdrawn`。
- `main-user`：user-state 預設 afk、舊 afk 檔不變；next 缺 via 退 2、低級只列 ID、seen、later、等候中收到 answer、補正、--recommended／--all、drop；回信只到測試信箱。
- `as-attention`：ext rm 斷等候、移 socket 與 hook、佇列保留、ext add 還原；三種標題的舊信轉入、原信保留未讀、答後回信並標已讀；`user_ask`／`user_notify` 直叫與格式拒絕 2。
- `standard`：lang-zh、cost 計算、壞 standard.json／limits.json、origin 分帳與 then:wait、5、釋放、等級／期限／同題相鄰、批次上限與 --more。
- `check.sh` 守 AT2_*（只在 at2-attention 上動手，別的物件探針後 exit 0），備份與 trap 還原；`tree-test-attention.sh` 只接 fake-llm。

## 改了什麼

- `standard.sh`：cost 本文的 `/p` 改成 `/usr/bin`（見下，實作把 `/p` 算成一個外文詞，terms 變 2、chars 變 5）。
- `check.sh` 加 `wait_listen`（輪詢 /proc/<pid>/fd 有 socket 再多等 .1 s），取代 `sleep .12`＋`kill -0`；三處 `start_listen` 的 -t 由 2 改 8。原因：負載下 listen 可能晚於 detach，這時會得 exit 2 而誤報。
- 四個 json 的 `timeout_ms` 8000 → 10000（單檔牆鐘約 1.2–1.7 s）。

## 實作不合（測試已排除，不當作測試）

- `standard.md:53` 名稱不算：含 `/ _ . : =` 的 run 算 0；`attention_lang.py:30` 先剝掉頭尾標點再查，`/p`、`~x`、`.env`、`$HOME` 變成一個詞。
- `standard.md:36,74`「noted items 排在同級後面」：`attention_queue.py:9,44` 的 `DEAR` 只有 `translated`；實測有 `words` 備註的 ask 因 chars 較少仍排在前面。
- `standard.md:16` 壞 limits.json 也擋 `next`：`attention_user.py:31` 只讀 A.std()，不讀 limits；實測壞 limits 時 next 退 0。`impl/std/limit/main.md:80` 說只擋受 limits 管的呼叫，所以較像規格自身含糊。

## 格子時間

- scratch w2-att，負載 1–12：牆鐘 5.6–6.3 s，CPU 約 4.8–5.6 s（user 3.6–4.4＋sys 1.1–1.2）；單檔牆鐘 1.2–1.7 s。負載 25–40 時未重量，以 CPU 判 ≤10 s。
- 不驗：停、睡、重啟、真人畫面、butler、翻譯、期限到期。

## 反證與還原

- 對 `folder`、`stopped`、`agent-bare` 跑 `--test`：各 8 條全不過（探針 exit 127／127／2）。
- 中途強迫失敗六處（detach 後、answer 後、自送 TERM、設 limits 後、壞 standard 後、withdraw 前）：每次之後 ext 仍有 attention、佇列空、兩信箱空、檔案與 hook 數與前相同，kernel 仍有 47 個 proc，完整格仍過。
- `fit-test.sh --spec agent/attention`：241 過 0 不過。
