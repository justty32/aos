沙盒清單沒寫 `env` 時，不再把 kernel 整份環境（含金鑰）帶進箱子，只給一小份預設：登入常見的幾個加 aos 自己的 `AOS_*`。

← [2026-12-22](../README.md)

線 ns-env-1222，12-22。依據：他 12-22 在窗口選「沙盒漏環境變數」。原題在 [link-sandbox-1217/04](../../17/link-sandbox-1217/04-沙盒-現況.md)「還缺的」最後一條，也是 [ns-blockers-1220](../../20/ns-blockers-1220/README.md)「剩的」第一條。程式與規範 sol6 寫、我審過；活樹沒碰，要等下次換版才上線。

## 定了什麼

照 Unix 慣例（sudo 的 env_reset、systemd 給服務的環境）自己定，沒問他：

- 沒有任何清單寫 `env` 時，只傳：`PATH`、`HOME`、`USER`、`LOGNAME`、`SHELL`、`LANG`、`LANGUAGE`、`TERM`、`TZ`、`LC_` 開頭的、`AOS_` 開頭的。Windows 再加 `SYSTEMROOT`、`WINDIR`、`COMSPEC`、`PATHEXT`、`TEMP`、`TMP`、`USERPROFILE`（Python 在 Windows 少了它們會壞）。
- 寫了 `env`（連 `[]`）就照舊只給列的，預設不再加。
- `AOS_PROC_SELF`、`AOS_KERNEL`、`--env` 給的照舊蓋在上面。
- 沒放進預設的：`TMPDIR`（箱子裡 `/tmp` 是自己的，指去外面反而錯）、`XDG_RUNTIME_DIR`、`DBUS_SESSION_BUS_ADDRESS`（nsbwrap 本來就另外處理）。

## 改了哪

- `proto9/lib/proc/ns/kernns.py` 的 `target_env`。
- 規範 `proto9/spec/proc/ns/`：`main.md`（env 段多一條）、`main-detail.md`（「沒寫 env」改成給預設；env 段列出預設名字）、`kernel.md`（exec --ns 那條）。
- 新測試 `ns-env-default`（`proto9/test/ns/env-default.sh`，登記在 `proto9/test/run`）：kernel 起時環境裡放一個假金鑰 `NS_ENV_SECRET`，沒寫 `env` 的箱子要有 `PATH`、`HOME`、`LANG`、`LC_TIME`、`AOS_*`、沒有假金鑰；寫了 `["NS_ENV_SECRET"]` 的只有它與 kernel 給的。失敗時只印名字不印值。

## 測試

scratch 兩套（base＝HEAD、new＝HEAD 疊這六個檔），跑 `check` 與全部 ns 的 harness：

- base：151 過、1 不過，就是新的 `dflt-drops`（舊碼漏了假金鑰，證明測得到）。
- new：152 過、0 不過。

## 看到的、沒做的

- 活樹現在唯一關著的（webchats-maigpt 底下的 test）清單有寫 `env`，不受影響。
- Windows 那份 ns 在 `aos-comp-wsl/win-kernel`、`win-proc`，不在這個 repo；要一樣得那邊跟著改。
