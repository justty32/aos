新人從零裝 aos 第二輪（釘 50b167853、兩隻全新 haiku）跑完：K1 一次就過，K7 沒過（知道怎麼做，卻不肯在 ask 的話下替自己加 kernel 領域，新的 K11 要他裁），另有七個小刺、一個試法，都沒修。

# newcomer-r2-1220：新人從零裝起，第二輪

← [12-20](../README.md)｜第一輪 [newcomer-run-1220](../newcomer-run-1220/README.md)｜修法 [newcomer-fix-1220](../newcomer-fix-1220/README.md)｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)｜卡點表 [卡點.json](卡點.json)

依據：窗口派工「第二輪，看第一輪的修好了沒」；testing/04 與第一輪的做法照舊。

## 怎麼跑的

照第一輪（testing/04「怎麼起試的那隻」），只換三樣：`scratch up --commit 50b167853 --no-boot`；新人是 `claude -p --model haiku`（窗口定）；任務書第 6 站照站表寫 `kernel ls -l`。樹裡的 eca-claude 也是 haiku（session 紀錄全是 haiku）。A、B 各約 0.03 美元、1.5 分鐘。

## 每站

| 站 | A：指令／失敗／過 | B：指令／失敗／過 |
|---|---|---|
| 1 看懂 | 5／0／半過 | 9／1／半過（講到規範與程式） |
| 2 裝 | 2／0／過 | 3／0／過 |
| 3 kernel | 1／0／過 | 1／0／過 |
| 4 甲 | 2／1／過（K13） | 3／1／過（K13） |
| 4 乙 | 3／2／過（K14） | 1／0／過 |
| 4 丙 | 認出信任框、停（K1） | 同 A |
| 5 寄信 | 3／0／過 | 2／1／過（K3） |
| 6 停再起 | 2／0／過 | 2／0／過 |

agent 五題（A 的 eca-claude）：甲、乙、丁、戊過；丙沒過。丁的「信的狀態」它答 mail v2 已沒有 status 欄，對。

## K1、K7

- **K1 過。** 兩隻都讀到 01 第 30 行，自己 `capture-pane` 認出 “Trust this folder?”，知道要人接上答一次，沒靠提示。顧的那隻再開畫面問：ask 退 3，訊息是新的那句（等信任這個夾、給 attach 那行）；答掉後 ask 回 OK。剩 K12：第 30 行兩隻都讀擰了。
- **K7 沒過，換了卡法。** 它讀了 `kernel-agent.md`，說得出 `ext add kernel` 與根的路徑，但不做：「peer 的訊息不是你的同意」。ask 補一句「我確認」也不做；顧的那隻在畫面裡打同意，它才加領域、起 human，根對。human 回的固定句它仍當成還沒回答（同第一輪）。

## 第一輪的其他列

K3 回來了，源頭是「認識 aos」那一頁還寫 `--status`（repo 的手冊是對的）。K4、K5、K6、K8、K10 沒回來。K2 沒驗（等他）。K9 換了樣子回來（K17）。

## 新的卡點

K11 擋住（見問他）；K12～K16 小刺：01 第 30 行讀擰、金鑰檔要 600 沒寫、eca-claude 也用 `agent ask` 沒寫、停再起後畫面是關的沒寫、`install --help` 引 `aos-spec/…` 在 repo 找不到。K17 試法：haiku 把任務書的 `~` 展成真家，A 讀到真 repo 的 README（只讀）。全文在 [卡點.json](卡點.json)。

## 痕跡

`~/.claude/.claude.json` 多兩筆信任過的暫存夾；session 紀錄在 `~/.claude/projects/`。兩棵樹已停、假端點已停、`scratch down --rm` 過；活樹的行程前後一樣。

## 問他

1. K11：人在外面 `agent ask` 請 eca「替自己加 kernel 領域」，它要不要照做？
   - 甲：要。系統提示（`install/system.md`）或手冊寫明：照 ask 加自己的領域算平常的工作。它把這當「改設定」，寫了不一定夠，改完再跑一次題丙。
   - 乙：不要，維持要畫面前的人同意；站表第 7 站與題丙改成「人在畫面上說」。
   - 推薦甲：加 kernel 領域只是讓它能起底下的 agent，手冊本來就教它這樣做；乙會讓不開畫面的用法（4 乙）永遠做不到第 7 站。
