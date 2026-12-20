mnt-eca-1220：從 aos-mount 掛載的夾（只有 .exec 連到 stub、沒有 meta.json）打 aos call eca 會找錯 agent，已修（obj_of_self 認 stub）、補了測試；待窗口換版後在掛載裡再試一次。

## 毛病

- 在 `~/aos/mnt/repo-aos/main` 打 `aos call eca open -a`，錯成「`$AOS_HOME/lib/agent` takes no requests」。
- 掛載的 `main/eca/` 只露 `.exec`（連到活樹那支 stub），沒有 `meta.json`。stub 設 `AOS_OBJ=<自己的夾>` 再跑 `$AOS_HOME/lib/agent/eca/eca-attach`。
- `proto9/lib/base/aosmt.py` 的 `obj_of_self` 只在「那夾的 `.exec` 找到的檔」realpath 等於 argv0 時才信 `AOS_OBJ`；經 stub 找到的是 stub 本身，不認，eca-attach 就退回用 argv0 往上兩層，得到 `lib/agent`。
- 活樹本夾好，是因為 `meta.json` 的 mapping 讓 `.exec` 直接對到 eca-attach。portable-1220／portable-tails-1220 把連結換成 stub 時留下的。

## 改了什麼

- `obj_of_self` 多認一種：那夾的 `.exec`（跟著連結讀）內容正好是 `stub_text(stub_target(argv0))`——也就是 `place_stub` 為這支程式寫的那支 stub。別支程式的 stub、`AOS_OP` 不是 exec，照舊不認。
- 一併好的：靠 `obj_of_self` 的 mail-exec（`X/agent/mail/.exec`）、agent-src、kernel、webchat、eca-kernel、llm-kernel，經 stub 跑、旁邊沒 `meta.json` 時都拿得到自己的夾。
- aos-mount 不改：spec（aos-spec/proc/portable「Links into the install」）說 stub 自己就要能把夾告訴程式，不靠 `meta.json`；而且 aspect 夾（`eca/`）只放連結，`meta.json` 裡相對路徑的 mapping 在掛載裡也對不上，加了反而半套。

## 測試

- 新 harness `stub-view`（`proto9/test/base/stub-view.sh`，不起 kernel）：有 `meta.json` 的夾、只有連結的視圖（`aos exec V eca`、cwd 在 V 的 `aos exec . eca` 與 `aos call eca`）、沒 `meta.json` 的複本直接跑 stub、經視圖直接跑 stub；mail-exec 的 `obj_of_self` 同樣兩種；別支程式、`AOS_OP=read` 得 None。
- 用 `eca help x`（唯讀，退 2，印出它找到的 agent 根）驗，不用 `open -a`。舊碼裝成的 home 跑這支：6 個 FAIL，正好重現（印出 `home/lib/agent`）；新碼全過。

## 換版後

- 窗口換版後在 `~/aos/mnt/repo-aos/main` 打 `aos call eca peek status` 看是否回 main 的狀態，再試 `open -a`。
