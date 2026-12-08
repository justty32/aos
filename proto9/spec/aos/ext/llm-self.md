這份是 aos agent 的擴充 llm-self 現在的全文：agent 叫 llm 時，env 也給 AOS_AGENT_SELF。

aos agent 擴充 llm-self 0.1.0（需要 agent・執行中的本體 ≥ 0.2.0；換掉 〔→agent：本體 v0.1.16 第2條〕 裡「hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶」那一句）：

## 叫 llm 時的 env

    1.agent呼叫llm時，env也多一個 AOS_AGENT_SELF=這隻的根基（絕對路徑），跟叫工具時給的是同一個（〔→agent：本體 v0.1.4〕）。
        llm是交給對方執行的（.sock、.in/.out）時拿不到env（基礎通用規範・呼叫第7條：誰執行用誰的env），這個擴充管不到。
    2.〔→agent：本體 v0.1.16 第2條〕說「hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶」；有這個擴充的agent，那句裡的llm不算：llm那邊發出的 say／ask／chat 沒寫 --from 時，照那條自動帶上這隻agent。
