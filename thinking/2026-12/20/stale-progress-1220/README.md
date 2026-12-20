12-20 換版（c2710b86d）後重查 27 條 open 進度對不對得上 git log、安裝、活樹與它指的檔：17 條有過時的字，10 條沒問題；只列，不改條目。

範圍：wf/progress/*.json 的 open，跳過別線正在改的 toolbox、eca-kernel、decl-v1、decl-as-header。安裝 `~/aos/home/doc/installed-from` ＝ c2710b86d（12-20 09:13），前一版 ce5538782（12-18 19:37）。活樹只 `ls`、`cat`、`aos req … kernel ls -l`。四個 sonnet 分組查，opus 抽查各組要緊的幾條（install-sync 的丙、after-promote 的三檔、tg-line、spec-zh、arknights）。

## 過時的（照要緊排）

| 鍵 | 寫的 | 實際（證據） | 建議 |
|---|---|---|---|
| install-sync | 「sonnet 已找出 8 條，表在窗口」；乙寫 TOOL_INSTALLED／TOOL_NOT_INSTALLED | 那張表沒存，本表取代；變數 12-19 改小寫 tool_installed／tool_not_installed（0f82d2cb3）。甲（wf/tools/waiting-reinstall）、丙（user.md:13）都在 | next 改「跟他看 stale-progress-1220 的表，照他說的改」；乙改小寫 |
| p9-talk-later | next「插話做完交了、等換版（進度 eca-interject）」 | 換版後驗過（d5466c25f）、eca-interject 已收（408a7d8e2），分類檔沒這鍵了 | what 那句改「12-20 驗過、已收」；next 留「其餘照舊不追問」 |
| call-abi-rest | 「活樹 ce5538782」；next「`aos decl --check` 未驗證，窗口跑一次」 | 安裝是 c2710b86d，3e5825af4、5b23b3eb9 都在內；verify-1220 在活樹 14 個本體跑 --check 全 0 不符（d5466c25f） | 換雜湊；next 刪 --check 那句，只留「一個領域一批補型別」 |
| spec-zh-gen | 標題與 what「haiku 產中文」；next「等他裁要不要改 sonnet」；「9 頁工具產」 | 預設已是 llm-proxy 的 sol（dc049a085→sonnet、2e6ad9005→sol），另有 `--via` 走 spec-translator（6422211aa）；HEAD 的 .gen 記 11 頁 | 標題改 sol；next 刪（已裁）；9→11 |
| tg-line | next「管家的 shell 與 user 的 hook mail_copy 還連 aos repo，下次換版照 setup.md 換」 | 已換：aos-private c307764（butler shell 改連安裝，註明換版到 c2710b86d 後）；活樹 user/agent/save.json 的 mail_copy 指 `~/aos/home/lib/agent/butler/mail_copy` | next 刪換版那句，留其餘題 |
| after-promote-fixes | next「24a8e48b2 另有 install、agentext.py、agenthelp.py 三檔等執事施工一起交」；「timer/main-detail.md 要補一句」；第 6 條整條沒做 | 三檔隨 65ca9fbef（12-17 16:40）交了；那句 398ad1142 補了（main-detail.md:20 cannot-be-called）；ext-register 第 1 批已做（19807210a、0525cf9f0） | 刪前兩句；第 6 條寫「第 1 批已做，剩後幾批」 |
| aspect-build | 「四筆都在安裝（ce5538782）」；「kernel 與 p9ft 都是 12-19 10:48 才起」 | 四筆都在 c2710b86d 內；kernel/pid 與 p9ft 都是 12-20 09:13～09:24 起的 | 換雜湊與時間；規範兩處（agent/ext.md、llm/kernel/main.md:28）仍沒改，next 不變 |
| llm-kernel-tails | 「都已在安裝（ce5538782）」；see `~/aos/scratch/astra-review-1218/25acec573.diff` | 在 c2710b86d 內；那個 diff 檔不在；四處程式 12-19 起沒 commit，仍沒修 | 換雜湊；see 改 `git show 25acec573` |
| llm-iface-3 | 「這些都在安裝（ce5538782）裡」 | 都在 c2710b86d 內 | 只換雜湊 |
| switch-holes | 「早上那次掛載的舊 p9ft 行程換版後沒退」 | `pgrep -af p9ft` 只剩 12-20 09:13 起的一對（19807、19824） | 刪那句 |
| proto9-next | 「namespace kernel（七件事等他談）」；「eca 當 kernel（12-09 晚在家做了些沒 push）」 | 12-16 已寫 proc/ns 規範（9df912477、a9366ef1e、b176acb3b）；eca 當 kernel 現在是 eca-kernel 那條 | 寫「ns 規範已有，七件事剩哪些未核」；eca 那句改「見 eca-kernel」 |
| ideas-after-1216 | next「見 iface-rewrite、llm-iface-3」 | iface-rewrite 那鍵 12-19 刪了（0f82d2cb3）；點子 9 的 preset 一串模型已做並裝（5e6a16dcb…25acec573） | 拿掉 iface-rewrite；點子 9 註「preset 已做」 |
| maigpt-private-repo | 「已寫進 user.md「換版時能刪什麼」」 | user.md 沒這節（12-17 併成短版時拿掉，f543ab94e） | 改「原寫在 user.md，12-17 併檔後不在」 |
| org-1123 | what 說 ③ 不用再做，next 仍列「還開著：③ 規矩卡 9206 bytes」；標題指 wf/org | 自相矛盾；wf/org 12-14 刪了（09202f2bd），wf/company 也不在 | next 刪 ③；凍結條，或整條刪，他定 |
| arknights-kb | 「到至少 2026-12-14，~/code/playground-ak5 不刪」 | 日期過了；家機 `ls -d ~/code/playground-ak5` 不在（公司那台沒查） | 刪條；公司那台若在，問他 |
| doc-drift-1212 | see [手冊](company/README.md)、[管家帽](company/hats/steward.md) | 兩檔不在（what 自己也寫 wf/company 已不在）；三份文件的「寄他的信箱」半句仍在 | 刪兩條 see，其餘不變 |
| eca-agy | 第 2 句「模型 gemini-pro-orchestrator-argon」 | 同條後面已改 neon；活樹 argon 的 save.json 只有 neon。寄信、多輪仍沒測（27ab193bc 驗的是工具） | 併成一句「模型 neon」 |

## 沒問題的

lib-aos-underscore、llm-proxy-shape（aos-private dc67f61、0340e8f 與 prompt.md 都在，公司那台仍未做）、proto8-tails、aos-public、user-to-win、old-ideas-1217、idle-agent、wca-real-page、wca-no-repaste、wca-agent-1214（這三條的公司機事實家機查不到；wca-agent-1214 寫「沒動程式」指 p9-wca-1214 沒施工，屬實，但另一條線 12-17 做了 defs/wca 範本 cb3c0e7cb，開工前可一併看）。
