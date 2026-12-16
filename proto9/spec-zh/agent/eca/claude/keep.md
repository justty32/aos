這份是擴充 claude 的支線「留在 aos 的」：agent 之間的信、目標、定時照舊用 aos 的，與 Claude Code 自己的 session 傳訊、subagent、agent team、目標、排程在 eca 上怎麼算；細項在檔尾。

# claude：留在 aos 的

← [claude](readme.md)

「起別的 proc」、llm 的上限、一輪見 aos規範/agent；信見 aos規範/agent/mail；goal 見 aos規範/agent/goal；timer 見 aos規範/agent/timer；kernel 的 `ls` 見 aos規範/proc/kernel。CLI 轉接、畫面、「不管的三樣」「eca 被停」見 aos規範/agent/eca；收件口、「每一則寫明寄件人」「投到了」見 aos規範/agent/eca/eca-a2a。起 CLI、畫面外那一輪、「agent 之間照舊走 aos」見主線。下面的 X 是一隻帶了 claude 的 eca 的根基。

session 傳訊：Claude Code 讓同一個使用者開著的幾個 session 互相傳話的功能。

## 信照舊走 aos 的信

agent 之間的信照 aos規範/agent/mail。session 傳訊不是信：對方要正開著；沒有 status、沒有回的是哪一封；不進信箱，收的那邊不留紀錄；別種 CLI 的 agent 收不到。

CLI 自己用 session 傳訊去找別的 session：這份不管，aos 看不到，也不保證送到。要另一隻 agent 收到，寄信。

傳到別台機器的 session 會經過 Anthropic 的伺服器；aos 的信不出這台機器。

## 收件口只給 eca-a2a 用

eca-a2a 的收件口，在 Claude Code 上就是 session 傳訊收話的那個口。

- 帶了 eca-a2a 的畫面：轉接把它設成收。
- 畫面外那一輪，與沒帶 eca-a2a 的畫面：轉接把它設成拒收。那一輪只答 agent 交給它的話。
- 這個口只認同一個作業系統使用者，不認是誰投的：別的 session 也投得進開著的畫面。寄件人的名字不是身分證明（見 eca-a2a 的「每一則寫明寄件人」）。
- CLI 對投進來的話有自己的限制：短時間內一模一樣的當成重複丟掉、一下子太多的拒收、太長的拒收。被丟掉、拒收的，照 eca-a2a 的「投到了」等 T 秒，到了就是投不進去。

## subagent 與 agent team 不是 agent

CLI 在一輪裡自己起的 subagent、agent team 的隊員、背景 session，算 CLI 自己的工具（見 aos規範/agent/eca 的「不管的三樣」）。

- 它們不是 aos 的 agent：沒有根基、沒有信箱，kernel 的 `ls` 看不到。
- 它們用的量算在這一輪。
- 這一輪被殺掉、eca 被停時，它們應該跟著結束；另開了行程的收不收得乾淨見細項。

要一隻 aos 的 agent，照 aos規範/agent 的「起別的 proc」請 kernel 起。

## 目標照舊用 aos 的 goal

`X agent goal` 照 aos規範/agent/goal，不改成 CLI 自己的目標。

- CLI 自己的目標（`X agent say /goal …`，或人在畫面上打）是 CLI 的事：整個跑在一輪裡，agent 只看到一次很久的問模型，`X agent goal` 看不到它，到了 llm 的上限照樣被殺。
- 同一個目標不要兩邊都設：CLI 那邊跑完一輪，agent 的 goal 又催一次。沒有人檢查。

## 定時照舊用 aos 的 timer

定時做事照 aos規範/agent/timer。CLI 自己的排程只在那一支 CLI 開著、閒著時才到點：

- 畫面外那一輪：轉接把 CLI 的排程關掉。那一輪一答完 CLI 就結束，排了也不會到點。
- 畫面開著時不關，這份不管。到點起的那一輪是 CLI 自己的，不算 agent 的一輪，同人在畫面上打的。畫面關了就不再到點，沒有錯過了補不補。
- 廠商雲端上的定時跑在別的機器，不屬這隻 agent。

## 細項

### 收件口只給 eca-a2a 用

做法：轉接交的設定裡 `"crossSessionInbound"`，收是 `"accept"`，拒收是 `"refuse"`。

### subagent 與 agent team 不是 agent

agent team 的隊員可以各開一個 tmux 窗格，那是另一台 tmux 伺服器，eca 關畫面時收不到它。轉接起 CLI 時把隊員設成跑在同一個行程裡（`"teammateMode": "in-process"`）。

### 定時照舊用 aos 的 timer

關掉的做法：畫面外那一輪的 env 帶 `CLAUDE_CODE_DISABLE_CRON=1`。
