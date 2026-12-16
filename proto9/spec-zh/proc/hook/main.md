這份是 hook 介面的主線：hook 是什麼、哪個領域採用、事件，怎麼掛上、拿掉、列出，只通知的與擋得下的，叫不起來時怎樣。

# hook：主線

← [hook](readme.md)

請求、根基、返回碼、「之後要跑的程式」「叫不起來與跑了失敗」見 aos規範/base/req；exec 見 aos規範/base 的「exec」。下面把掛 hook 的那一隻的根基寫成 R，掛在的領域名寫成 D：`R D hook …`。

## hook 與事件

### hook 是什麼

hook：某件事發生時，去跑一支程式（見 aos規範/base 的「exec」），事件內容 JSON 走 stdin。

叫 hook 時 env 多一個 `AOS_HOOK_EVENT`，值是這次的事件名。一支 hook 掛在好幾個事件上也分得出來。

hook 照這份的約定叫，是 aos規範/base 的「不帶字叫的」那種：只帶替它記下的參數跑（多半沒有），不收 `<領域> <動作>` 這種字。

### 哪個領域採用

哪個領域採用 hook 介面，就在自己的規範裡寫：掛在哪個領域名底下、有哪些事件、事件 JSON、被擋之後怎樣。

有 hook 的一級都用 `hook` 這個字，意思是這一級發生某件事時去跑的程式；照 aos規範/base 的「共用的動作字」，不另取別的字。

### 事件

事件是一個 id：只有英文、數字、底線、`-`，沒有空白。必須明確指定，沒有預設。

## 掛上、拿掉、列出

### 掛上：add

```
R D hook <事件> add [-b|--blockable] [-t|--timeout S] [--] <target> [argv...]
```

- 名字取自 target 的檔名。同一個事件裡撞名就失敗；要換名用 `--name N`。
- 記的是路徑，不複製。
- `<target> [argv...]` 是要跑的程式與每次都帶上的參數，照 aos規範/base/req 的「之後要跑的程式」寫。要帶 argv，就在 target 前面寫 `--`。

### 拿掉：rm

```
R D hook <事件> rm <名字>
```

### 列出一個事件的 hook

```
R D hook <事件> ls
```

一行一個：名字 TAB `blockable` 或 `notify` TAB target。帶了 argv 的，target 那一欄是整串字（target 與 argv）。

### 列出有哪些事件

```
R D hook ls
```

只列出有哪些事件，以及各事件底下有幾個：事件 TAB 個數。

`ls -a` 或 `ls --all` 列出全部：事件 TAB 名字 TAB `blockable` 或 `notify` TAB target。

所以事件不能叫 `ls`。也不能叫 `help`（見 aos規範/base 的「help」）。

## 只通知與擋下

### 只通知的

不加 `-b`（`--blockable`）：只通知。不看它回什麼，R 也不等它做完。

### 擋得下的

加 `-b`（`--blockable`）：等它跑完。

- 返回碼非 0，就不做那件事。hook 自己當掉或逾時也算擋。
- 只能掛在 `before_` 開頭的事件上。
- 逾時有預設，用 `-t S`（`--timeout S`）改。

### 同一個事件上好幾支擋得下的

照 `ls` 的順序一支接一支。任何一支擋下就停，後面的不跑。

### 被擋下時的理由

被擋下時，hook 的 stdout 當理由。

### hook 叫不起來

hook 指的那支程式不見了，或跑不起來：放行，不算擋。

- 叫不起來＝根本沒跑起來，照 aos規範/base/req 的「叫不起來與跑了失敗」。
- 跑起來了、沒好好結束（當掉、被訊號收掉、逾時），或跑完回非 0：照「擋得下的」算擋。
- 叫不起來時，R 往自己的 stderr 印一行英文警告。
