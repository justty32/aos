這份是 llm kernel 的細項：主線幾條的邊角；每一節的標題就是主線那一條的標題。

# kernel：細項

← [kernel](readme.md)

L 是 llm kernel 的根基。

## llm status

被 SIGKILL 之類收掉而留下的舊 `L/llm/status` 不管：`L/state` 不在，就別信 `L/llm/status`。

## 模型名單

- 名單放在檔裡時，裡面寫的相對路徑照那個檔所在的夾算。
- 名字背後接另一個 llm 時，那支程式與帶的參數照 aos規範/base/req 的「之後要跑的程式」寫；寫在名單檔裡的照那裡的「寫在檔裡的」，會換的字不接那個夾。
- 登記的東西不合本規範的（例如金鑰檔的權限、preset 的名字），那一項不登記，L 的 log 記一行；L 照樣起來。

## llm call 問一次模型

叫的人那邊的 llm 要登記成一支程式時，登記這支發請求的程式：

```
$AOS_HOME/bin/aos req /abs/L llm call <preset> [--from <自己的名字>]
```

不用 preset 就是：

```
$AOS_HOME/bin/aos req /abs/L llm call --model <名字> [旗標...]
```

## llm call 的旗標

那個模型收不收某個旗標，照 preset 與後面的旗標合起來之後看。

## llm call 的 --from

- 名字不含空白與 TAB，最多 256 字。可以是一個詞，也可以是叫的人的根基。
- 登記成程式時沒有人替叫的人補 `--from`：要帶就寫在登記的那行。

## llm call 的返回碼

1 的原因：後面失敗、上游說太快了、L 正在停。

2 的原因：

- argv 不認得。
- preset 或模型不在名單裡。
- preset 與 `--model` 都沒給。
- 旗標不認得，或那個模型不收。
- history 帶圖，而那個模型沒登記收圖。
- stdin 不是 JSON 物件。

## 非 0 時的 stdout

L 自己的原因，例如：

```
llm kernel /home/u/.aos/k/kernel/procs/2: unknown preset "x"; presets: fast, strong
```
