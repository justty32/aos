派工時每張任務書開頭原樣帶的幾條，中文版（aos9-hire must-carry --zh 印出，不含這一行；跟 must-carry.md 同義，12-13 事故後定的）。
# 這張任務書帶的規矩（原樣照帶；出自 aos9-hire must-carry --zh）
1. 每個 Bash 呼叫第一行先 cd 到自己的暫存夾；不在 repo 裡（`~/repo` 底下任何地方）或它的上層下指令。讀 repo 用讀檔工具，或 `git -C <repo>` 加唯讀子命令（status、diff、log、show）。
2. 內容裡有 shell 指令或危險字串的檔，一律用寫檔工具寫，不用殼的 here-doc、echo、printf。
3. Bash 呼叫逾時或被移到背景：查它還活不活（記下 pid）；活著就等它，或回報 pid。不准當它不見了就算了。
4. 每個 Bash 呼叫（cd 之後）先跑：
for v in $(env | grep -o '^AOS[0-9A-Z_]*'); do unset "$v"; done; unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID
5. 只停自己起、記了 pid 的行程；不准 pkill、killall。不 push。暫存夾以外的東西一律不刪。
6. 殼裡不准直接打 ls：寫 command ls，或用列檔工具。這台的 ls 是別名，12-13 兩次把殼卡住。
7. 不自己取人會看到的名字（資料夾、指令、旗標、概念的詞）。需要新名字：停下來，向派你的人回報兩三個候選與各放什麼；沒人定之前都不用。
