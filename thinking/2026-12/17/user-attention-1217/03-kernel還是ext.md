這份回答「做成 kernel 還是 ext」：12-17 裁了做成 user kernel 的擴充 `attention`；下面是它長怎樣、當初四種做法差在哪、別人怎麼找到它、東西放在哪。

# 03 kernel 還是 ext

← [入口](README.md)｜上一份 [02-資源與讀數](02-資源與讀數.md)｜下一份 [04-系統呼叫](04-系統呼叫.md)

下面 `$U` 是你那個節點（`~/aos/run/root/kernel/procs/user`）。「擴充」就是規範裡節點帶上的一個領域（`ext add`）。

## 裁了什麼

使用者 12-17：「注意力這塊，算成user kernel的擴充，叫attention。環境變數的話就是AOS_USER_KERNEL指向整個user。」

- 做法：對跑著的 user 發 `aos req $U ext add attention`，跟 `ext add kernel` 同一級，不用停。
- 別人打的是 `aos req "$AOS_USER_KERNEL" attention ask …`，就是你說的「從這邊跑系統呼叫」。
- **user kernel 是整個節點；attention 是它底下的一個擴充。** 在不在的狀態是 user kernel 自己的，不在 attention 裡（[07](07-在不在.md)）。

```
~/aos/run/root                      root kernel
└ kernel/procs/user                 你這一隻（human）＝ user kernel；AOS_USER_KERNEL 指到這裡
   ├ agent/       信箱、擱著的題          （本來就有）
   ├ （在不在）   afk 還是 back            （user kernel 自己的，誰都讀得到）
   ├ kernel/      底下的執事              （執事計畫加的）
   └ attention/   排隊、帳、上限表、標準   （這份加的）
```

user 現在只帶 `agent` 一個領域，還不是任何一種 kernel；執事計畫給它加 `kernel`，這份給它加 `attention`。

## 當初的四種做法（紀錄）

| | 甲 擴充，user 那一隻帶上（裁了這個） | 乙 另起一支獨立的 kernel 程式放 user 底下 | 丙 把 user 換成新的 kernel 程式 | 丁 不寫程式，只掛 hook |
|---|---|---|---|---|
| 別人打到哪 | `$U attention ask` | `$U/kernel/procs/<名> … ask` | `$U … ask` | 照舊寄信 |
| 你的信箱地址 | 不變 | 不變 | **會變** | 不變 |
| 換上去要停嗎 | 不用 | 不用 | 要，先刪現在的 user | 不用 |
| 舊路怎麼接 | 同一支程式裡，直接接 | 隔一層 | 隔一層 | 就是 hook |
| 它壞了會連累誰 | 你那一隻（信照收） | 只有它自己 | 整個 user | 沒有 |
| 退回今天 | `ext rm attention` | `kernel rm` | 要搬信箱 | 拿掉 hook |

甲的理由：地址就是 user；跟執事計畫（user 原地帶上 kernel）不打架；跑著就能加、能拿掉；信箱與擱著的題都在同一隻身上，轉進隊伍不用隔著行程繞；eca、wca、kernel 都是節點那一級帶的領域，有先例（goal、compact 是 agent 底下的另一級）。

甲的代價：程式要進 `lib/agent/`，得等 [ext-register-1217](../ext-register-1217/README.md) 的登記方式（plug）做完；它出錯會連累你那一隻。所以驗法裡有一條：沒帶這個擴充的 agent，65 個呼叫一行不差（[16](16-暫存樹驗法.md)）。

## 為什麼不是「擋在人前面的一隻 llm kernel」

規範的建議與 [cost-llm-1217/05](../cost-llm-1217/05-特殊kernel.md) 第三隻原本想的是在你前面擋一隻 llm kernel。沒照那樣做，因為 llm 呼叫的形狀不夠：沒有「不用回的通知」，沒有選項、推薦、期限、急不急的欄，不能撤回一題、看排到哪，也沒有你在不在。上限表、被擋回 5、判斷不問模型這幾條原樣沿用。以後要讓「人」當某隻 agent 的模型，可以在 llm kernel 的名單裡登記一個模型，後面接 `attention ask`。

## 別人怎麼找到它

呼叫一律寫 `aos req "$AOS_USER_KERNEL" attention ask …`，不寫死路徑。這個變數怎麼進到每一隻的環境，第 15 題裁了「先丁加甲」（照推薦）：

| 做法 | 要動什麼 | 什麼時候生效 | 裁的 |
|---|---|---|---|
| 甲 起每一隻時各自帶：`kernel exec --env AOS_USER_KERNEL=…`（`AOS_LLM_KERNEL` 現在就是這樣給的） | 不改程式 | 新起的馬上有 | 做 |
| 乙 你的殼設定 export 一行 | 你的檔 | 整棵停了再起之後 | 下次換版再看 |
| 丙 `aos-boot` 加一個旗標 | 改 `aos-boot` | 整棵停了再起之後 | 下次換版再看 |
| 丁 手冊寫位置「`<根>/kernel/procs/user`」 | 手冊一頁 | 馬上 | 做 |

沒有殼的 agent（fsm、wca、執事）用兩支工具 `user_ask`、`user_notify`，工具自己照同一個順序找：先看變數，沒有就用手冊寫的那個位置。

## 東西放哪

全部在 `$U/attention/` 底下（規範：領域的東西放 `X/<領域>/`）。

| 檔 | 放什麼 | 誰寫 |
|---|---|---|
| `items/` | 排著的每一筆，一筆一個檔 | attention |
| `ledger/<日期>.jsonl` | 帳，一天一個檔，只有數字 | attention |
| `limits.json` | 上限表：你個人的那一份（抄本） | 窗口從 `aos-comp-wsl` 抄 |
| `standard.json` | 給你的東西的標準：你個人的那一份（抄本） | 窗口從 `aos-comp-wsl` 抄 |
| `conf.json` | 接線：執事的地址、幾個秒數 | 窗口照你的話改 |
| `.sock` | 這個擴充自己收請求的口 | attention |

- 在不在不放這裡：它是 user kernel 的（`user-state.json`，在 user 那一隻自己的夾），attention 沒帶上時照樣在（[07](07-在不在.md)）。
- 擴充自己有一個 `.sock`，是為了以後關起來時能只露這一個夾（[10](10-先轉給attention.md)）。
- 停了再起：隊伍、號碼、帳都接著用。

## 標準與上限表放哪

你 12-17：「標準的正本我希望能脫離wf/」，接著答：「通用的放出廠預設，只適用於我的一些個人設定就放aos-comp-wsl」。

| 哪一份 | 在哪 | 放什麼 |
|---|---|---|
| 出廠預設 | repo 的 `proto9/lib/agent/attention/`，裝進 `$AOS_HOME` 同一處 | 通用的：圖寬與行數、標題欄數、一批多大、幾個秒數、全部只記的上限表。不指定語言 |
| 你個人的正本 | `~/repo/aos-comp-wsl/attention/`（12-17 裁的） | 只適用於你的：要繁體中文、六成；一筆 500 字會擋；「不再說」的詞；窗口的額度 |
| 活樹的抄本 | `$U/attention/standard.json`、`limits.json` | 窗口從你個人的正本抄過來 |

- 怎麼疊（同一題裁的）：先讀出廠預設；活樹有 `standard.json` 就逐鍵蓋過去；有 `limits.json` 就整張換掉。
- 換版只換出廠預設；你個人的那一份不受影響。
- `wf/` 裡的 `user.md` 不動：它是寫給在這個 repo 做事的 agent 讀的白話，不是這裡的資料檔（新待裁第 6 題，裁了不搬；加一句指到資料檔在哪）。

## 規範要寫什麼

照 `base/ext/as.md`，能被帶上的領域要答四件事：誰能帶（一隻 agent，在節點那一級，跟 kernel、eca、wca 並排；`X ext add attention`，不是 `X agent ext add`）、加與拿掉時怎樣（拿掉後 `$U/attention/` 留著，排著的不丟；轉信的 hook 跟著拿掉）、東西與請求在哪、停起時怎樣。新規範放 `agent/attention/`，跟 `agent/eca/`、`agent/wca/` 並排；程式放 `lib/agent/attention/`。
