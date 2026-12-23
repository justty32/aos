把 eca-kernel、llm-local、llm-proxy、webchats-maigpt/webchat 收成 root/llms/{eca-kernel,api-local,api-proxy,webchat-maigpt} 的盤點、步驟、要改的檔、會掉的東西、怎麼退回（給 alt 照做）。

## 判斷

**可以分步做，不用先改程式；最好的時機是今天換版起來、還沒有人開 eca 畫面的時候。** 要等換版：`kernel exec --stopped` 舊安裝沒有（12-22 12:15 那份查過，0 處）。

- 查證方式：08:30～08:40 唯讀看活樹、規範、程式；活樹上 `repoint.py` 只乾跑過。
- 08:36 在暫存樹用假模型走過第 1、2、4、6 步、fsm-text 那段、api-proxy 的退回，再整棵停、起一次：都過，fsm 前後都答得到，帶空格與空字串的 llm 行照抄沒壞。
- 試的腳本是同夾的 `try.sh`、`try2.sh`（暫存樹已收）。
- **沒試的**：真的 claude 接回 CLI 對話、有畫面開著的時候、api-local、webchat、信箱（信箱在 `../peer-gather-1223/plan.md` 那邊試過）。
- `kernel rename` 只管同一個 kernel 裡的改名；搬到另一個 kernel，規範 proc/portable「Found again」寫明不保證。

## api-proxy 什麼時候停、停多久（給 ops 的）

- **第 4 步**，從 `kernel kill llm-proxy` 到 `kernel start api-proxy`，暫存樹上含改指一隻 fsm 共 0.2 秒；活樹實例較大（1.4 MB）、要改 10 隻，停 proc 最多可能等 5 秒，估 10 秒上下。用它的 fsm 要等改指跑完才通。
- **winhand 不受影響**：4000 埠是 litellm，跑在 systemd user 的 `llm-proxy-4000.service`（父行程是 systemd，環境裡沒有 `AOS_*`），不是 llm-proxy 這隻 proc 的子行程。停 proc 不會停它。flowscope-astra、sol1、sol2 也是直接打 4000，不受影響。
- 受影響：sol、sol2～sol9、astra（走 `llm call`），以及寄給 llm-proxy 的信。
- 這個 unit 名字帶 llm-proxy，歸 llm_proxy 那隻管，不跟著改。它是 transient、`Restart=no`；第 4 步前要等 llm-proxy 閒著，免得它正在重起 litellm。

## 四個各自怎麼搬

| 現在 | 變成 | 狀態留得住嗎 | 掉什麼 |
|---|---|---|---|
| eca-kernel | llms/eca-kernel | 抄 `limits.json`（claude 10、agy 3）與 `ledger/` | 誰拿著名額本來就不跨重起；舊 `log` 只在留底裡 |
| llm-local | llms/api-local | 整夾抄（`llm/conf.json`、`window.json`、帳本、epoch） | 停幾秒；用的只有 qwen4 |
| llm-proxy | llms/api-proxy | 整夾抄：信箱（編號到 61）、歷史、`eca/session.json`、`llm/`（`conf.json` 是連到 `~/repo/llm_proxy/aos/conf.json` 的連結，`cp -a` 會留） | 舊信箱位址失效；cwd 不變，CLI 對話應接得上 |
| webchats-maigpt/webchat | llms/webchat-maigpt | 抄 `webchat/`（`token`、`limit`、`sessions.json`） | 現在就是停的（12-22 09:34 起），沒有停機 |

瀏覽器不用改：腳本只認 `127.0.0.1:41319` 加 token，埠在原始碼夾的 conf.json，token 跟著抄。

## 步驟（公司活樹，由窗口跑）

前置：換版的檢查做完；沒有 eca 畫面開著（連 alt 自己）；跟 peer 那件不要同時做，先後都行（`repoint.py` 兩種位置都找得到）。每行成功才往下。

```sh
R=/home/guanyu/aos/run/root; H=/home/guanyu/aos/home; aos=$H/bin/aos; O=$R/kernel/procs; L=$O/llms; N=$L/kernel/procs
D=/home/guanyu/aos/scratch/llms-gather-1223
python3 $D/repoint.py                                   # 只印：08:33 是 26 隻（eca-kernel 15、llm-proxy 10、llm-local 1）
# 1 新 kernel
$aos req $R kernel exec --name llms $H/src/kernel
# 2 eca-kernel：新的先起，改指，舊的空了才停
$aos req $L kernel exec --stopped --name eca-kernel --log log $H/src/eca-kernel
mkdir -p $N/eca-kernel/eca-kernel; cp -a $O/eca-kernel/eca-kernel/{limits.json,ledger} $N/eca-kernel/eca-kernel/
$aos req $L kernel start eca-kernel; $aos req $N/eca-kernel eca-kernel limit ls
python3 $D/repoint.py --only eca-kernel --do
$aos req $O/eca-kernel eca-kernel queue                 # 要 running 0 waiting 0；不是就等
$aos req $R kernel kill eca-kernel
# 3 api-local（先確定 qwen4 閒著）
$aos req $R kernel kill llm-local
$aos req $L kernel exec --stopped --name api-local --log log $H/src/llm
cp -a $O/llm-local/. $N/api-local/; $aos req $L kernel start api-local
python3 $D/repoint.py --only llm-local --do; $aos req $N/api-local llm models
# 4 api-proxy（先告訴 ops；下面兩個都閒著才往下）
$aos req $O/llm-proxy agent status; $aos req $O/llm-proxy llm queue
$aos req $R kernel kill llm-proxy                       # <- 從這裡停
$aos req $L kernel exec --stopped --name api-proxy --cwd /home/guanyu/repo/llm_proxy --log log $H/src/eca-claude
cp -a $O/llm-proxy/. $N/api-proxy/; $aos req $L kernel start api-proxy     # <- proc 回來
python3 $D/repoint.py --only llm-proxy --do             # <- fsm 都通了
$aos req $N/api-proxy ext ls; $aos req $N/api-proxy llm presets; $aos req $N/api-proxy agent mail ls
# 5 webchat-maigpt（照舊停著；他要用再 start）
$aos req $L kernel exec --stopped --name webchat-maigpt /home/guanyu/repo/aos-comp-wsl/webchat-maigpt
cp -a $O/webchats-maigpt/kernel/procs/webchat/. $N/webchat-maigpt/
# 6 驗
python3 $D/repoint.py; $aos req $L kernel ls -l; ls /home/guanyu/aos/mnt/llms
```

第 6 步 `repoint.py` 應該什麼都不印。再實際試一次：叫一隻 sol 答一句、讓一隻 eca 跑一輪，看 `eca-kernel queue` 有它。

7. 都好了、**他點頭**才刪舊的：先 `tar -C $O -czf $D/old.tgz eca-kernel llm-local llm-proxy`（裡面有信與歷史，留在本機），再逐一 `$aos req $R kernel rm --kill <舊名>`；webchat 用 `$aos req $O/webchats-maigpt kernel rm --kill webchat`（夾裡有 token，刪前確認新夾有）。

為什麼這個順序：
- eca-kernel 的改指要在開畫面**之前**。開著的畫面記著舊 K；舊 K 停了以後，它每 3 秒去舊路徑要一次名額，永遠要不到，新 K 也數不到它。CLI 本身不會斷；要 `eca close` 再 `eca open` 才算進去。
- 沒改指就停舊 K：那隻 eca 等 30 秒後那一輪失敗（125）。新舊 K 並存的一小段，兩邊各算各的上限。
- `agent llm set` 整行換掉。`repoint.py` 從 save.json 讀原來的字，只換路徑，旗標（含 peer-duet、peer-manjaro 的長行）照抄。停著的 agent 它只列出來。

