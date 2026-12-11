這份是 aos agent 的擴充 llm-self 現在的全文：agent 叫 llm 時，env 也給 AOS_AGENT_SELF 與 AOS_KERNEL。

aos agent 擴充 llm-self 0.3.0（需要 agent・執行中的本體 ≥ 0.2.0、kernel ≥ 0.2.0；不換主線的句子）：

## 叫 llm 時的 env

    1.agent跑llm時，env也多一個 AOS_AGENT_SELF=這隻的根基（絕對路徑），跟叫工具時給的是同一個（agent・執行中的本體第17條）。
      還多一個 AOS_KERNEL=管它的kernel的根基（kernel第4條；它自己帶了kernel這個領域時就是它自己），跟它的工具拿到的是同一個；沒有kernel管它時不給。
    2.所以llm那支程式有 AOS_AGENT_SELF；它發出的 say／ask／chat 要帶from，就自己寫 --from（agent・執行中的本體第36條：沒寫就沒有，沒有人替它補）。
