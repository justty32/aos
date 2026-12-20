一批小修：aos-shutdown／aos-boot 不再把 CLI 起的剪貼簿小程式（wl-copy）算進樹、替身夾規範寫進 base/real.md、tool/ 與 lualib 的舊條號換成節名、新人第二輪 K12～K16 的字修掉；還開著的是「停樹時提醒 webchat W 在送話」（要他裁怎麼提醒）。

# small-fix-b-1220：小修一批

← [12-20](../README.md)

## 做了的

| 項 | 改了什麼 | 怎麼驗 |
|---|---|---|
| switch-holes 剪貼簿 | `lib/proc/kernel/kernold.py` 的 `procs_under` 跳過名字是 wl-copy、xclip、xsel 的行程（`/proc/N/comm`）；aos-shutdown 的 `--help`、kernel 夾 README 跟上。前例：11-15 換樹被 wl-copy 擋，他說「乾，好煩喔，到底爲啥要檢查這麼多啊」，f737ab072 起「tmux、claude、wl-copy … 都不算」 | 暫存夾起兩支帶 `AOS_KERNEL`、`AOS_AGENT_SELF` 的行程（一支叫 wl-copy、一支別的名字），`procs_under` 只列後者 |
| aspect-build 替身夾 | 新頁 `proto9/spec/base/real.md`（什麼是替身夾、經過它的路徑怎麼換成真路徑、會存路徑的一方只存真路徑）；`base/index.md` 加一列；`agent/mail/main/send.md` 的 `--to`、`proc/kernel/main.md` 的 `add` 各一句指過去 | end-check 的 spec 檢查器過 |
| after-promote-fixes 第 5 條尾巴 | `tool/base/mail_*/.exec`、`tool/p9ft/disk.py`、`p9ft`、`tool/lualib/aos.lua`、`aos_agent.lua` 的「mail rule 7」「ext-common rule 6」這類換成 `"節名" in aos-spec/路徑`；順手把 disk.py 第 1 行、p9ft 第 175 行折到 200 字內 | 語法檢查（py、luac）；`grep -rnE "rules? [0-9]+" proto9/tool` 沒有 |
| 新人 K12～K16 | 01：信任框那句寫準（沒開畫面 ask 照常，開著又沒答才退 3）、起停多一行用 `agent ask` 問 eca-claude、停了再起畫面是關的；02：金鑰檔只能自己讀（600）；`install --help` 多一行說 aos-spec/<路徑> 在 repo 是 proto9/spec、裝好是 $AOS_HOME/iface（兩邊都沒錯，是沒說），順手修 `--help` 尾巴多印一行 `set -u` | 讀過 oaicli.py、llmkconf.py 的權限檢查與 ecallmscreen.py 的信任框判斷；`install --help` 實跑 |

整套測試：`proto9/test/run` 在 scratch 的 home（`--overlay-changed`）上 2263 過、0 不過。

fit/README.md 的檔表（第 4 項）已經在 b5ba2c2f7（fix-mismatch-1220）補了，end-check 也過，沒動。K11、K3 沒碰。

## 還開著

- 停樹時 webchat W 在送話要不要提醒、怎麼提醒，要他裁（見 switch-holes 的 next）。webchat 這次歸 audit-tails-1220，沒動。
