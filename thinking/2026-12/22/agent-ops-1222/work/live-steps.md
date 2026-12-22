agent-ops-1222 上線步驟：給窗口換版後照做，讓 aos-top、aos-watch、aos-fork 在活樹上用起來。

# 上線步驟

← [README](../README.md)

都由窗口做（本線不碰活樹）。

1. **aos-top**：已在 6a1836288 的安裝裡，現在就能用：`aos-top ~/aos/run/root`（只看不改）。第 2、3 步（ls 的停止事實、agent 的 `round:` 行）要等下次換版，換之前 top 看不到「為什麼停」與「這一輪在做什麼」。
2. **換版**：裝含 9669505b5、8a640ddda、724f14464（之後 fork 的提交也一起）的版本。kernel 會跟著重起；舊的 registry 照讀，舊的 proc 只是沒有 `exit`／`by`，直到它下次停。
3. **政策檔**：草稿在 `~/aos/scratch/agent-ops-1222/watch-policy-company.json`（頂層 kernel：llm-proxy、llm-local、eca-kernel、peer-manjaro、user）與 `watch-policy-repo-aos.json`（repo-aos 底下的 kernel：chores）。通知寄給 alt（他 12-22 裁 U1）。放到活樹外、窗口自己管的位置（例如 `~/aos/watch/`），狀態檔預設放在政策檔旁邊。
4. **先跑報告模式**：`aos-watch <K> <policy>`（不加 `--act`）跑幾次，看每個都報 `ok` 或合理的判斷；名字對不上的會報 `missing`。
5. **掛排程**：主機的排程每分鐘跑 `aos-watch <K> <policy> --act`，兩個 kernel 各一條；登入時照舊跑 `aos-boot`（comp-wsl 的 aos-autostart）。同時兩輪會自己讓（flock），不會重複動手。
6. **出事時**：信寄到 alt，標題 `watch: <id> <判斷>`；十分鐘重起三次還不行就鎖住（`gave_up`），手動 `kernel start <id>` 後下一輪自動解除。不想讓它重起某個不回應的，在政策檔那一列寫 `"unresponsive": "notify"`。
7. **aos-fork**（交了之後）：`aos-fork <K> <ID> <NEW>` 先看預覽，`--apply` 才建、`--start` 順便起；只能在母體閒著時用，eca 的要等 7b。
