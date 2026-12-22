`aos-blueprint` 載入、建、拿掉、讀回時怎麼做：檢查、補缺的、拿掉的規則、原始碼夾、讀回的規則。

← [README](../README.md)

## 怎麼做的

- **載入**：藍圖本身看得出來的錯，`show`、`build`、`destroy` 都在載入時擋下、退 2：寫錯的參數（信、目標、鬧鐘寫錯，和 `goal` 又在 `ext_rm` 裡，都在叫的那一行）、`var()` 讀了沒給、`--var` 給了沒讀、`ref` 指不到或指到後面才起的、同一個 `src()` 名字寫了兩份不一樣的內容。
- **建**：先檢查（根的 kernel 在跑、target 與 cwd 在、`env` 的名字殼裡有、`--src` 寫得進去、有 `goal` 的那隻帶 `goal` 擴充、有信或目標的那隻 target 有 `agent/`、信的 `from` 是路徑就先問它 `agent status`），外面現成的原始碼夾連結沒斷，有一樣不對就一個呼叫都不發、一次列完。再做原始碼夾，再一層一層問 `kernel ls -j`：沒有就 `exec`，在跑就跳過，停著或睡著就停下、印叫醒那一行；名單沒有但夾在也停下。已經在的只報不一樣（`differs`），從不改、不刪（擴充只補從沒有過的；人拿掉的不加回），所以可以重跑。`ext_rm` 只在那一級的 `ext-deleted` 已有它時才算做過（預設帶著的不在 `ext`，不能拿「不在 `ext`」當拿掉了）。同名的那隻是 `kernel add` 進來的、或 target 跟藍圖寫的不一樣，就不是藍圖說的那一隻：只報，一個 `ext` 請求都不送給它，藍圖寫在它底下的 proc 也一隻都不建（`kernel add` 進來的指到別人的樹，往下建就是在別人的樹裡起 proc）；各報一行 `differs`，藍圖其他部分照常建。之後要起的某一隻用 `ref` 指到那底下沒建的，就停在那一隻、不起它（退 1）。
- **原始碼夾**：寫在旁邊的暫存夾，寫完才換進位置。指出 base 的相對連結改成絕對的；tool 或 hook 在安裝裡（`$AOS_HOME` 底下）就寫成讀 `AOS_HOME` 的小程式、不是連結，其他路徑照舊連結；`agent/llm` 開頭的相對路徑在 home 裡就寫成 `$AOS_HOME/…`。夾已經在就只比對、報哪裡不一樣；要換新的自己移走再跑。
- **讀回**：`kernel ls -j` 加各級 `meta.json` 的 `ext-added`、`ext-deleted`。只讀照原始碼重建的那隻會有的那幾級（上一級的 `ext` 現在列著、或是預設帶著而沒拿掉——原始碼夾的 llm 是 Claude Code 的 eca 的 `claude`——自己有 `meta.json`），一路往下到 `eca/claude`；`ext-deleted` 裡現在不在 `ext` 的都寫成 `ext_rm`（預設帶著的只記在那裡；建的時候 rm 一個沒帶的什麼都不做）；拿掉的那一級（例如 `ext rm eca` 之後的 `eca`，或原始碼夾的 llm 是別的 CLI、又沒列著的 `eca/claude`）夾還留在磁碟上，不讀。看的是原始碼夾的 llm、不是那隻現在的：建的時候每隻照原始碼起、llm 那行不帶過去，所以 `claude` 預設帶不帶，看原始碼夾 `agent/` 裡叫 llm 的那個檔（跟 agent 讀原始碼一樣：`llm` > `llm.json` > `llm.md` > `llm.txt` > 其他 `llm.*`）的第一行，是 `eca-llm claude …` 就帶；相對的程式從那個夾算；`$AOS_…` 字只把 `$AOS_HOME` 換成這份安裝，其他照寫的看（只看程式名）。照 id 排；`ref` 讀不回來（只寫 env 的名字）；起來後才改的（llm、工具、目標）不讀；`kernel add` 進來的寫成註解。 起來後改過 llm 那行的那隻，上面多一行註解說改過、怎麼看；不印那行（裡面可能有金鑰檔的路徑）。
- **等它答**：`build` 在對剛起的那隻送第一個請求前，有需要就每 0.1 秒問一次，最多 30 秒。target 有 `agent/`，而且接著要送 `ext`、目標、信，或要起底下的 proc，就問 `X agent status`；不符合這個條件，但接著有 `ext` 請求或要起底下的 proc，就問 `X ext ls`。要起底下的 proc 時，送完這隻自己的請求，還要等 `X kernel ls -j` 答了才起底下的。每次等 30 秒還不答就停下、退 1。以前寫「不用等」，12-21 在暫存樹實測：`kernel exec` 一回來就 `ext add`，退出 127（「takes no requests now」，`.sock` 還沒有）。施工時 blueprint-tree 有一次因為剛起的 kernel 還不答 `kernel ls -j`、底下的沒建而不過，所以也等它。
- **目標與信**：只在這一次 `build` 起那隻之後、它的 `ext` 之後各送一次：先 `agent goal set`（文字走 stdin），再每封信（`aos req <from> agent mail send --to <那隻> [--topic=T] -- <title>`，內文走 stdin；title 在 `--` 後，所以能以 `-` 開頭）。本來就在的那隻、或不是藍圖的那隻，一個都不送（送過的信不留痕，沒東西可比）。某個請求失敗：停下、退 1，stderr 把還沒送的列成 `not sent: <行>`；重跑不會補送（手動送，或 destroy 再 build）。
- **stdin 不繼承**：每個 `aos` 呼叫的 stdin 都是給定的文字（沒有就空的），不是跑工具那個殼的。
- **destroy**（只認藍圖列的，不動 `<root>`，不送目標與信）：
  - **是不是藍圖的**：同 id、`kind=exec`、同 target、cwd、`env` 名字，而且沒帶 `--log`、`--ns`；`kernel add` 進來的、其他不同的，印 `differs <x>: …`、留著，底下不看。名單沒有、夾在：`differs … a folder the kernel does not list`；兩邊都沒有：`not there <rm 那行>`。
  - **後序**：最後列的先拿，一層一層，holder 的子先於它自己；只往「在跑」的 holder 下去（停著或睡著的 kernel 答不了 `kernel ls -j`）。
  - **空才拿**：拿 `<x>` 之前最後一刻 `os.listdir(<x>/kernel/procs)` 必須空（使用者另加的 proc、連結、別的殘留都算）；不空：在跑的印 `differs <x>: holds a, b`，停著的印 `differs <x>: stopped with procs under it`，`<x>` 與它上面的 holder 都留著。空的（含沒有 `kernel/procs`）才 `kernel rm --kill <id>`，印 `done <那行>`。
  - **呼叫的人**：`AOS_PROC_SELF` 或 `AOS_AGENT_SELF` 在 `<x>` 底下（或就是它）：留著，`differs <x>: the caller runs under it`。
  - **src() 夾**：只在沒有任何 proc 被留下時處理；跟藍圖會寫的一模一樣才 `rm -r`（`done rm -r <夾>`），不在是 `not there rm -r <夾>`，被改過是 `differs <夾>`（連同哪些路徑）、留著。有 proc 留著就印一行 `differs <--src>: not looked at, a proc was kept`。
  - **退出碼**：0 列的都不在了；1 有東西留下、或某個請求失敗；2 用法、藍圖、檢查（`bin/aos`、根的 kernel 在跑、有 `src()` 就要 `--src`）不對，一個都沒做。再拿一次只印 `not there`、退 0。
  - **限度**：同 id、target、cwd、`env` 名字的手動 proc 分不出來，會被拿掉；`listdir` 到 `rm` 之間才起的 proc 會一起沒了。
- `--env` 的值經 argv 交給 `aos`，跑的當下 `ps` 看得到；藍圖檔與輸出都不放值。
