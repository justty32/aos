凍結：12-12 從 [map/aos-cmd.md](../aos-cmd.md) 搬來，不再更新。現行的出處看 [map/aos-cmd.md](../aos-cmd.md)（以現行條號為鍵）。
← [map/aos-cmd.md](../aos-cmd.md)｜[map/](../README.md)

## 舊 aoscall介面 6 條去了哪

| 舊條 | 去向 |
|---|---|
| 1 進出 | 第12條，原樣搬（aoscall 換成 aos） |
| 2 照樣讀使用者的 zsh 設定 | 第13條，原樣搬 |
| 3 目標＝$PWD、提示字 | 第14條；提示字在這一夾有 metatable 時多一個 * |
| 4 轉送 | 拿掉，不轉（第16條） |
| 5 Tab 補全 | 拿掉，補全就是 zsh 原本的（第16條） |
| 6 同名誰贏、AOSCALL_PREFER | 翻面：會經過 metatable 時固定是 aos 的贏，沒有開關（第15條） |
