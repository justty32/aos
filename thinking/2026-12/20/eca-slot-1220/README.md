這夾是線 eca-slot-1220 的紀錄：照他 12-20 的設計，eca kernel 改由 eca agent 的 llm 那行指名，`AOS_ECA_KERNEL` 整個拿掉。

# eca-slot-1220：eca kernel 寫在 llm 那行

← [12-20](../README.md)｜他的原話與作廢的計劃 [res-kernel-1220](../res-kernel-1220/README.md)｜前情 [eca-kernel-1219](../../19/eca-kernel-1219/plan.md)｜進度條目 `eca-kernel`

## 他的話（12-20）

- 「eca kernel這塊就很簡單，一個eca agent，他的llm那塊，就是跑eca-llm，呼叫方式跟普通的llm執行一樣，普通的llm執行，是往llm kernel那邊扔一個請求，而eca-llm則是往eca-kernel扔。」
- 「eca-kernel 收到請求後想幹嘛就幹嘛，想怎麽做就怎麼做，一開始可以先做發名額。不用考慮那麼多，名額夠的話就返回退出碼0或OK，至於對方要不要遵守，是對方的事。」
- 更早：「少用環境變數，用設定檔或啥的都可以」、「爲啥root kernel要有aos eca kernel」。

## 做了什麼

- 新字一個：eca-llm 自己的旗標 `--eca-kernel <K>`（K 的根，絕對路徑），寫在 eca 的 llm 那行，例如 `aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel $K --model sonnet`；照前例：eca-llm 自己的旗標本來就是 `--名字 值`（`--bin P`、`--a2a-wait S`），名字用 proc 的名字 eca-kernel。`aos-eca-run` 收同一個旗標。
- 程式（`proto9/lib/agent/eca/`）：eca-llm 從自己的 argv 讀 K，起 CLI 時套 `aos-eca-run --eca-kernel K <cli> --`；那行沒寫就不套、不問、不算。`eca open` 從 X 的 llm 那行讀 K，窗格的指令帶 `--eca-kernel K --adopt …`，不再往環境塞東西；`peek status` 的 `slot:` 行只在那行有寫時出現。`--eca-kernel` 給相對路徑是壞呼叫（eca-llm 退 2）。`AOS_ECA_KERNEL` 從程式、lib 文件、規範、手冊、安裝說明整個拿掉。
- eca kernel 本身沒改（take、adopt、queue、上限照舊）；拿不到名額時照舊：eca-llm 退 1 說 `no eca slot:`，eca open 拒絕。
- 規範英文：agent/eca 的 main、main-screen、impl/main，kernel 的 main（`### AOS_ECA_KERNEL` 改成 `### Which eca kernel is asked`）、main-detail、readme、impl/run；手冊 eca.md、eca-kernel.md（`## which K`）；安裝說明 docs/05 改成「要被算的 eca 把 K 寫進它的 llm 那行」，不再改殼、不重起 root kernel。

## 怎麼驗的

- 新測試 `proto9/test/eca/kernel-line.sh`（harness `eca-kernel-line`，14 項）：自己 boot 一棵樹、起 eca-kernel（pi 最多 1）、假 `pi`；那行寫 K 的一輪被算（queue 顯示佔 1、帳本一行）、佔滿時 `aos-eca-run --eca-kernel K --nowait` 退 75、那行沒寫 K 的一輪照跑不算、相對路徑退 2。暫存樹 14 過。
- `proto9/test/run`（暫存 home，疊上工作樹的改動）101 過 0 不過。
- 手動（暫存樹、假 claude、tmux）：那行寫 K 時 `peek status` 有 `slot: none`，拿掉就沒有；K 的上限表壞時 `eca open` 被拒；上限 1 時 `eca open` 成功、K 的 queue 顯示 screen 佔著、`peek` 說 `slot: held`、`eca close` 後歸 0。
- 第三個 commit：測試登記進 `proto9/test/run`；test/README 超過 4 KB，eca 那張表搬到新的 `proto9/test/eca/README.md`。重跑 test/run：疊上工作樹時 130 過、fit 與 fit-test 各 1 不過（`spec: no object listed to fit`，是別的線還沒交的 `proto9/spec/spec/decl.json` 引起）；不疊、照 HEAD 跑 fit 與 fit-test 43 過 0 不過。

## 還剩

- 活樹那步（要他說）：換版後，哪幾隻 eca 的 llm 那行要寫上活樹的 eca-kernel（`~/aos/run/root/kernel/procs/eca-kernel`）由他定，窗口用 `agent llm set` 加。
- （已做，第三個 commit）規範中文七頁用 `wf/tools/spec-zh gen --model sonnet` 產、`adopt` 進 spec-zh。工具的毛病：標題對照表照「同位置」把舊中文標題當新英文標題的翻譯，改名的標題會留著舊字（`AOS_ECA_KERNEL`）；這次先把兩頁舊中文標題換成「問哪一隻 eca kernel」再重產那三頁。工具沒改，回報給窗口。
- 看到但沒動的（eca kernel 原有的行為）：`--nowait` 被拒那次也在帳本留一行（`sec` 是 null）；拒絕訊息寫 `used 2, max 1`，把被拒的那個也算進去了。
