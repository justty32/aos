這份是擴充 compact 主線的細項：每一節的標題就是主線那一條的標題。

# compact：細項

← [compact](readme.md)

## 換掉哪一段

切的地方落在一則帶 calls 的 assistant 與它的 tool 結果中間：往前移到那則 assistant 之前。

## 寫摘要

stdin：

```
{"system": 它的system, "history": [要換掉的那一段..., 最後一則user：請它寫摘要的英文說明＋指示], "tools": []}
```

## 換成摘要

換上去的那一則：

```
{"role": "user", "text": "(summary of N earlier entries, compacted <時間>)\n<摘要>"}
```

第一行是固定的英文，看得出這是摘要；不另加鍵。時間寫成 `2026-12-07T15:02:11Z`。

## compact 失敗

- llm 回 3 時不擱著、不發 `parked`：agent 的擱著管的是一輪，這次不是一輪。
- llm 回 3 時也不發 `llm_failed`，只發 `compact_failed`。
- 不自動重試：要再壓就再叫一次。掛在 `llm_failed` 上叫 `ctl retry` 的 hook，看到 `"compact": true` 就別叫：沒有停著的輪，`ctl retry` 會回非 0。
- 做到一半碰到 `ctl stop`：這次放棄，history 不改；叫的人照 agent 的「被停時的 listen」拿到 `agent stopped`。這樣放棄的不發 `compact_failed`。
- 叫的人中途斷線：照樣做完，不因此放棄。
