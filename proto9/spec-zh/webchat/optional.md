這份是 webchat 介面的支線「必備與可有可無」：每隻 webchat proc 都有的、可有可無的，與 `features`、`models`、`reload-page`、自己加的子指令。

# webchat：必備與可有可無

← [webchat](readme.md)

`send` 與它的旗標、send 的返回碼、「取消」、`ls`、`rm`、`forget`、`queue`、`limit`、`webchat status`、去留、「W 自己刪的」、`rm-by-hand`、「排隊」、「W 起來之後收的 send 有上限」見主線；hook 見支線 [hook.md](hook.md)。

## 每隻 webchat proc 都有的

每隻 webchat proc 都要有：

- `send`，含 `--session`、`--new`、`--throwaway`、`--keep`、`-t`、`-j`、`--from`。
- `ls`、`forget`、`queue`、`limit`、`webchat status`。
- send 的返回碼、取消、去留。

## 可有可無的

這幾樣可有可無，因站而異：`rm`；`send` 的 `--model`、`--effort`；`models`；hook；`reload-page`。

- 沒有的，叫了回返回碼 2，stdout 用英文說明這隻 webchat proc 沒有這一樣。
- 沒有 `rm` 的 webchat proc 刪不了頁面上的東西：「W 自己刪的」該刪的那些直接記成 `rm-by-hand`。

## features

`features`：列出這隻 webchat proc 多做了哪幾樣，一行一樣：名字 TAB 一句英文說明。一樣都沒有就不印東西，返回碼 0。

- 上面列的可有可無項用這份定的名字：`rm`、`model`、`effort`、`models`、`hook`、`reload-page`。
- 自己另外加的（例如上傳檔、站上的某個工具）名字自己取，怎麼叫寫在那一句說明裡。名字只用英文小寫、數字、`-`。
- 看的人碰到不認得的名字可以不理。

## models

`models`：一行一個：名字 TAB 一句話。列的是頁面上現在選得到的模型。

## reload-page

`reload-page [-t <秒>]`：W 讓頁面重新載入，等到自己再接上頁面。W 放在頁面裡跑的東西換過之後、或頁面卡住時用。

- 它排在前面那些 send 後面輪，但不往頁面放任何東西：不算進 W 起來之後收的 send 的上限，也不問 hook。
- 返回碼 0：重新載入了、也再接上了。stdout 一行，說 W 現在是經什麼接上的，例如它的版本。
- 1：W 還沒接上頁面，或正在停。2：W 放在頁面裡的東西沒辦法重新載入它。5：頁面重新載入了，但 `-t` 之內 W 沒再接上；要人去看。
- `-t`：等再接上等多久。預設是實作。

## 自己加的子指令與旗標

webchat proc 自己加的子指令與旗標，這份不管。不要跟這份定的名字撞名。
