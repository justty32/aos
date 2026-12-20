# proto8 討論紀錄：2026-12-20

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [verify-1220](verify-1220/README.md) | 換版後驗 decl-v1（活樹唯讀）、eca-override、eca-interject（暫存樹真 haiku），三條都過，拿掉等換版 |
| [decl-require-1220](decl-require-1220/README.md) | 他要把 .decl 改成像 C++ requires 的 {envs, requires, use}（原話第 727、728 段）：收料、fable 與 astra 各想、opus 審成 review.md；他裁了兩題（v1 calls 整個退、會動東西的檢查放 spec 夾的 test/）並要先做原型。原型在 proto/：decl-check、aos-inst 與題目夾，scratch 跑過，帶 timer 的 agent 過，kernel、停掉的 agent、普通夾不過，每次約 0.3 秒 |
| [stale-progress-1220](stale-progress-1220/README.md) | 換版後重查 27 條 open 進度：17 條有過時的字（雜湊、等換版、已做的 next、斷連結），10 條沒問題；只列表、沒改條目，等他看 |
| [notify-miss-1220](notify-miss-1220/README.md) | main 的信沒跳進畫面：agent llm 那行還指著已拿掉的 lib/agent-1207/eca-llm，每輪叫不起來（12-19 也沒送到過）；peek status 的 a2a 行改成說實話並加測試，活樹要窗口 agent llm set |
