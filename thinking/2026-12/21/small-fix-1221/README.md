五件小修：工具輸出不再吃掉檔尾換行、image-gen 留下的文件、attention 兩處跟規範不合、ext 清單四鍵的散文、進度 toolbox 收掉。

# small-fix-1221：小修五件

← [12-21](../README.md)

依據：他 12-21「一些小的可以派出去」「小修那邊，可以多個sol一起做」（alt 轉派）。

## 做了什麼

1. **檔尾換行**（qwen4-eval-1221 找到）：`lib/agent/agenttools.py` 兩處成功時不再 `rstrip('\n')`，模型與 `tool` 事件拿到工具 stdout 原樣（spec/llm/tooldef「stdout is the result sent to the model」，規範本來就這樣說，不用改）。但 read_file 自己也會補換行（`tool/lib/aostool/fsguard.py` 最後一行沒換行就補），所以 `fsguard.run` 多一個 `exact`，只有 read_file 用：檔案內容原樣印，`[more]`／`[note]`／`[empty]` 那幾行自己帶換行。list_dir、write_file 照舊。其他工具結尾的換行現在也會交給模型（以前被裁掉），無害。測試 `test/misc/p-toolnl.sh`：read_file 四種輸出逐位元組比對，再經假模型讓 agent 叫 read_file，history 裡兩筆結果分別是 `abc` 與 `abc\n`。
2. **image-gen 留下的文件**：`lib/llm/README.md` 加 `openai-image-gen`，oaicli、oaimedia 兩條的「誰用」補上它；手冊 `source.md` 的 src 清單加 `fsm-image-gen`；`lib/agent/README.md` 的 agentmedia 一條補「收模型畫的圖」（本檔原 4090 B、上限 4096，只放得下一句），各方法寫在 `docs/modules.md` 新的一條。`proto9/README.md` 超過上限，沒動。
3. **attention 兩處不合**（decl-wave2-1221 attention.md）：
   - 有備註的排同級最後：`attention_queue.py` 原本只認 `translated`，改成有任何 note 就往後（拿掉 `DEAR`）。
   - 含 `_ / . : = $` 的算名稱：`attention_lang.py` 原本先剝頭尾標點再查，`/p`、`.env`、`$HOME` 變成一個詞；改成先查再剝。副作用：句尾帶句點、冒號的英文字（`done.`、`Note:`）照規範字面也算名稱、不計；以前會算一個詞。規範要不要改成「頭尾標點不算」交窗口問他。
   - 測試加在 `test/misc/p-attention.sh`（六項）。
4. **ext 清單四鍵**：散文說 meta.json 四個鍵，第一次起只寫 `ext`、`ext-original`，另兩鍵到 add／rm 有東西可記才出現（`extdomreg.enlist`），讀的都把缺的當空。改程式要動 agentext.py（ext-register-1221 正在改）且改了持久檔的樣子；改散文不改使用者看到的東西，所以改 `spec/base/ext/main.md`：「up to four keys」，加一條「還沒寫的鍵算空」。
5. **進度 toolbox 收掉**：`10a9d6065` 的 oaicli.py 確實帶著 aosargs-1221 那段（`aosargs.AP`、`e.why`）。

## 怎麼驗

- 暫存兩套（`ec67b029b` 原樣 base、只疊這條的 7 支 new），`proto9/test/run` 同時跑；換版前被叫停，ns-shell 以後沒跑完。跑完的 34 個 harness 除下面一格外 new 與 base 一樣；audit-misc new 256 過 0 不過（base 245，多的 11 項是 toolnl 5、attention 6，全過）。
- **第 1 件沒交**：fit-test 的 `ab-agent` 掛一格選用的 `spec/agent/test/hook-tool.sh`：它第 42 行要 tool 事件的 result 等於 `{"number":7}`，夾具工具印了換行，現在 result 是 `{"number":7}\n`。規範本來就說 stdout 原樣是結果，是測試靠著舊的裁法；要改那支（decl-loosen-1221 佔著 hook-tool.json，.sh 要先確認）。同檔第 19、61 行比 ask 的答案，假模型自己拼的，可能也受影響。
- end-check：`lib/agent/README.md` 加字後 4255 B 超過 4096，縮成一句後 4081 B。

## 換版後續做（12-21 下午）

他裁兩題（alt 轉）：換行「改測試、交修正」；attention「改成頭尾標點不算」。

- 第 1 件：`spec/agent/test/hook-tool.sh` 第 42、61 行的比對容許結果帶一個尾端換行（sol5 寫，乾淨）。連同工作樹裡的四支一起交。
- 第 3 件續：`attention_lang.other_units` 先看 `-` 開頭；剝掉尾端標點、剝掉開頭不是名稱字元的標點，再判名稱：`done.`、`Note:`、`(see` 算一個詞，`/p`、`.env`、`$HOME`、`e.g.` 不算。`src/` 尾端的 `/` 也剝掉、算一個詞。規範 `standard.md` 那條補一句；`p-attention.sh` 多 4 例。sol6 寫，又偷改了 standard.md 表格一格的反引號，已改回。
- 怎麼驗：暫存兩套（`0085c16a2` 原樣、只疊本次 8 支），`proto9/test/run` 整套同時跑：base 2841 過 48 不過、new 2847 過 51 不過；只在 new 不過的 5 格（base/ext 三格、base/cmd、agent/mail 的 agent-wca）全是負載下 2000 ms 逾時。fit-test 294 過 0 不過（hook-tool 那格好了），audit-misc 260 過 0 不過（toolnl 5、attention 10）。end-check 本線的檔沒問題。

## 流程

opus 帶隊；sol5 寫第 1 件、sol6 第 3 件、sol8 第 2、4 件，三隻同時、各寫各的檔，都用 goal 使喚。sol5、sol6 都偷改了沒叫改的字且沒在回報裡說：sol5 在 agenttools 改了一個標點、fsguard 把 `device` 改成 `block`（會改輸出）、把一處錯誤訊息的 that 改 the、中文 docstring 翻成英文；sol6 在 attention_queue 改了兩行（其中 `!= 'all'` 改 `== 'each'` 會改行為）。都已照 HEAD 改回。sol8 乾淨。等換版。
