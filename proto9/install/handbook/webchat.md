Webchat: a web chat page, logged in in a browser, wrapped as a running thing W that you send messages to. You ask W; W is a full path. A program always gives itself a name with `--from`.

# what

## webchat

One site and one logged-in account as a running thing: `send` waits for the whole answer and prints it. The conversation stays on the page; W keeps no text.
Spec: `iface/webchat/readme.md`

## conversation

One conversation on the page, with W's own id `s1`, `s2`... Each caller name has one current conversation that `send` uses by default.
Spec: `iface/webchat/main.md#/Conversation`

## keep-or-delete

What W will do with a conversation: `current`, `kept`, `removing` or `rm-by-hand`. W deletes only what it opened for a named caller, and any `--throwaway` one.
Spec: `iface/webchat/main-stage.md#/Keep-or-delete`

## optional

`rm`, `--model`, `--effort`, `models`, hooks and `reload-page` differ by site; `features` says which this W has.
Spec: `iface/webchat/optional.md#/Optional items`

## files

`W/webchat/` holds the readable files `status` and `limit`, and W's records of its conversations.
Spec: `iface/webchat/main.md#/Where W accepts requests`

# req

## webchat send

- Send in your own current conversation:
  `echo 'the message' | aos req W webchat send --from me`
- Send once, in a conversation deleted after the answer:
  `echo 'the message' | aos req W webchat send --throwaway --from me`
- Start a new conversation and keep the old one:
  `echo 'the message' | aos req W webchat send --new --keep --from me`
- Go on in conversation s3, the id in JSON:
  `echo 'the message' | aos req W webchat send --session s3 -j --from me`

Mind: exit 7 means sent but not fully answered, so do not send it again as it is; 6 means the conversation is full. `iface/webchat/main-send.md#/send's exit codes`
Spec: `iface/webchat/main-send.md#/send sends one message`
Spec: `iface/webchat/main-send.md#/Which conversation send uses`

## webchat ls

- See the conversations W knows:
  `aos req W webchat ls`

Spec: `iface/webchat/main.md#/ls`

## webchat rm

- Delete conversation s3 from the page:
  `aos req W webchat rm s3`

Mind: `rm` is optional; one W cannot delete is `rm-by-hand`, so delete it on the page and then `forget` it. `iface/webchat/main-stage.md#/Who deletes`
Spec: `iface/webchat/main.md#/rm`

## webchat forget

- Let W forget conversation s3 and leave the page alone:
  `aos req W webchat forget s3`

Spec: `iface/webchat/main.md#/forget`

## webchat queue

- See the sends being sent and waiting:
  `aos req W webchat queue`

Spec: `iface/webchat/main-queue.md#/webchat queue`

## webchat limit

- See the most characters a message or a conversation may have:
  `aos req W webchat limit`

Spec: `iface/webchat/main-queue.md#/limit`
Spec: `iface/webchat/main-queue.md#/Character total`

## webchat models

- See the models the page offers, if this W has `models`:
  `aos req W webchat models`

Spec: `iface/webchat/optional.md#/models`

## webchat reload-page

- Reload a stuck page and wait for W to reconnect, if this W has it:
  `aos req W webchat reload-page`

Spec: `iface/webchat/optional.md#/reload-page`

## webchat status

- See whether W is offline, idle, busy or stopping:
  `aos req W webchat status`
- See what this W has beyond the required:
  `aos req W webchat features`

Spec: `iface/webchat/main-queue.md#/webchat status`
Spec: `iface/webchat/optional.md#/features`

# works

## send

How one `send` goes, in the order it happens:

1. A wrong call, or one over the limit, is refused with 2 and nothing is sent. `iface/webchat/main-send.md#/Too long`
2. While W is offline nothing is queued, and the answer is 1 or 5 at once. `iface/webchat/main-queue.md#/Queue`
3. The send waits in W's queue, first come first sent, one message per conversation at a time. `iface/webchat/main-send.md#/One message per conversation at a time`
4. At its turn the conversation is chosen: yours, the one given, or a new one. `iface/webchat/main-send.md#/Which conversation send uses`
5. W types it on the page and waits until the answer is complete, or presses stop when `-t` runs out. `iface/webchat/main-send.md#/send -t`
6. The answer comes back as plain text. `iface/webchat/main-send.md#/The answer`
7. W tidies up what this send made old: a replaced or throwaway conversation is deleted. `iface/webchat/main-send.md#/How a new conversation is tidied up`

## restart

What happens when W stops and starts again:

1. Sends that were running get 7, and conversations not yet answered are tidied up as unanswered. `iface/webchat/main-stage.md#/After W stops and starts again`
