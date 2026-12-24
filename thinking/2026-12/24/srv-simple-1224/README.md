srv-simple-1224：固定位置改成一個設定檔 `kernel/links.json` 配一支小腳本 `aos-link`；kernel 裡管門牌的那一整套拿掉。

# srv-simple-1224

← [12-24](../README.md)｜推翻 [srv-self-1223](../../23/srv-self-1223/README.md) 與 [hr-srv-names-1224](../hr-srv-names-1224/README.md)

## 他的話

- 「然後門牌那東西，其實可以很簡單，就一個小腳本配小設定檔，把一些東西mount到指定位置，如果他的原始目標換了地方，那就調整一下設定檔就好，感覺有點把它搞得太複雜了。」
- 「丙，直接推翻」
- 「srv？emmm，這會讓人感覺是只用於service這種固定的東西，但這個可能會應用在多個地方，並且被多個子樹使用或嵌套使用。然後是否可以用.json？」

## 現在是什麼

1. 每個 kernel 可以有一個 `kernel/links.json`，寫「哪個位置」指到「哪裡」。
2. `aos-link <根>` 照檔案把連結放好；底下的 kernel 有自己的檔也一起做。
3. `aos-boot` 每次開機先跑一次；檔案寫錯只印一行，照樣開機。
4. `aos-link --check <根>` 列出每個位置指到哪、那邊答什麼。
5. 連結就是普通連結，kernel 不知道它，也不會動它。

他改的只有這個檔，搬了家就改右邊那格、再跑一次 `aos-link`：

```json
{"kernel/srv/eca-kernel": "kernel/procs/llms/kernel/procs/eca-kernel",
 "kernel/srv/api-proxy": "kernel/procs/llms/kernel/procs/api-proxy",
 "kernel/srv/api-local": "kernel/procs/llms/kernel/procs/api-local"}
```

## 拿掉了什麼、少了什麼

- 拿掉：`kernel srv` 指令、名冊裡的角色、起停時自動掛收、每 2 秒的巡查、一個角色只准一個 proc、`--under`、隱藏記號、往上找最近的、`$AOS_SRV`、舊的 `wf/tools/aos-srv`。
- 服務停了，連結還在：叫它會說沒在跑（以前說那裡沒東西）。
- `aos-mv` 搬了被指到的 proc，連結不會自己跟過去：它最後會說還剩這件，要改檔、跑 `aos-link`。
- 子樹裡的人不會自動找到上面的：設定他的人寫哪條就是哪條。`aos-top -q <子 kernel>` 也一樣，要加 `--eca-kernel`。
- 從檔裡拿掉一行，連結不會被刪：自己 `rm`。

## 自己選了什麼（沒問他，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 位置的範圍 | 在自己的 kernel 夾裡、不在 `kernel/procs/` 裡；所以兩個檔不會寫到同一個位置 | 還不能設 | [link.md](../../../../proto9/spec/proc/kernel/link.md) |
| 不刪連結 | 不刪（腳本不記得哪些是它放的） | 還不能設 | link.md |
| 那裡已有真的檔或夾，或前面隔著連結 | 不動、說一句、其他照做 | 還不能設 | link.md |
| `--check` 的結束碼 | 連結不對或目標不在才算錯；停著不算 | 還不能設 | link.md |
| 拿掉的 `kernel srv` | 跟不認得的字一樣回 2，不另外提示 | 還不能設 | |

## Swap steps (window, English)

Order matters: the installed kernel (6368acd42) removes a service's link when that service stops, so after the shutdown the three links are gone; only the file brings them back.

1. Before the shutdown (the old version ignores the file): write the JSON above to `~/aos/run/root/kernel/links.json`. Check: `python3 -m json.tool ~/aos/run/root/kernel/links.json`.
2. Stop, move the home away, install to the same path, as always.
3. `~/aos/home/bin/aos-link ~/aos/run/root` : prints the three links (the texts are the ones there today, `../procs/llms/kernel/procs/<name>`). `aos-boot` does the same; doing it first shows a mistake before anything wakes.
4. `aos-boot ~/aos/run/root`, wait until the services are up, then `aos-link --check ~/aos/run/root`: three lines, each ending in `running`, exit 0. `aos-boot` returns before the procs are awake: a line that says `takes no requests now` in the first seconds is not a fault, ask again.
5. The registries' `"srv"` fields are ignored and are gone after the first write. Nothing to do.

If the file was forgotten: write it and run `aos-link ~/aos/run/root`; no restart is needed, except of shut-in procs whose list names a link (their box was made without it).

## Rollback to 6368acd42

1. Stop, put the old home back. The new kernel removes no link, so the three stay.
2. Boot. The old kernel treats them as links made by hand: they work, and stay when a service stops.
3. To have the old kernel manage them again (needed only for its up/down behaviour), once:
   ```sh
   L=~/aos/run/root/kernel/procs/llms
   for n in eca-kernel api-proxy api-local; do aos req $L kernel srv $n $n; done
   ```
   Each prints nothing and exits 0; the link already there leads to that proc and is kept.
4. `links.json` may stay: the old version does not read it.

## Review and tests

A cold review found ten faults; all are fixed. The serious one: a sub-tree could swap a folder for a link while `aos-link` ran and have files outside it replaced. Now everything below the root is opened with `kernfd` (no link followed) and changed through that fd; a try with 24000 swaps wrote nothing outside.

- `p-link.sh` (new) covers the script, the boot, an old registry with roles, and links that stay. The kernel spec's own checks pass.
- The upgrade from 6368acd42 and the rollback were run on a scratch tree with the three real names. No full suite was run.
- To rename: `aos-link` and `links.json` are plain words in what `git grep -l 'aos-link\|links\.json' -- proto9 wf` lists; the files `aos-link`, `link.md`, `p-link.sh` carry the name too.
- The old files nobody uses any more (18) are deleted from the working tree; the window commits that.
