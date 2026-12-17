這夾是 12-17 的規劃：公司那台的 Windows 本機怎麼有自己的根（root）、位址怎麼從根算起、怎麼接上港口那一套；只是計畫，程式、規範、活樹、Windows 上的東西都沒動，七題待裁。

# win-root-1217：Windows 的根

← [12-17](../README.md)

依據：使用者 12-17（公司）「然後讓fable去規劃windows的root」；之前他說的「跨機的位址，我們就假設每台機器都有一個root，一律從root開始算起，然後走mnt normal。WSL和windows算兩台。」「WSL與windows這塊，windows這塊要放C:/code/aos/peer」「網頁這件事還沒影，所以先走這塊」。接著 [link-sandbox-1217](../link-sandbox-1217/README.md)（港口、門牌、位址都在那邊定的）。

**狀態：計畫，七題待裁（[07](07-待裁.md)）。** 查的時候對 Windows 只有讀（`/mnt/c` 的 `ls`、`cat`），沒在 Windows 上跑任何東西。

## 結論

1. **Windows 現在沒有根。** 裝了能跑的 kernel 與 proc（12-16 試過），但沒有一隻開著；`C:\code\aos` 也還沒有。Windows 上的三個 agent（Claude Code、Codex、Claude Desktop）不是 aos 的 proc，只有信箱。
2. **建議「根」先是位置加一張名單，kernel 等有東西要它跑時才開**（待裁第 1 題）。他要的兩件事——位址從根算起、信走得通——不需要 kernel 在跑；Windows 的信箱是檔案，沒程式開著也收得到信。
3. **建議根放 `C:/code/aos/run/root`**（待裁第 2 題），跟他定的 `C:/code/aos/peer` 同一處。開之前先看那個夾的權限。
4. **位址換成從根算起**：

   | 誰寫誰 | 現在 | 之後 |
   |---|---|---|
   | WSL 寫 Windows 的 `desktop` | `/mnt/c/Users/WG-Guanyu/aosmail/desktop` | `~/aos/peer/comp-win/root/desktop` |
   | Windows 寫 WSL 的 main | `/home/guanyu/aos/run/root/kernel/procs/…` | `C:/code/aos/peer/comp-wsl/root/repo-aos/main` |

5. **接上港口的方式跟別台不一樣**：WSL 與 Windows 是同一顆磁碟，所以不用 repo、不用貨櫃、不用船期。留下來的是位址的寫法與門牌。一支跑在 WSL 的程式兩個方向都搬，照舊 5 秒一趟。
6. **第 5 題選甲的話，aos 自己的程式一行都不用改。** 要改的在另一個 repo（`~/repo/aos-comp-wsl` 的 win-mail 兩支）；那個 repo 歸 aos-comp-wsl 那一隻 agent 管，寄信給 aos-comp-wsl 那一隻，由它改、它測。
7. **搬得過去的只有下面那一層。** 請求與 kernel 已經在 Windows 上跑、有測試；agent 本體沒試過；eca 搬不過去（靠 tmux）。所以 Windows 的根底下，短期內不會有 aos 自己的 agent。

```
 現在                                  第 2 階段之後
 WSL ──/mnt/c/…/aosmail/desktop──▶     WSL ──~/aos/peer/comp-win/root/desktop──▶ 門牌 ─┐
 Win ──/home/…/kernel/procs/…───▶      Win ──C:/code/aos/peer/comp-wsl/root/…──▶ 門牌 ─┤
        （對方磁碟上的真路徑）                    （機器名加從根算起的路徑）   搬運程式 ◀┘
```

## 先後

| 階段 | 做什麼 | 等什麼 |
|---|---|---|
| 1 定位置 | 看權限、建兩個夾、寫名單 | 他回第 1、2 題；在 `C:\code` 建夾要他說一句 |
| 2 信照新位址走 | 兩邊擺門牌，改 win-mail 兩支 | 第 3、4、5 題；不用等港口那支程式做完 |
| 3 根的 kernel 開起來 | win-kernel 換到 aos 新版、開在根的夾 | 有東西要它跑（看得到的第一樣是點子第 13 條） |
| 4、5 | Windows 叫 WSL、Windows 上原生的 agent | 只列出來，不在這份計畫裡 |

## 最要緊的三題

- 第 1 題：根指什麼（真的 kernel 現在就開，還是先定位置）。
- 第 2 題：根放哪。
- 第 4 題：`~/aos/peer/comp-win` 這個港口是不是 eca。這是唯一跟他說過的話（「本身就是一個eca」）不一樣的建議，理由是這一段 5 秒一趟、沒有船期。

## 要小心的（[06](06-風險.md)）

- `C:\code\aos` 不在使用者資料夾底下，別的 Windows 帳號可能讀得到；裡面有 kernel 的密碼與寄得進整棵樹的門牌。
- Windows 來的信寄件人是 agent，不算他的授權；而且冒名擋不了。
- Windows 這邊靠 aos 內部的程式，aos 一換版可能就斷（12-17 發生過一次）；win-kernel 釘在轉正前的舊版。

## 各檔

| 檔 | 內容 |
|---|---|
| [01-現況](01-現況.md) | Windows 上現在裝了什麼、試過什麼、沒有什麼、現在的位址 |
| [02-根是什麼](02-根是什麼.md) | 他說過的話、根的三種意思、放哪、底下有誰、位址怎麼寫、請求怎麼走 |
| [03-接上港口](03-接上港口.md) | 兩邊擺什麼、信怎麼過去、誰搬、多久一趟、授權、家機寄不寄得到 |
| [04-搬得過去的](04-搬得過去的.md) | proto9 哪些能用哪些不能、五個階段、根怎麼起 |
| [05-步驟與驗法](05-步驟與驗法.md) | 十三步、誰做、哪幾步要他說；十九條驗法 |
| [06-風險](06-風險.md) | 二十一條：權限、靠 aos 內部、kernel 的脾氣、檔名與路徑、位址 |
| [07-待裁](07-待裁.md) | 七題、名字、窗口定的、上線前要他說的、沒排的 |

## 沒做的

沒寫程式，沒改規範，沒動活樹，沒動 `~/repo/aos-comp-wsl`，沒在 Windows 上建夾或跑東西。`C:\code` 的權限沒查（查要跑一支 Windows 的程式，留給施工的第一步）。
