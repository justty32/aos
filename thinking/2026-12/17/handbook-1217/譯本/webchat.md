審閱用譯本，譯自 proto9/install/handbook/webchat.md（未 commit 的工作樹，12-17），不是正本、不裝。

Webchat：一個在瀏覽器裡登入好的網頁聊天頁，包成一個你可以送訊息的跑著的東西 W。你問的是 W；W 是完整路徑。程式一律用 `--from` 給自己一個名字。

# what

## webchat

一個網站加一個登入好的帳號，當成一個跑著的東西：`send` 等完整的回答再印出來。對話留在網頁上；W 不存文字。
Spec: `iface/webchat/readme.md`

## conversation

網頁上的一段對話，W 自己給它 id `s1`、`s2`…。每個呼叫者名字有一段目前的對話，`send` 預設用它。
Spec: `iface/webchat/main.md#/Conversation`

## keep-or-delete

W 打算怎麼處理一段對話：`current`、`kept`、`removing` 或 `rm-by-hand`。W 只刪它替有名字的呼叫者開的，和任何 `--throwaway` 的。
Spec: `iface/webchat/main-stage.md#/Keep-or-delete`

## optional

`rm`、`--model`、`--effort`、`models`、hook 和 `reload-page` 各網站不同；`features` 說這個 W 有哪些。
Spec: `iface/webchat/optional.md#/Optional items`

## files

`W/webchat/` 放讀得到的檔 `status`、`limit`，和 W 對它那些對話的紀錄。
Spec: `iface/webchat/main.md#/Where W accepts requests`

# req

## webchat send

- Send in your own current conversation:（在你自己目前的對話裡送）
  `echo 'the message' | aos req W webchat send --from me`
- Send once, in a conversation deleted after the answer:（送一次，回答後那段對話就刪）
  `echo 'the message' | aos req W webchat send --throwaway --from me`
- Start a new conversation and keep the old one:（開一段新對話，舊的留著）
  `echo 'the message' | aos req W webchat send --new --keep --from me`
- Go on in conversation s3, the id in JSON:（在對話 s3 接著說，id 用 JSON 回）
  `echo 'the message' | aos req W webchat send --session s3 -j --from me`

Mind: 退 3 表示送出了但沒回答完，不要原樣再送；6 表示對話滿了。`iface/webchat/main-send.md#/send's exit codes`
Spec: `iface/webchat/main-send.md#/send sends one message`
Spec: `iface/webchat/main-send.md#/Which conversation send uses`

## webchat ls

- See the conversations W knows:（看 W 知道哪些對話）
  `aos req W webchat ls`

Spec: `iface/webchat/main.md#/ls`

## webchat rm

- Delete conversation s3 from the page:（從網頁上刪掉對話 s3）
  `aos req W webchat rm s3`

Mind: `rm` 是選配的；W 刪不了的是 `rm-by-hand`，就到網頁上自己刪，再 `forget` 它。`iface/webchat/main-stage.md#/Who deletes`
Spec: `iface/webchat/main.md#/rm`

## webchat forget

- Let W forget conversation s3 and leave the page alone:（讓 W 忘掉對話 s3，網頁不動）
  `aos req W webchat forget s3`

Spec: `iface/webchat/main.md#/forget`

## webchat queue

- See the sends being sent and waiting:（看正在送和在排隊的）
  `aos req W webchat queue`

Spec: `iface/webchat/main-queue.md#/webchat queue`

## webchat limit

- See the most characters a message or a conversation may have:（看一則訊息或一段對話最多幾個字）
  `aos req W webchat limit`

Spec: `iface/webchat/main-queue.md#/limit`
Spec: `iface/webchat/main-queue.md#/Character total`

## webchat models

- See the models the page offers, if this W has `models`:（看網頁提供哪些模型，這個 W 有 `models` 的話）
  `aos req W webchat models`

Spec: `iface/webchat/optional.md#/models`

## webchat reload-page

- Reload a stuck page and wait for W to reconnect, if this W has it:（重新載入卡住的網頁，等 W 重連，這個 W 有的話）
  `aos req W webchat reload-page`

Spec: `iface/webchat/optional.md#/reload-page`

## webchat status

- See whether W is offline, idle, busy or stopping:（看 W 是離線、閒著、忙著還是正在停）
  `aos req W webchat status`
- See what this W has beyond the required:（看這個 W 在必備之外還有什麼）
  `aos req W webchat features`

Spec: `iface/webchat/main-queue.md#/webchat status`
Spec: `iface/webchat/optional.md#/features`

# works

## send

一次 `send` 怎麼走，照發生的順序：

1. 呼叫寫錯，或超過上限，退 2 拒絕，什麼都沒送。`iface/webchat/main-send.md#/Too long`
2. W 離線時不排隊，當場回 1 或 5。`iface/webchat/main-queue.md#/Queue`
3. 這次送在 W 的佇列裡等，先來先送，一段對話一次一則。`iface/webchat/main-send.md#/One message per conversation at a time`
4. 輪到時選對話：你自己的、指定的，或一段新的。`iface/webchat/main-send.md#/Which conversation send uses`
5. W 在網頁上打字送出，等到回答完整；`-t` 時間到就按停止。`iface/webchat/main-send.md#/send -t`
6. 回答以純文字回來。`iface/webchat/main-send.md#/The answer`
7. W 收拾這次送出後變舊的東西：被換掉的或 throwaway 的對話刪掉。`iface/webchat/main-send.md#/How a new conversation is tidied up`

## restart

W 停下再起來時會怎樣：

1. 正在送的拿到 3，還沒回答完的對話當成沒回答收拾掉。`iface/webchat/main-stage.md#/After W stops and starts again`
