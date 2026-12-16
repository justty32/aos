這份是介面通用規範的主線：物件 A 是可執行檔、可讀的檔、可寫的檔或資料夾時，各怎麼判 target 合不合。

# iface：主線

← [iface](readme.md)

介面的概念見 aos規範/base 的「介面」；`.aosm`、`.exec`、metatable 與「檔名與找法」也見 aos規範/base。下面的 A 是拿來描述的那個物件（介面），target 是被描述、被判合不合的那個物件。

用物件 A 描述物件 target。A 至少要合下面其中一條，照順序一條一條判。

## 一、可執行檔

A 是可執行檔：跑 `A <target>` 判 target 合不合，`<target>` 是 unix 路徑。

答案看 stdout：第一行是 `ok` 就是合。stdout 是空的時，返回碼 0 就是合。

只拿到 `help` 這一個字、沒有 target 時，A 印出它怎麼叫，不做判斷（見 aos規範/base 的「不帶字叫的」）；target 剛好叫 `help` 的，寫成路徑，例如 `./help`。

## 二、可讀的檔

A 是可讀的檔：用一支程式配著它判，跑法是 `<程式> <介面檔> <target>`。答案的看法同「可執行檔」。

## 三、可寫的檔

A 是可寫的檔：往它寫一行 `<target> <result>` 來判，`<result>` 是回覆路徑。

```
echo "<target> <result>" > <介面檔>
```

`>`（覆寫）與 `>>`（附加）支援其中一種就可以。

## 四、有入口的資料夾

A 是資料夾，有 `A/.iface`：拿它照「可執行檔」判。沒有 `A/.iface` 時，找 `A/.exec`（`.exec` 是 exec 的 metatable，見 aos規範/base 的「檔名與找法」）。

- `.iface`、`.exec` 都要是合「可執行檔」的可執行檔。不是的話，這一條判失敗，也不接著判「比佈局」。

## 五、比佈局

A 是資料夾：直接拿它的佈局跟 target 比。

- A 有的 target 也要有；A 沒有的不管。
- 只比在不在、是不是資料夾；權限、檔案屬性、rwx 都不比。
- 比完，對整棵樹上每個節點（物件）照前四條判，全部過才算合。
- `.aosm` 不算進判斷。要 target 有 `.aosm`，在 A 裡放 `.aosmi`（見 aos規範/base 的「.aosm 是保留字」）。
