這份是「`aos-mount --view <介面名>` 的名字從哪來」的施工計畫入口（第三版，照 spec-tidy-1215 交出的樹改）：`$AOS_HOME` 會多出什麼、結論、交審查裁的、新名字、要問的（只擬計畫，沒動規範、程式）。

# 介面定義來源（12-15）

← 2026-12-15（日索引那一列窗口加）｜線 iface-defs-1215｜spec-tidy-1215 三筆已交（`28a2eb863`、`e2474358e`、`cc1b3fe92`）

**12-15 後續**：06 審查過（other 裁 A、模組名 `aosiface.py`）；使用者選項框答「多裝一個小模組 (Recommended)」＝甲；照 06 必修改完計畫後施工，見 [07](07-施工紀錄.md)。下面「交審查裁的」「要問使用者的」兩節都已有答案，字留著當紀錄。

## `$AOS_HOME` 會多出什麼（窗口拿這節問使用者）

使用者 12-15：「AOS_HOME裡面不要塞太多東西，塞之前要給我確認。」跟現在（HEAD `cc1b3fe92` 裝出來的：頂層 `bin doc iface lib src tool`，351 檔）比：

| 做法 | `$AOS_HOME` 多出的路徑 | 代價 |
|---|---|---|
| **甲（推薦）：新開一個模組** | `lib/aos/aosiface.py`【擬】（約 50 行、2 KB），加上 install 本來就會替每個 `.py` 預先編好的 `lib/aos/__pycache__/aosiface.cpython-312.pyc`（約 3 KB；檔名裡的版本照那台的 python）。**共 2 個檔、約 5 KB，都在現有的 `lib/aos/` 裡**；不多夾、不多連結、`bin/` 不多指令、`iface/` 不多東西 | 沒有 |
| 乙：塞進現有的 `lib/aos/aosmt.py` | 0 | aosmt.py 是 `aos` 指令找 metatable 的，238 → 約 285 行；一支模組做兩件不相干的事，`aos` 指令那條線改它時要繞開 |
| 丙：全寫進 `aos-mount` | 0 | `aos-mount` 已 293 行，加完約 318，過 300 行的門檻；得把別段（掛載、等待）壓掉約 20 行，動到剛交的程式 |

其餘都是**改現有的檔，不是多裝**：`iface/other/home/README.md`（加第16條）、`iface/README.md`（版號表一格）、`lib/aos/aos-mount`、`lib/aos/README.md`。`AOS_IFACE_DEFS` 指的夾在 `$AOS_HOME` 外面、是使用者自己的，install 不碰。`$AOS_HOME/iface/` 本身是 spec-tidy 線裝的，他已選「可以，照這樣」，不是這條多的。

暫存區實測：在 HEAD 的抄本放一個 46 行的原型再裝一次，跟沒放的比，多出的正好是甲那兩個路徑（整棵多 4.6 KB）。

## 結論

1. **一個定義＝定義夾第一層的 `<名>/` 或 `<名>.md`**；`README`、`map` 不算名字，`other` 推薦也不算（交審查，見下）。只看第一層。詳 [01](01-定義與找法.md)。
2. **找法同第二版**：`AOS_IFACE_DEFS` 每一項先驗完（逗號分開；相對路徑退 2、空項跳過、不在的夾一行 warning），再依序找，最後 `$AOS_HOME/iface/`，先找到的算數。只在 `--view` 不是 `normal` 時找。詳 [01](01-定義與找法.md)。
3. **只當名單**：找不到退 2、什麼都不建；找到了，誰合照舊看節點 `meta.json` 的 `"ext"`、再看同名的夾（p9ft 不改）。`normal` 是保留字。詳 [02](02-view與清單.md)。
4. **裝好的 `$AOS_HOME/iface/` 收得到的名字正好六個：agent、eca、kernel、llm、wca、webchat。** tooldef、base、iface、req、hook、ext-common、proc、aos-cmd、home 都在 `other/` 底下，`--view` 只看第一層，所以 **`--view tooldef`、`--view base`、`--view iface` 這類現在退 2**（第二版說「掛出空的、印 warning」，不再對）。退 2 比掛空的對：沒有節點會合它們。repo 裡沒有人用這類 `--view`（grep 過，只有第二版自己的驗法，已改）。詳 [02](02-view與清單.md)。
5. **程式**：推薦甲（`proto9/aos/aosiface.py`【擬】，install 不改，隨 `proto9/aos` 整夾進 `lib/aos/`）；`aos-mount` 改完 ≤ 300 行。詳 [03](03-條文檔案先後.md)。
6. **條文**：安裝佈局（`proto9/iface/other/home/README.md`）加**第16條**，**0.5.0 → 0.6.0**；入口 `proto9/iface/README.md` 版號表那一格、`proto9/iface/other/home/map.md` 加一列。草稿在 [03](03-條文檔案先後.md)。
7. **會動的檔**：新增 2（`aosiface.py`、施工紀錄），修改 5（`aos-mount`、`proto9/aos/README.md`、安裝佈局、它的 `map.md`、入口版號表）；install、p9ft 不動。做法乙、丙少一個新檔，改的換成 `aosmt.py` 或只有 `aos-mount`。
8. **先後**（施工時）：spec-tidy、p9-wca-1215 的條文都已交，06 審查過、使用者答了甲，已照 [07](07-施工紀錄.md) 施工。公司這台活樹已由窗口重裝到 `fe11907a4`，有 `iface/`；這條的兩筆要等窗口排下一次換版才進活樹。

## 交審查裁的（不丟給使用者）

1. **`other` 怎麼算**（[02](02-view與清單.md)）：推薦 **A：`other` 跟 `README`、`map` 一樣列為不算的名字**，依據是安裝佈局第6條本身寫著「第一層一個節點介面一夾，其餘在 iface/other」——`other` 是第6條定的收納夾名，不是內容的名字。另一個選項 **B：看 `<名>/README.md` 前 15 行有沒有規範檔頭**（speccheck 第 1 筆認收納夾就用這個判法），不寫死名字，但要讀檔、多十來行、檔頭格式一改就跟著壞。第二版的「收、掛空的」列為 C、不推薦。
2. **模組名** `aosiface.py`【擬】（另一個選法 `aosdefs.py`，見 03）；乙、丙兩種做法不新增檔名。

## 新名字

| 名字 | 是什麼 | 來源 |
|---|---|---|
| `AOS_IFACE_DEFS` | 放介面定義的夾，逗號分開，排在預設前面 | ★ 他 12-15 早親口說、選項框定 |
| `$AOS_HOME/iface/` | 預設的那個夾 | ★ 他選的；spec-tidy 線已裝 |
| `proto9/aos/aosiface.py`（裝成 `lib/aos/aosiface.py`） | 找定義的模組（只在做法甲） | 【擬】照旁邊 `aosmt.py`、`aosreq.py` 的取法 |

錯誤訊息是英文句子、函式名他看不到，不算新名字。

## 要問使用者的

**只有最前面那節**（多 2 個檔要他點頭；照 user.md「往 `$AOS_HOME` 裡加東西」一定先問）。方向題沒有：`--view` 只收第一層的名字、tooldef 這類退 2，都是他定的樹（「只留iface/」、`other/` 收其餘）直接推出來的。

## 分檔

| 分檔 | 內容 |
|---|---|
| [01-定義與找法](01-定義與找法.md) | 一個定義長什麼樣、`AOS_IFACE_DEFS` 的讀法與邊緣、誰會用 |
| [02-view與清單](02-view與清單.md) | `--view` 拿定義做什麼、英文訊息、`normal`、六個名字與退 2 的名字、`other` 的三個做法 |
| [03-條文檔案先後](03-條文檔案先後.md) | 程式放哪（甲乙丙）、行數、第16條草稿、會動的檔、先後 |
| [04-驗法](04-驗法.md) | 暫存區逐項驗法、這次跑過的原型與實裝結果 |
| [05-審查](05-審查.md) | 第一版的審查 |
| [06-審查-第三版](06-審查-第三版.md) | 第三版的審查：可施工，四條必修（已照改）、九條建議，other 裁 A、模組名裁 aosiface |
| [07-施工紀錄](07-施工紀錄.md) | 三筆的 commit、驗的結果、裝出來多了什麼、建議沒做的與原因 |

第三版（12-15 上午，spec-tidy 交完後）：路徑照最終的樹（tooldef 在 `other/tooldef/`，入口 `proto9/iface/README.md`，安裝佈局 `proto9/iface/other/home/README.md`）；「不是節點介面的名字」只剩 `other`，改寫成三個做法交審查；tooldef、base、iface 等改成退 2；條文定為第16條、0.6.0；最前面加「`$AOS_HOME` 會多出什麼」；先後改成不再等 spec-tidy、改等審查與使用者那一答；驗法照新路徑重排，原型與實裝重跑。第二版與第一版的差別看 git 歷史。
