這夾自己的做法（「這棵樹裡」怎麼算、`mail_wrap` 不靠 `aos_path`、抄本留在執事信箱）與怎麼試。

## 這夾自己的做法

- 「這棵樹裡」：就是樹的根，或路徑在 `<樹的根>/kernel/procs/` 底下；不看它還跑不跑、夾還在不在（交完報告就結束的幫手，信照翻）。樹的根是路徑裡第一個 `/kernel/procs/` 之前那一段。
- `mail_wrap` 不靠 `aos_path`（只用同夾的 `butlerwrap.py`），所以殼裡單獨叫它也行。已經帶著頭尾的內文不會再包一層。
- `confirm.txt` 第三行超過 200 字元：那是照抄的固定文字，不是程式。
- 執事讀抄本要用 `mail_show` 加 `keep`（提示裡寫了）：抄本得留在它的信箱，才能用 `re` 回、才能翻。讀過的抄本因此會一直留在執事的信箱，要有人定期清。
- 執事與翻譯員的模型寫完整 id（`claude-opus-5-6`、`claude-sonnet-5-6`），不寫 `opus`、`sonnet`：簡稱指哪一版由裝著的 Claude Code 決定，會比新版晚（12-23 用 CLI 2.1.357 試，`opus` 還是 5.5）。換下一版改 `src/eca-butler/agent/llm`、`src/eca-translator/agent/llm` 兩檔與這一條；跑著的那兩隻不會自己跟著變：裝了新版後各自 `aos req X src merge`（先用 `src diff` 看；那一隻自己改過 llm 行的不會換），或只換這一行，`aos req X agent llm set <整行>`。

## 怎麼試

暫存樹（不碰活樹、不叫模型）：使用者、寄件人、頂替執事的一隻都用 `src/human`，翻譯員用一支假的 llm 頂替。12-17 試過的在 `~/aos/scratch/butler-attn-1217/butler/` 的 `t1.sh`～`t10.sh`。
