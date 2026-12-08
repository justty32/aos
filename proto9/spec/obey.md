obey 的條文（12-05）：被 kernel 管的那隻願意配合 kernel 到什麼程度，怎麼寫、kernel 怎麼照做。12-08 起現行規範在 [aos/](aos/README.md)，本檔是 12-01～12-06 的版本：obey 沒有搬進 [aos/kernel.md](aos/kernel.md)，kernel 的 kill 以那份為準；本檔不算現行。

# obey

**地位**：使用者 12-05 第 62～69 段原話（[介面表示規範-1205](../../proto8/thinking/2026-12/05/介面表示規範-1205.md)）定的，收在這一處。每條標「定・12-05 第 N 段」。實作在 [`py/aos-kernel`](../py/aos-kernel)（不帶狀態的那半在 [`py/aos_kernel_lib.py`](../py/aos_kernel_lib.py)），測試在 [`py/tests/run.sh`](../py/tests/run.sh) 第 6 節。

## 是什麼

1. obey＝「我願意多大程度配合 kernel 的管理」，是一組開關。（定・12-05 第 63 段）

| 字 | 意思 |
|---|---|
| `stop` | 可以請它自己停。第一版 kernel 收下這個字、不做事。（定・第 63、66 段） |
| `kill` | 可以殺它本身：`procs_ctl kill 名`。（定・第 63 段） |
| `tree` | 連它起的一起殺；包含 `kill`。（定・第 63 段；含 `kill` 定・第 69 段） |
| `none` | 一個都不勾：只列在名冊上，kill 它被拒絕。（定・第 65、69 段） |

2. obey 只管「別人叫 kernel 去動它」（`procs_ctl kill`）。kernel 自己結束時照舊：自己起的全收、add 進來的不動，不看 obey。（定・第 69 段）
3. kernel 只記在自己的記憶裡，不另外擺檔；kernel 重起，名冊本來就清空。（定・第 65 段）

## 怎麼寫

1. **add 進來的**：接在指令後面，`procs_ctl add 名 路徑 [字…]`，例 `procs_ctl add alice /x/alice kill tree`。（定・第 65 段）
   - 沒寫＝只有 `kill`。（定・第 63、65 段）
2. **kernel 自己起的**：寫在目標前面，`K/exec --obey=字,字 目標 參數…`，例 `K/exec --obey=kill sleep 60`；`--obey=none` 是全不勾。（定・第 66、69 段）
   - 沒寫＝三樣全開（照 12-04 第 21 段「整棵跟著死」）。（定・第 68 段）
   - 自己起的不勾 `tree` 沒有差別：它一結束，kernel 本來就收掉它留下的。字收下、不報錯。（定・第 69 段）
3. 不認得的字回 2、不收（例 `kil`）。（定・第 69 段）
   - 例外：`K/exec --obey=` 帶了不認得的字回 **125**（kernel 這邊出錯），不回 2；被起的程式自己也可能回 2，呼叫者才分得出來。`procs_ctl add` 打錯照舊回 2。（定・使用者 12-05「都按照推薦」）
   - `K/exec --obey=tree=…` 也算不認得（自己起的不收 `tree=`），回 125。（【擬】・fixes-1205 線照同一個理由推的，使用者沒單獨說）

## `tree` 怎麼殺

1. add 進來的是 **kernel**：kill 時先請它把名冊上的全 kill，再殺它本身。（定・第 66 段）
   - 怎麼認：add 時看一次它的夾有 `procs/` 與能跑的 `procs_ctl`。（定・第 69 段）
   - 請它清名冊最多等 5 秒；時間到、或名冊上有不肯被 kill 的，照樣殺它本身、回 0，沒清掉的不管。（定・第 69 段）
2. 不是 kernel 的：add 時要交出 cgroup，寫成 `tree=/sys/fs/cgroup/…`；kill 時殺整個圈。（定・第 66、69 段）
   - kernel 收之前查三件：那隻真的在這個圈裡、kernel 殺得動這個圈、kernel 自己不在這個圈裡。（定・第 69 段）
3. 勾了 `tree` 交不出來（不是 kernel 又沒給圈，或圈沒過那三件）：整個 add 拒絕，回 1 說原因。（定・第 69 段）

## 退出碼

| 情形 | 碼 |
|---|---|
| kill 一隻沒勾 `kill` 的 | 1，stderr 一行 `kill alice: refused, it does not obey kill`（定・第 69 段） |
| add 勾 `tree` 交不出來 | 1，說原因（定・第 69 段） |
| `procs_ctl add` 的 obey 有不認得的字 | 2（定・第 69 段） |
| `K/exec --obey=` 有不認得的字 | 125，stderr 一行 `exec: refused, unknown obey word in '--obey=kil' (known: stop kill tree none)`，什麼都沒起（定・使用者 12-05「都按照推薦」） |
| kernel 沒有可寫的 cgroup，kill 它自己起的 | 1，stderr 一行 `kill sleep: refused, no writable cgroup v2 here, so this kernel cannot fence what it starts`；add 進來的照上面「`tree` 怎麼殺」與 `kill` 去殺，不受影響（定・使用者 12-05「都按照推薦」） |
