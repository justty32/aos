這份是 attention 規範的 as-attention 支線：哪個節點帶 attention、東西在哪、信和當面問的對話輪怎麼轉進來、其他 agent 怎麼找到使用者節點、兩個工具，以及停了再起。

# attention：as-attention

← [attention](readme.md)

`ext`、清單、「當場拿掉：rm」、「清單是登記」：見 aos規範/base/ext。「X 這一級能帶上、拿掉的」：見 aos規範/agent。通知 hook、`new_mail`、`parked`：見 aos規範/agent 的「hook」和 aos規範/agent/mail。擱著：見 aos規範/agent 的「park」。工具：見 aos規範/agent。有哪些呼叫：見 [main.md](main.md) 和 [main-user.md](main-user.md)。下文的 X 是帶 attention 的 agent 的根基。

## 哪個節點帶

attention 在 X 這一級帶上：用 `X ext add attention` 帶上、用 `X ext rm attention` 拿掉，也可以在原始碼夾最上層的清單裡列出。它是給使用者坐在後面的那一個節點用的，那個節點的 llm 就是使用者（人類 agent）。沒有人會檢查這點：用模型當 llm 的 agent 也可以帶，這樣它就會把東西排進佇列，給讀這個佇列的人看。

只跑一次的 agent 不能帶（它們沒有根基）。

## 東西在哪

- 請求：在 X，第一個字是 `attention`；在 `X/attention/.sock`，同樣的呼叫不用帶第一個字。只有帶著 attention 時，這兩種叫法才有。`X/attention` 是 X 的 attention 面向夾（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）；沒有 `X/attention/.exec`。
- `X/attention/`：attention 自己的夾，裡面有項目、帳本，以及節點自己的標準和上限表（如果有的話，見標準支線）。拿掉 attention 時，夾會留下；再帶上時會重新讀這個夾。
- `X/user-state.json` 是節點的，不是 attention 的（見 main-user 的「user-state」）。

## 信會轉進來

帶著 attention 時，`new_mail` 上會掛一個通知 hook `mail_to_user`。每封進到 X 信箱的信都會變成一個項目，所以信不會繞過佇列：

信的標題字是 `"title"` 的第一個字（用空白切開），如果字尾有 `:`，就去掉一個：`NEEDS-USER: merge?` 的標題字是 `NEEDS-USER`。信沒有狀態；寄信的人就照這個慣例用標題字來代替。

| 信的標題字 | 會變成 |
|---|---|
| `NEEDS-USER`、`BLOCKED` | 一個請求，種類是 `open` |
| `REQUEST` | 一個請求，種類是 `do` |
| 其他 | 一則通知 |

- 信本身不會被改動、移走或標成已讀。項目會寫出信的編號，讓使用者能到信箱讀原信。
- 信一律不會被拒收：寄信的人沒有叫 attention，不能用返回碼 2 回覆。有不合標準的地方，就標在項目上。不是用使用者語言寫的信只會顯示一行（誰寄的、哪一封），絕不顯示內文。
- 這個項目跟用 `ask` 送來的項目一樣，算在寄信的人帳上。
- 回答項目就會回信，並把原信標成已讀（見 main-user 的「答案怎麼送回去」）。
- 帶上 attention 時，已經在信箱裡的信保持原樣：只有之後到的信才會轉進來。

## 當面問的會轉進來

帶著 attention 時，`parked` 上會掛一個通知 hook `talk_to_user`。有人直接跟使用者節點說話（`X agent ask`），而這一輪擱著等人來回答時，這一輪就會變成發話者送來的一個 `open` 請求。回答項目就會回答這一輪，讓它不再擱著；丟掉項目就會取消這一輪。這不會擋住任何事：發話者的呼叫照常進行。

如果照舊直接在人的桌上寫下答案，這一輪的項目也會以已回答結束。

## 拿掉的時候

`X ext rm attention` 會拿掉兩個 hook 和 `X/attention/.sock`，並結束所有還在等的 `listen`。從那時起，`X attention ...` 會回傳 2 並顯示 `unknown call`，信會像還沒有 attention 時一樣進信箱，當面問的對話輪也會照舊擱著。`X/attention/` 裡的東西都不會刪掉；`ext add` 會讓佇列回到原來的樣子。

## 怎麼找到 user 節點

其他 agent 透過 env 名稱 `AOS_USER_KERNEL` 找到使用者節點：它指的是整個使用者節點的根，不是擴充的根。呼叫寫成 `aos req "$AOS_USER_KERNEL" attention ask --from "$AOS_AGENT_SELF" ...`，絕不用固定路徑。

- 跟 `AOS_LLM_KERNEL` 一樣，這個名稱在 agent 啟動時交給它（`kernel exec --env AOS_USER_KERNEL=...`）。
- 如果 agent 啟動時沒拿到這個名稱，就照它所在那棵樹的手冊去找節點。

## 工具

沒有 shell 的 agent 用兩個工具：`user_ask` 和 `user_notify`。參數是 `ask` 和 `notify` 的旗標（`kind`、`level`、`by`、`topic`、`replace`），還有 `item`（項目）和 `check`（只判定）。工具用 `AOS_USER_KERNEL` 找使用者節點；沒有這個名稱時，就找 agent 上方最近的 `kernel/procs/user`。`--from` 一律是 agent 自己。

呼叫印出什麼，工具就印出什麼。返回碼也跟呼叫一樣，只有一個例外：`ask` 回傳 3（已收下）時，工具回傳 0，因為只要工具回傳的不是 0，agent 就會告訴模型工具失敗了。所以 `user_ask` 回傳 0 只表示已收下，不是已回答：答案之後會以信送來。其他返回碼都原樣傳回，表示工具失敗，印出的內容也不變。

## 停了再起

attention 知道的事都放在 `X/attention/` 裡，有變動就寫進去。節點停了再起，不管是自己再起還是跟整棵樹一起再起，佇列、編號、顯示過哪些東西、是用哪種方式顯示的，以及帳本，都跟原來一樣；同一個項目不會出現兩次。如果停的時候中斷了 `listen`，就由原本叫的人再叫一次。

節點停著時，`X attention ...` 的回應跟其他停著的 proc 一樣（aos規範/base/req），信也照常在收信口等著；等節點再起時，信就會轉進來。
