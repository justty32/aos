這份是 timer 規範的實作檔：timer proc、它怎麼起、停、再起，它的數字、log 的行、名單放哪。

# timer：實作

← [timer](readme.md)

這個檔裡的東西規範都不要求：別的實作可以用別的方法跑 timer，每個呼叫照樣答得一樣。

## 在哪收 timer 的請求

名單存在 `X/agent/timer/list.json`。每個 timer 在那裡還記著上次是不是叫不起來；`ls -j` 印成 `"cannot_call"`。

## timer proc

agent 自己開一隻 proc 跑 timer：`$AOS_HOME/lib/agent/timer/timerproc X`。它是 agent 的子行程，自己一個 session。agent 用它的 stdin、stdout 跟它講話，一行一個 JSON 物件；每個 `X agent timer …` 請求轉給它，答案換上 agent 自己的收尾。

## agent 起停時的 timer

- 起來時，agent 先能收話，再發 `started`，再開 timer proc。
- timer proc 還沒好時來的 timer 請求，在 agent 裡最多等 15 秒。
- 停時，agent 關掉 timer proc 的 stdin；它收掉還在跑的那幾次，然後結束。

## timer proc 當掉

- timer proc 結束了，agent 再開。
- 還沒說好就結束、或 5 秒內就結束，算這次沒起成。
- 連續三次沒起成，agent 不再開，警告寫進 status。
- agent 停了再起時，沒起成的次數從頭算。

## agent 沒了

timer proc 的 stdin 來自 agent。agent 沒了，那個 stdin 就斷了，它自己結束。

## 到點

timer proc 至少每秒看一次時鐘。

## 錯過的

- timer proc 一直在跑時，晚了超過 5 秒才到的那一次算錯過。
- 一直在跑時，它分不出機器休眠、時鐘被往後調，只看得到晚了。

## 失敗

`timer_failed` 的 `"output"` 是目標 stdout 最後 5 行。

## timer 的 log

- timer proc 的 stderr 就是 agent 的 stderr，記進 `X/log`。
- 行寫成 `<時間> timer: <一句話>`。
- 只記失敗、跳過、錯過（補了或不補）與 timer proc 自己起停；成功的不記。
