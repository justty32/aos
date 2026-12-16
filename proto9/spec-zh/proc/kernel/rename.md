這份是 kernel 規範的支線「rename」：替底下一隻 proc 改 proc id；細項在檔尾。

# kernel：rename

← [kernel](readme.md)

proc id、本體、狀態（`running`、`stopped`、`sleeping`）、add 進來的見主線；`--cwd`、`--env` 見支線 [exec.md](exec.md)，`--log` 見支線 [log.md](log.md)。X 是 kernel 的根基。

## rename

`rename <proc id> <新名字>`：把底下一隻 proc 的 proc id 改成 `<新名字>`。成功時返回碼 0，stdout 不輸出東西。

之後 `X/kernel/procs/<新名字>` 就是它的本體，舊的路徑不在了。

- 本體還是同一個，裡面的東西原樣。名單上記的 target、`--cwd`、`--env`、`--log`、狀態照舊。
- exec 起的 proc，只有 `stopped`、`sleeping` 的可以改。`running` 的要先停。
- add 進來的 proc：只改 `X/kernel/procs/` 底下那個連結的名字，本體不動。
- 要嘛改成，要嘛完全沒改。
- 只有這個呼叫算改名。

## 細項

### rename

照舊的：

- 裡面的東西：它的 log、各領域存的東西、它自己底下的 proc 連同各自的 proc id。
- 狀態：`stopped` 還是 `stopped`；`sleeping` 還是 `sleeping`，kernel 再起時照主線「kernel 停時與再起時」叫醒。
- `--cwd`、`--env` 的值 kernel 不改。指到舊本體裡面的，叫的人自己負責。
- `--log` 記的是叫的人給的名字，每次起來時對當下的根基解析（見支線 [log.md](log.md) 的「exec --log」），所以改名之後照樣寫進新本體裡的那個檔。

不改的情況，都是返回碼非 0，stdout 用英文說明，什麼都不改：

- `running` 的：說明要先停（`kill` 或 `sleep`）。在跑的 proc 手上的 `AOS_PROC_SELF`、開著的 `.sock`、它底下 proc 的 `AOS_KERNEL` 都是舊路徑，kernel 不替它換。
- 同一隻 proc 一次只做一件事：對它的 `exec`、`start`、`wake`、`kill`、`sleep` 還沒回完時，`rename` 照 `running` 算。
- 舊本體底下還有活著的：它自己沒收乾淨（主線「kernel 停時與再起時」細項的「舊的還活著」），或它當 kernel 時起的 proc 還活著（主線「kernel 自己沒來得及收就死了」，例如它被 `kill -9`）。怎麼確認是實作。
- `<新名字>` 不合規矩（規矩同支線 [exec.md](exec.md) 的「exec --name」）。
- 已經有同名的 proc，或 `X/kernel/procs/<新名字>` 已經在；新舊同名也算。
- 沒有 `<proc id>` 這隻。

add 進來的 proc：不管它在不在跑，都可以改。它的起停不歸 kernel 管。

要嘛改成，要嘛完全沒改：

- 中途失敗，名單與本體都照原樣。
- 做到一半 kernel 死了，再起時把沒做完的補完或退回；怎麼做是實作。不會兩個名字都在，也不會都不在。
- 名單存檔關掉時（見支線 [registry.md](registry.md)）：沒有補完或退回這回事。kernel 再起後本來就不認得它，碟上是哪個名字就是哪個。

只有這個呼叫算改名：直接搬 `X/kernel/procs/` 底下的夾（例如用 `aos mv`），名單不會跟著，不要這樣做。

kernel 只管自己這一層：

- 別處記著舊路徑的（掛載、筆記、別的 proc 設定裡寫的這隻的路徑），與本體裡記著自己路徑的檔，都不歸 kernel 改，歸各領域自己。
- 最上層的 kernel（沒有人起它的）沒有上一層可以叫 `rename`，不在這條裡。
