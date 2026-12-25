在 p9ft 的節點夾裡怎麼叫那隻 proc，以及掛載卡住或殘留時怎麼收。

← [p9ft](../README.md)

## 在節點夾裡叫那隻 proc

站在節點夾裡打 `aos req . agent say "hi"`（`.sock` 會把呼叫帶到那隻 proc）。面向夾的連結讓這些也通，跟在真夾裡打的一樣：

```sh
aos exec . eca open -a      # 開 eca 的畫面並接上這個終端機
aos exec eca open -a        # 同一件事（eca 是面向夾）
aos req agent status        # 經 agent/.sock
aos req kernel ls           # 帶著 kernel 的節點，清單有列 kernel 時
```

想少打字，可以自己把這個函式貼進殼設定（`~/.zshrc`、`~/.bashrc`），p9ft 不替你改：

```sh
say(){ aos req . agent say "$*"; }
```

之後在節點夾裡打 `say hello, how are you` 就行。光打 `say`、不用任何設定就能用的做法沒有做。

做不到的：

- 更裡面一層的程式（例如 `agent/mail/.exec`）沒有，只給第一層面向的 `.exec`、`.sock`。
- 程式拿到的 `AOS_OBJ` 是掛載裡的路徑；會存路徑的程式存到的是掛載路徑，卸了就指不到（eca 的 `eca/.exec` 不存）。
- meta 用 `"mapping"` 指到別處的、`AOS_MTPP` 前綴下的 metatable 不帶過來，只帶 `.exec`、`.sock`。
- 撞名時面向夾讓給子節點，打 `@real/<名>`。
- 清單沒列 kernel 的節點沒有 `kernel/` 面向夾，`aos req kernel ls` 不通，打 `aos req @real/kernel ls`。kernel 起來時會自己在 `K/meta.json` 登記 kernel（12-18 起），所以新版起的 kernel 節點都有；舊版起的、還沒用新版重起過的才沒有。

## 卡住或殘留時

- `aos-mount` 掛的：`aos-unmount <掛載點>`（`~/aos/mnt` 可以不寫）；有殼站在裡面時它退 1、列出是誰，加 `--lazy` 才硬卸；殘留的斷掉掛載也卸得掉，順手清掉 `<掛載點>.ctl`。
- `--lazy` 卸掉後，同一個地方馬上可以再掛，就算舊的那隻 p9ft 還在（有殼站在舊掛載裡）。舊版的 p9ft 還在的話，`aos-mount` 會拒絕並說原因：它結束時會把新的掛載一起卸掉。先離開舊掛載的資料夾（`cd` 出去），或給別的掛載點。
- 掛載不回應（`ls` 一直停著）：打 `aos-unmount --lazy <掛載點>`。它卸掉掛載並切斷連線，在裡面等的、站在裡面的都會拿到錯誤。
- `$P/p9ft.sh down` 卸不掉：`fusermount3 -u ~/aos/scratch/p9ft/mnt`；有殼站在裡面時加 `-z`。
- p9ft 跟它的看門行程一起被砍（例如 `kill -9` 兩個都砍）會留下一個斷掉的掛載（Transport endpoint is not connected）。這時 `p9ft.sh status`、`p9ft.sh up`、`p9ft` 都會直接印要打的那行：`fusermount3 -u <掛載點>`；`p9ft.sh down` 也會把它拿掉。只砍 p9ft 本身的話，看門行程會自己卸。
