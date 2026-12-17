審閱用譯本，譯自 proto9/install/handbook/kernel-agent.md（未 commit 的工作樹，12-17），不是正本、不裝。

怎麼在你底下起一隻 agent、給它工作、把它停掉：照順序的步驟，每步附上它靠的那條規範。

# steps

1. 選 kernel K。你帶著 kernel 領域的話，K 就是你，新 agent 在你底下；不然 K 是 `$AOS_KERNEL`，新 agent 在你旁邊。`iface/agent/main/restart.md#/Starting other procs`
2. 要自己當 kernel，就加上這個領域；`ext rm kernel` 再拿掉，你底下的會睡著。`iface/proc/kernel/as-kernel.md#/How to carry it`
3. 用 `kernel exec` 從一個原始碼夾起它；印出的最後一行是它的 proc id。`iface/proc/kernel/main.md#/exec`
4. 它的根是 `K/kernel/procs/<id>`。`iface/proc/kernel/main.md#/Where instances live`
5. 用 `say` 加 `--from` 給它工作，它才知道要回給誰。`iface/agent/from.md#/--from`
6. 用 `kernel ls -l` 看；用 `kernel kill` 停，用 `kernel start` 在它的實例上再起來。`iface/proc/kernel/main-restart.md#/start`

# lines

```
aos req "$AOS_AGENT_SELF" ext add kernel        # once, to have it under you
K=$AOS_AGENT_SELF; aos req "$K" ext ls | grep -qx kernel || K=$AOS_KERNEL
id=$(aos req "$K" kernel exec --cwd "$PWD" "$AOS_HOME/src/eca-claude" | tail -1)
sub=$K/kernel/procs/$id
aos req "$sub" agent say --from "$AOS_AGENT_SELF" 'work; mail me when done'
aos req "$K" kernel ls -l                       # all of them, with their state
aos req "$K" kernel kill "$id"                  # stop; kernel start "$id" starts it again
```

（程式區塊照原文；註解依序是：只做一次，讓它在你底下；全部列出來，帶狀態；停掉，`kernel start "$id"` 再起來。）

# after

- See or change its model:（看或換它的模型）
  `aos req "$sub" agent llm`
- Hear from it when it is done:（它做完時收到它的消息）
  見頁 `doc/handbook/mail.md`
- Stop being a kernel, and put the ones under you to sleep:（不當 kernel 了，讓你底下的睡著）
  `aos req "$AOS_AGENT_SELF" ext rm kernel`

Mind: 你停下時，你底下的 agent 也一起停，你再起來時它們也醒。`iface/proc/kernel/as-kernel.md#/How to carry it`
Spec: `iface/proc/kernel/as-kernel.md`
Spec，要從哪個原始碼夾起：`doc/handbook/source.md`
