這份是 kernel 規範的實作檔：exec 等多久、它取的 proc id、標準的 kernel 怎麼收掉 proc、怎麼看舊的行程還活著、一個根基只有一個 kernel、讀不懂的名冊、起來時丟掉哪些繼承來的環境變數。

# kernel：實作

← [kernel](readme.md)

這個檔裡的規範都不要求：別的 kernel 可以選別的訊號、數字、查法。

## exec

kernel 回之前最多等 0.8 秒讓 `P/.sock` 出現，回覆才在一秒內送出。

## exec --name

沒給 `--name` 時，proc id 是 target 的檔名，英文字母、數字、`_`、`-`、`.` 以外的字換成 `_`。被佔了就加 `-2`、`-3`、…。

## kill 先讓它自己停

- kernel 對那隻 proc 的行程組送 SIGTERM，最多等 5 秒，再送 SIGKILL。
- 本體裡有 `kernel/` 夾（不是連結）的，算它本身也是 kernel，給 20 秒。

## kernel 停時與再起時

名冊給每隻跑著的 proc 記一個 `pid`。那個 pid 還活著、而且它的環境變數 `AOS_PROC_SELF` 是這個根基，或 `P/.sock` 還收得到連線，就算舊的行程還活著。kernel 從不殺它。

## 一個根基只有一個 kernel

- kernel（最上層的、exec 起的、帶 kernel 的 agent）一起來先用 `flock` 鎖 `K/kernel/pid`、把自己的 pid 寫進去，才讀名冊。它起的 proc 拿不到這把鎖。
- 被別的行程佔著，就再試 2 秒，還不行就退 3，印 `error: kernel: K is served by another kernel already …`。`aos-boot` 認這個返回碼。
- 這個檔永遠不刪；正常結束時清空。

## 讀不懂的名冊

名冊不是 JSON、不是物件，或某一隻少了 `kind`、`target`、`cwd`、`status`、型別不對：kernel 印一行 `error:`、退 1，檔照原樣留著。這一行與鎖的那一行都在輸出接到 log 或 `/dev/null` 之前印，起它的人看得到。

## 繼承來的環境變數丟掉

kernel 一起來就把繼承來的 `AOS_AGENT_SELF`、`AOS_PROC_SELF`、`AOS_HOOK_EVENT`、`AOS_KERNEL` 拿掉；它起的 target 只拿到它自己設的 `AOS_PROC_SELF` 與 `AOS_KERNEL`。
