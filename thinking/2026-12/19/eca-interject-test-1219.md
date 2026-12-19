收得下：stdin 開著的 `claude -p` stream-json，在工具跑到一半時寫進第二則 user 訊息（不帶 priority 或帶 "next"），CLI 會在這個工具結束、下一次問模型前把它收進同一輪，只出一個 `result`；太晚到（最後一次問模型已經送出）不會掉也不報錯，會在同一個行程裡自己再開一輪、多出一個 `result`。"now" 會把這一輪收掉（第一輪的回覆沒了），"later" 一律等這一輪完。A 可以照做。

# eca 中途插話：haiku 實測（12-19，線 eca-interject-1219）

背景與做法 A 見 [eca-interject](../18/eca-interject.md)。Claude Code 2.1.353、`--model haiku`、另一個帳號（`CLAUDE_CONFIG_DIR=~/.claude-alt`）、cwd 在 `~/aos/scratch/eca-interject-1219/`，共 7 次真呼叫，花費每次不到 0.004 美元。

## stdin 的格式（已驗）
一行一則 JSON：
```json
{"type":"user","message":{"role":"user","content":"Also tell me the word BANANA."},"parent_tool_use_id":null,"session_id":"","uuid":"<自己產的 uuid4>","priority":"next"}
```
- `priority` 可不帶。實測：不帶＝"next"＝在下一個工具邊界併進這一輪；"now"＝等正在跑的工具做完後把這一輪結束（`terminal_reason: aborted_tools`、`result` 是空字串），再用這句開新的一輪；"later"＝一律等這一輪的 `result` 之後自己一輪。執行檔字串也這樣寫："'now' interrupts the session's current turn, 'next' joins it without stopping it, 'later' waits for its end"。
- 帶 `uuid` 才有這兩樣（第 6、7 次才加，前 5 次沒有）：`command_lifecycle` 事件（每個 uuid 的 queued → started → completed），以及 `result` 裡的 `user_message_uuids`（這個 result 回答了哪幾則）。沒帶 uuid 時 result 不給這個欄位。
- `--replay-user-messages`：每則 stdin 訊息被收進去的那一刻，stdout 會回一則 `{"type":"user",...,"isReplay":true,"uuid":...}`。插話被併進同一輪時，這則 replay 緊跟在 tool_result 後面（同一毫秒）；被排到下一輪時，replay 出現在下一輪的 `system init` 之後。
- 輸出要加 `--verbose`（`-p` 配 stream-json 輸出的規定）。

## 每次的結果
第一則都是「用 Bash 跑 `sleep 8 && echo done`，再用一行引用輸出」；第二則是「Also tell me the word BANANA.」。時間是秒，從寫第一則算起。

| 次 | priority | 第二則何時寫 | 發生什麼 | result 數 |
|---|---|---|---|---|
| r1 | 不帶 | 3.0（工具跑到一半） | 9.94 tool_result，同時 replay BANANA；11.65 一則回覆「BANANA／The sleep command printed: done」 | 1（num_turns 2） |
| r2 | next | 3.0 | 同 r1：9.67 tool_result＋replay；11.14「Output: done. BANANA.」 | 1 |
| r3 | now | 3.0 | sleep 沒被打斷，跑滿 8 秒；9.48 tool_result 後馬上 result（`aborted_tools`、回覆空）；新一輪 init，10.74 只回「BANANA」 | 2（第一輪的回覆沒了） |
| r4 | 不帶 | 9.42，看到 tool_result 當下 | 沒併進去：10.28 第一輪照常回「done」並出 result；接著新一輪 init、replay、11.10「BANANA」 | 2 |
| r5 | 不帶 | 9.77，看到 result 當下 | 新一輪：10.30「BANANA」 | 2 |
| r6 | later（帶 uuid） | 3.0 | 3.00 lifecycle queued；第一輪 9.84 照常結束（user_message_uuids 只有第一則）；接著 started、10.38「BANANA」 | 2 |
| r7 | 不帶（帶 uuid），4.0 關 stdin | 3.0 | 9.09 tool_result＋replay＋lifecycle started；10.21 一則回覆兩件都答；result 的 user_message_uuids 兩個都在；10.96 退出 | 1 |

- 每次在最後一個 result 之後關 stdin，CLI 約 0.5 秒內 exit 0，stderr 空。r7 在輪中途就關 stdin：這一輪照跑完、已排隊的插話照收，result 後 0.7 秒退出。
- 併進去的時間點：只有「下一次問模型之前」。工具結束後的最後一次問模型一旦送出（r4），之後到的話就排到下一輪。純講話、不用工具的一輪沒有邊界，插話一定排到下一輪（由 r4 推論，沒單獨測）。
- 沒看到話被丟掉或報錯。

## 對 aos 做法 A 的建議
1. eca-llm 改成 `-p --input-format stream-json --output-format stream-json --verbose --replay-user-messages`，每則都帶自己產的 `uuid`、不帶 priority（別用 now：會把這一輪的回覆收掉）。
2. 收尾的判斷不要用「第一個 result」：要讀到每一則寫進去的 uuid 都出現在某個 result 的 `user_message_uuids`（或 lifecycle 到 completed）才關 stdin。太晚到的話會在同一個行程裡多跑一輪，不必退回 aos 的下一輪；只有 stdin 已經關掉、行程要退出之後才到的話，才走現有的「下一輪一起送」。
3. 一個行程可能有多個 result：用量要每個 result 都加（result 裡有 `total_cost_usd`、`result_index`、`model_usage_since_last_result`），回給本體的回答要決定是拿最後一個還是合起來（多輪時第一輪的回覆不含插話）。
4. 記帳：本體把插話記成「已收進這一輪」的依據，用 replay 或 lifecycle started 那一刻，不要用寫進 stdin 那一刻。

## 還沒驗
- 有話排在下一輪、還沒開始時就關 stdin，那則還跑不跑（r7 關的時候話是併進同一輪的，不同情況）。
- 帶 `--resume`／`--session-id` 時同樣行為（這次都用 `--no-session-persistence`，沒寫對話檔）。
- 執行檔裡有個 rapidFollowupPreempt（headless 時對「很快跟上來的一句」可能直接停掉這一輪，像 now），要在 initialize 宣告才會；這次沒送 initialize，沒看到。
- 帶 aos MCP 工具時的邊界和 Bash 是否一樣（推論一樣，沒測）。

## 驅動程式
`~/aos/scratch/eca-interject-1219/drive.py`（各次的原始事件在同夾 `r*.jsonl`）。用法：`python3 drive.py <名> <none|next|now|later> <t=秒|tool_result|result>`，可加環境變數 `CLOSE_AT=秒`。
```python
# drive.py: one claude -p stream-json run; writes turn 1, then a 2nd user message at a trigger; logs every stdout event with time.
import json, os, uuid, subprocess, sys, threading, time
label, prio, trigger = sys.argv[1], sys.argv[2], sys.argv[3]
env = {k: v for k, v in os.environ.items() if not k.startswith(('AOS_', 'CLAUDE', 'CODEX_HOME'))}
env['CLAUDE_CONFIG_DIR'] = os.path.expanduser('~/.claude-alt')
argv = ['claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose',
        '--replay-user-messages', '--model', 'haiku', '--allowedTools', 'Bash', '--no-session-persistence']
p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, text=True, bufsize=1)
t0 = time.time(); log = open(f'{label}.jsonl', 'w')
def say(text, prio=None):
    m = {'type': 'user', 'message': {'role': 'user', 'content': text}, 'parent_tool_use_id': None, 'session_id': '', 'uuid': str(uuid.uuid4())}
    if prio and prio != 'none': m['priority'] = prio
    p.stdin.write(json.dumps(m) + '\n'); p.stdin.flush()
fired = False; last_res = None
def fire():
    global fired
    if not fired: fired = True; say('Also tell me the word BANANA.', prio)
if trigger.startswith('t='): threading.Timer(float(trigger[2:]), fire).start()
say('Use the Bash tool to run exactly `sleep 8 && echo done`, then reply with one short line quoting its output.')
def closer():   # CLOSE_AT=秒 就那時關；否則最後一個 result 後 25 秒沒動靜才關
    if os.environ.get('CLOSE_AT'): time.sleep(float(os.environ['CLOSE_AT'])); p.stdin.close(); return
    while not (last_res and time.time() - last_res > 25) and time.time() - t0 < 150: time.sleep(0.5)
    p.stdin.close()
threading.Thread(target=closer, daemon=True).start()
for line in p.stdout:
    log.write(line); e = json.loads(line)
    print(f'{time.time()-t0:6.2f}', e.get('type'), e.get('subtype', ''), flush=True)   # 原檔印得較細
    if trigger == 'tool_result' and e.get('type') == 'user' and 'tool_result' in json.dumps(e.get('message', {}).get('content', '')): fire()
    if e.get('type') == 'result':
        last_res = time.time()
        if trigger == 'result': fire()
print('exit', p.wait(timeout=30))
```
（r1～r5 跑的版本訊息裡沒有 `uuid`、沒有 `CLOSE_AT`；r6、r7 才加。）
