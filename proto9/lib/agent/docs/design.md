# agent 夾自己的做法：save.json 存什麼、被切斷的那一輪、子領域表與 meta.json 暫存檔。

- **save.json 存什麼**：`agentsave.SAVED` 那幾樣（id 計數、llm、llm 時限、system、history、tools、`--desc`、hooks、goal、`cwd set`、用量、信箱），加上停下的輪（`groups`）。ext 清單不放這裡，放在各級的 `meta.json`。
- **被切斷時正在跑的那一輪**：存在 `groups` 裡，`"where": "running"`，另帶 `"kind": "stalled"|"parked"`；起來讀到它就照正常停下的那條路收。一輪正常結束後這一筆就不在了。
- **history 裡工具那則**：除了 id 與結果，多存 `name`、`ok` 兩欄。
- **子領域在一處列**：`agentext.DOMS` 一張表寫有哪些子領域（agent、eca、wca）與各自認得的擴充；`X ext ls`、`X <領域> ext …` 的分派、原始碼夾各級的讀法、本體各級 `meta.json` 都照這張表走，加子領域改這張表。各擴充自己的開關（eca-a2a 看 eca 那一級、goal 等看 agent 那一級）寫在各自的程式裡，不在表裡。
- **`X/meta.json` 的暫存檔**：寫 X 那一級的清單時，暫存檔放在 `X/agent/`，頂層不多出東西；寫時先讀檔、只換 ext 那四個鍵，別的鍵照留。
