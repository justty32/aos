This page shows how to start one eca kernel per computer under the root kernel. It limits how many coding CLIs can run at once and measures their CPU and memory use.

English | [繁體中文](05-eca-kernel.zh-TW.md)

← [Index](../README.md) | Covers: Starting the eca kernel | Previous [04-files-and-texts](04-files-and-texts.md)

## Starting the eca kernel

The spec is at [spec/agent/eca/kernel/](../../spec/agent/eca/kernel/readme.md) (installed at `spec/agent/eca/kernel/`). Start it once. After that, it starts and stops with the root kernel:

```sh
aos req ~/aos/run/root kernel exec --name eca-kernel "$AOS_HOME/src/eca-kernel"
echo '{"kernel/srv/eca-kernel": "kernel/procs/eca-kernel"}' > ~/aos/run/root/kernel/links.json; aos-link      # its fixed link, once; when the file is there already, add the entry to it instead
K=~/aos/run/root/kernel/procs/eca-kernel
cat > $K/eca-kernel/limits.json <<'EOF'
[{"cost": "running", "cli": "claude", "who": "all", "per": "now", "max": 5, "then": "wait"},
 {"cost": "mem", "who": "all", "per": "now", "max": 40000000000, "then": "warn"}]
EOF
aos req $K eca-kernel queue      # Example first line: running 0 waiting 0; claude 0/5; mem -; cpu -
```

`kernel/srv/eca-kernel` of the root then leads to it, and `aos-boot` keeps it so. When it moves, edit the file and run `aos-link` ([spec/proc/kernel/link](../../spec/proc/kernel/link.md)).

To have an eca counted, put K in its llm line (no environment variable or root kernel restart needed):

```sh
aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel $K --model sonnet --dangerously-skip-permissions
```

This replaces the whole llm line, so keep the flags the eca already uses (the shipped line includes `--dangerously-skip-permissions`). Put eca-llm flags such as `--eca-kernel` before the CLI flags.

- The rules above allow up to 5 concurrent claude instances; the rest queue. If memory across all slots exceeds 40 GB, the kernel only writes a log line. Without `limits.json`, it measures and records usage but enforces no limits.
- To change a number, find the rule number with `aos req $K eca-kernel limit ls` and change it with `aos req $K eca-kernel limit set <rule-number> <max>`. The kernel reevaluates queued requests immediately.
- The ledger is at `$K/eca-kernel/ledger/<UTC date>`, with one line per slot returned.
- An eca without `--eca-kernel` in its llm line works as before: it does not request a slot and is not counted.
- When an eca has `--eca-kernel` in its llm line, eca-llm wraps every CLI launch in `aos-eca-run`. If all slots are in use, that turn queues (the `slot:` line in `peek status` shows it is waiting). Time in the queue counts toward the llm timeout. `eca open` takes a slot for the screen first. If all slots are in use, it fails immediately unless you pass `--wait`. See main and main-screen in [spec/agent/eca](../../spec/agent/eca/readme.md). For agents, see `doc/handbook/eca-kernel.md`.
- K does not kill or throttle any CLI or reclaim slots from idle screens. If open screens use all slots, background eca runs keep waiting until someone runs `eca close`.
- For manual steps, see [lib/agent/eca/kernel/docs/03-by-hand](../../lib/agent/eca/kernel/docs/03-by-hand.md).
