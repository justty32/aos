怎麼手動試 eca-kernel 與 eca-run（假 CLI，不叫模型）。

# lib/agent/eca/kernel：手動試

← [lib/agent/eca/kernel](../README.md)

一支 bash 先清掉所有 `AOS_*`，在暫存夾裝一棵、起一個根（不碰活樹），再起 K：

```sh
proto9/install/install /tmp/h && export AOS_HOME=/tmp/h PATH=/tmp/h/bin:$PATH
aos-boot /tmp/r
aos req /tmp/r kernel exec --name eca-kernel --log log "$AOS_HOME/src/eca-kernel"
K=/tmp/r/kernel/procs/eca-kernel
echo '[{"cost": "running", "who": "all", "per": "now", "max": 1, "then": "wait"}]' > $K/eca-kernel/limits.json
```

拿名額、看佇列：

```sh
AOS_ECA_KERNEL=$K aos-eca-run claude -- sleep 20 &          # 拿到、起 sleep
AOS_ECA_KERNEL=$K aos-eca-run --nowait claude -- true; echo $?   # 滿了：75
aos req $K eca-kernel queue                                  # running 1/1 waiting 0; mem …; cpu …
aos req $K eca-kernel take claude                            # 排隊；輪到時印 slot <號碼> <key>，Ctrl-C 就還
aos req $K eca-kernel limit set 1 2                          # 等的人馬上拿到
cat $K/eca-kernel/ledger/*                                   # 帳本
aos decl $K                                                  # 宣告
aos-shutdown /tmp/r
```

整套自動檢查（PASS/FAIL 一行一項）在這條線的暫存夾，沒進 repo（repo 不放 proto9 的測試）。
