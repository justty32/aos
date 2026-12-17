審閱用譯本，譯自 proto9/install/handbook/source.md（未 commit 的工作樹，12-17），不是正本、不裝。

Source：kernel 拿來起一個跑著的東西的夾 S；它自己沒在跑。S 是你自己跑的，所以它的那幾行是 `aos exec`；要起一個，就請 kernel 做（kernel 頁，`kernel exec`）。S 是完整路徑。

# what

## source

起 agent 時照著的定義：它的模型那行、系統提示、工具、hook、擴充，也就是剛起來那一刻的樣子。跑著的 agent 的 `src` 指回它。
Spec: `iface/agent/source.md#/Starting as an agent`

## shipped

`$AOS_HOME/src/` 裡有 `eca-claude`、`fsm-text`、`fsm-image`、`human`、`kernel`、`llm`；`$AOS_HOME/src/llm` 只有一個假模型。每次安裝都會蓋掉它們，所以絕不要在那裡改。
Spec: `iface/base/home/main.md#/What each folder holds`

## exec metatable

讓一個夾能跑的東西：`S/.exec`，照 base 的查法找到。`aos which exec S` 說會跑哪一個。
Spec: `iface/base/main-metatable.md#/exec`

## files

預設值可以放在 `S/agent/`：`llm`、`system`、`llm-timeout`、`tools/`、`hooks/<event>/notify/` 和 `hooks/<event>/blockable/`。
Spec: `iface/agent/source.md#/Folder layout`

## extensions

`S/meta.json` 列出起來時要帶的領域，`S/agent/meta.json` 列出 agent 的擴充。只帶有列的。
Spec: `iface/agent/source.md#/Which extensions the source carries`

# exec

## agent llm

- See the model line an agent starts with:（看 agent 起來時的模型那行）
  `aos exec S agent llm`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent system

- See the system text an agent starts with:（看 agent 起來時的系統提示）
  `aos exec S agent system`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent tools

- See the tools an agent starts with:（看 agent 起來時帶的工具）
  `aos exec S agent tools ls`
- See one of them as its tooldef:（看其中一支的 tooldef）
  `aos exec S agent tools get read_file`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent hook

- See the hooks an agent starts with:（看 agent 起來時帶的 hook）
  `aos exec S agent hook ls -a`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent ask

- Start it once, ask, get the answer, end it:（起一次、問、拿到回答、結束）
  `aos exec S agent ask 'what is in this folder'`

Mind: 這是選配的，原始碼夾不一定收；`aos help S agent` 會說。`iface/agent/source.md#/One-shot agent ask`
Spec: `iface/agent/source.md#/One-shot agent ask`

## help

- See what S takes:（看 S 收什麼）
  `aos help S agent`

Mind: S 只能讀；沒有 set、add、rm。要改就改跑著的 agent（agent 頁）。`iface/agent/source.md#/Read-only defaults`
Spec: `iface/base/cmd/help.md#/aos help`

## your own

- Copy a shipped one outside `$AOS_HOME`:（把出廠的一個複製到 `$AOS_HOME` 外面）
  `mkdir S && cp -a $AOS_HOME/src/fsm-text/. S`
- Point the copied links back into `$AOS_HOME` by full path:（把複製過來的連結改成用完整路徑指回 `$AOS_HOME`）
  `cd $AOS_HOME/src/fsm-text && for l in $(find . -type l); do ln -sfn "$(realpath $l)" "S/$l"; done`

Mind: 絕不要改 `$AOS_HOME/src`，金鑰和這台機器的設定也不要放進去。`iface/base/home/main.md#/No keys or machine settings`
Spec: `iface/base/home/main.md#/Paths pointing in are an interface`

## which exec

- Check that S can be run:（確認 S 跑得起來）
  `aos which exec S`
- Start it under kernel K:（在 kernel K 底下起它）
  `aos req K kernel exec --cwd "$PWD" S`

Spec: `iface/base/cmd/which.md#/Explain by operation word`
Spec，預設值放哪：`iface/agent/source.md#/Folder layout`

# works

## start

kernel 起 S 時會怎樣，照發生的順序：

1. kernel 跑 S 時設好 `AOS_PROC_SELF`；沒有它，S 不會變成 agent。`iface/agent/source.md#/Unknown calls to the source`
2. 新的 agent 帶上 S 的 meta 列的領域和擴充。`iface/agent/source.md#/Which extensions the source carries`
3. 它拿 S 的模型那行；那行叫不通也照樣起來，只是 status 裡留一句警告。`iface/agent/source.md#/Details/Folder layout`
4. 它的 cwd 是 `--cwd` 給的，沒給就是它的實例夾；它從不看 S 來決定。`iface/agent/source.md#/The source has no cwd`
5. 之後改的是 agent 自己的設定，S 保持原樣。`iface/agent/source.md#/Read-only defaults`
