portable-1220 的尾巴：scratch `--overlay-changed` 碰到「連結改成檔」放錯地方已修；文件與 lualib、peer 改成可搬的寫法還在做。

# portable-tails-1220：portable-1220 的尾巴

← [12-20](../README.md)｜前一條 [portable-1220](../portable-1220/README.md)｜規範 proto9/spec/proc/portable/

## 1. scratch 疊工作樹

`wf/tools/scratch_env.py` 的 `overlay`：舊的用 `cp -a --remove-destination`，目標在複本裡是「連到夾的連結」時，cp 把檔抄進那個夾（例如多出 `tool/base/now/now`），連結還留著。現在：

- 路徑上每一段，工作樹是真的夾、複本是連結或檔，就先換成真的夾，不經連結寫東西；
- 目標本身先刪（連結不跟），再 `cp -a -T`；
- 刪掉的檔順便收掉工作樹沒有的空夾；改名的舊名字也刪。

驗：拋棄式 git repo 涵蓋連結→檔（指夾、指檔、斷的）、檔→連結、連結換目標、連結夾換成真夾加新檔、夾換成連結、刪檔、改名、空白檔名、權限；舊程式 6 處不一樣，新的 36 條全同。portable-1220 的 mkenv.sh 不用了。
