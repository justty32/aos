發請求與接請求兩邊共用的程式：線上的格式、連 sock、起程式收輸出、「之後才跑的程式」，還有 `layout-check`。

# lib/base/req

← [lib](../../README.md)｜規範：[spec/base/req](../../../spec/base/req/readme.md)

## 入口

- `layout-check`：`layout-check ROOT...`，看一個根的最上層有沒有照建議的佈局擺（規範 base/req 的 top），不合的一條印一行 `note:`，都合就印 `ok`，兩種都退 0。裝好在 `bin/aos-layout-check`。

## 模組

- `aos_wire.py`：請求的線上格式，兩邊都用：第一行（`argv_line`、`read_argv_line`）、回覆的框 `o`、`e` 與收尾 `x N`（`frame`、`unframe`）。
- `aos_sock.py`：連 sock 的兩種：unix socket，或指標檔（`tcp 127.0.0.1:<埠> <密碼>`，先送密碼那行、等一行 `ok`）。`aos_req` 與 aos 指令的 `aos_ops` 用。
- `aos_req.py`：發一個請求：找 X 收請求的地方（sock，或 `.in`／`.out`），再一路寫出或一次收齊（逾時、取消）；`print_reply` 把回覆寫到自己的 stdin／stdout／stderr，是唯一的這一種寫法（X 關在 namespace、那一路是終端機時先經 `aos_plain`）。aos 指令、`aos_caller`、`aos_serve`、kernel 與 `aos-boot`、`aos-shutdown` 用。
- `aos_plain.py`：不可信那一方來的字弄乾淨給終端機看：換行、tab 以外的控制字元與不是 UTF-8 的位元組都顯示成 `?`（`plain`、分段餵的 `Plain`）。`aos_req` 與 aos 指令的 `aos_helpobj` 用。
- `aos_caller.py`：呼叫端的一次呼叫：`run_capture` 跑一支程式或 exec 的 metatable、收齊輸出（逾時、取消、「起不來」）；逾時、取消時用 `killtree` 收掉它那一組行程，連它起的、搬到別的 session 的也一起（`killpg` 只收那一組）；它自己收回（reap）行程只在 `p.aos_lock` 底下，別條執行緒的 `killtree`、`killpg`（agent 的 `kill_children`）碰不到已經收回、pid 可能給了別人的；`req_capture`、`req_stream` 經過 `aos_req` 發請求。多數程式經 `base/aos_lib.py` 用它。
- `aos_kill.py`：收掉呼叫端起的行程：`killpg`、`killtree`（先 SIGSTOP 凍住、看到沒有新的再一起 SIGKILL，中途出錯也不留凍住的）、`stop_kill`、`kill_procs`；知道是誰的行程用 (pid, 開始時間) 記、經 pidfd 送訊號，不會打到換了人的 pid。`aos_caller` 把它的名字一起給出去；eca 的畫面（`agentscreen.py`）也用。
- `aos_serve.py`：`.sock` 的接收端：讀第一行（多長、多久有上限）、跑處理的函式、把輸出包成 `o`、`e` 框與收尾 `x`。處理函式可問 `peer_pid()`：這通請求對面行程的 pid（SO_PEERCRED），沒有就 None。輸入只有對方關掉寫的那一半才算結束：整條連線沒了丟 `CallerGone`、自己要停丟 `CutOff`，要整份 stdin 的請求都不做；3 秒沒東西來就在呼叫端的 stderr 說一句。`SockLimits(idle=…)`（信箱的收件口用）：太久沒送東西就斷，滿了時頂掉最舊、還沒送完的那條。每個收請求的 proc 經 `base/aos_lib.py` 用它。
- `aos_later.py`：「之後才跑的程式」（規範 base/req 的 later）：存沒換的字，跑的時候才把 `$AOS_…` 照跑的那方的 env 換掉。agent 的 llm 那行、工具、hook、timer 與 llm kernel 的模型名單都用它。
