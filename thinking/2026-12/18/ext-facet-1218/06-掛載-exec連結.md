這份細看他 12-18 的點子「跟 .sock 一樣，弄個 .exec 的 link」：連結該放哪、指到哪、`aos exec eca` 怎麼找到它、跟面向的宣告怎麼接、做不到什麼，以及掛載裡的撞名與排程。

# 06 掛載：.exec 連結

← [入口](README.md)｜上一份 [05-掛載](05-掛載.md)｜下一份 [07-邊緣狀況](07-邊緣狀況.md)

依據：使用者 12-18（公司）「也不用識別@real了，就跟.sock一樣，弄個.exec的link就好。這個方法...好啦我隨便想的」

M＝掛載裡的節點夾，T＝它的真夾。

## `.sock` 現在是怎麼通的

節點夾裡有一條藏著的連結 `M/.sock -> T/.sock`（`proto9/tool/p9ft/tree.py:144-152`）。`aos req M …` 照平常的找法找到 `M/.sock`，連過去就是真的那隻。`aos` 不知道自己在掛載裡。

## 照字面做：連結放在節點夾自己身上

`M/.exec` 要指到哪？三種都試想過：

| 指到哪 | 結果 |
|---|---|
| `T/.exec` | 真夾自己有 `.exec` 時是對的，照連就好。但今天的 agent 本體都沒有自己的 `.exec`（02），沒有東西可連 |
| 某個面向的，例如 `T/eca/.exec` | 不行。面向有好幾個，一條連結只能指一個。而且 M 自己一有 metatable，`aos exec M eca open -a` 就變成帶著全部的字跑 M：程式拿到的是 `eca open -a`、`AOS_OBJ` 是 M，eca-attach 會把 M 的上一層當成 X |
| 一支轉派的小程式（讀 `@real`，再 `aos exec T 字…`） | 字的寫法會通。但它還是在認 `@real`，只是從 `aos` 搬到小程式裡；而且 `aos exec eca open -a`（`eca` 是路徑）照樣找不到東西 |

所以只在節點夾放一條 `.exec` 不夠。原因是：真的 `.exec` 本來就不在 alt 身上，在 `alt/eca/` 裡。

## 放對地方：連結放在面向那一層

真的在哪，就照樣連到哪：

```
M/.sock      -> T/.sock          （現在就有）
M/eca/.exec  -> T/eca/.exec      （新的；M/eca 是只裝這條連結的小夾）
M/.exec      -> T/.exec          （真夾自己有 .exec 才有；今天都沒有）
```

12-18 在暫存夾仿了一個（普通的夾加這兩條連結，指到活樹的 alt；不是 FUSE），只跑 `aos which`，什麼都不執行：

| 站在仿的 M 打 | 結果 |
|---|---|
| `aos which exec . eca open -a` | `M/eca/.exec`，返回碼 0 |
| `aos which exec eca open -a` | `M/eca/.exec`，0 |
| `aos which exec ./eca open -a` | `M/eca/.exec`，0 |

`aos` 一行沒改。`aos exec eca …` 找得到，是因為 `eca` 是路徑 `M/eca`，那個小夾自己有 `.exec`；`aos exec . eca …` 找得到，是照平常「X 自己沒有、`X/<字>` 有」的轉法。`aos call . eca open -a` 也先找到附的程式，選得對。

跑起來之後（照程式讀的，沒對活樹實跑）：eca-attach 拿到 `AOS_OBJ`＝`M/eca`，把上一層 M 當 X（`eca-attach:18-25`），對 M 發 `eca open`；請求走 `M/.sock` 那條連結到真的 alt。它只拿 X 來發請求，不存路徑。

## 跟宣告怎麼接

p9ft 要知道替哪些名字長小夾。照這份的宣告：

- 真夾的清單 `"ext"` 列了 N（p9ft 已經在讀，`disk.py:121-123`），
- 而且 `T/N/.exec` 在。

兩個都成立才長。今天符合的只有 eca（agent、kernel、attention 沒有附的程式）。沒列在清單的（`rm` 之後留下的 `eca/`）不長：協議不在了，掛載就不替它開門。

小夾要不要出現在 `ls`：可以不列、但走得進去。p9ft 的規則夾（`have=agent`）已經是這樣（`tree.py:172-184`）。不列的話，掛載看起來跟現在一樣，照舊只有「底下多一隻」的。

## 做不到的

| 什麼 | 為什麼 | 現在有沒有人碰到 |
|---|---|---|
| 更裡面的程式，例如 `M/agent/mail` 的投遞程式 | 只連第一層面向的 `.exec`；投遞程式還要用 `X/agent/mail/door/`，掛載裡沒有 | 還沒聽說有人從掛載路徑叫它 |
| 程式拿到真路徑 | `AOS_OBJ` 是 `M/eca`。會把 X 存起來的程式就會存到掛載路徑，卸了指不到 | eca-attach 不存，沒事 |
| 子 proc 跟面向同名時叫到面向 | `M/eca` 這個名字先給子節點 | 沒有（見下一節） |
| p9ft 當掉時講清楚 | `aos` 不知道那是掛載，只會說找不到 | — |
| `mail send --to M`、`kernel add` 存真路徑 | 那是收件那隻自己換的事，跟這條連結無關 | short-addr 要它，照舊做 |

## 掛載裡的撞名

真的樹裡不會撞：面向在 `T/eca`，子 proc 在 `T/kernel/procs/eca`。掛載把子 proc 提到節點夾正下方，所以一隻節點帶著 kernel、底下又剛好有一隻叫 `eca` 的 proc 時，站在 M：

| 打的 | 丁 | 甲（exec-real） |
|---|---|---|
| `aos exec eca open -a` | 走到子節點 `eca`；它沒有東西可跑，126 | 同左（換成子 proc 的真夾，一樣 126） |
| `aos exec . eca open -a` | `M/eca` 是子節點，不是面向的小夾，126 | M 換成 T，走到 T 的 eca 面向，通 |

丁的話，這種節點的面向在掛載裡叫不到，要打 `@real/eca`。提案：不另外擋，p9ft 的 README 寫明（[08](08-待裁.md) 第 8 題）。12-18 看公司這台掛載的頂兩層，沒有叫 `agent`、`eca` 的子節點。

## 排程

- 選丁：p9ft 一條線，不用等 exec-real 與這份的規範；活樹要重裝、重掛一次才看得到，由窗口做。
- 選甲：exec-real 原本排在轉正十二批之後、跟 short-addr 同一條線；他今天卡的就是它，建議往前拉先做。
- 兩個都一樣：p9ft 的 README「在節點夾裡叫那隻 proc」那一節補上 `aos exec . eca open -a` 與 `aos exec eca open -a`。
