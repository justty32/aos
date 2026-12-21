線 decl-wave2-1221 做 decl-all 第 2 波（各規範夾的 test/ 檢查）：計畫經 Argon 審、採納後分十二條子線施工；第 3 波只出計畫，等他決定做不做。

# decl-wave2-1221

← [12-21](../README.md)｜上游 [decl-all-1220](../../20/decl-all-1220/README.md)、[decl-fit0-1220](../../20/decl-fit0-1220/README.md)

## 他的原話（12-21）

「decl可以派」「都走正規流程」

## 怎麼走

- 第 2 波：decl-all 的計畫（fable §4、§6 與 writing-decl.md）已定了 test/ 的規矩，只缺分線與預算，所以由 opus 細化成實作計畫 [plan.md](plan.md)，送 Argon 審，逐條寫採納表 [review.md](review.md)（22 條全採納），再派 sonnet 一條一條做，同時最多兩條。
- 第 3 波：走整條鏈（sonnet 收料 → opus 匯總 → fable 設計 → opus 細化 → Argon 審 → 採納表），不施工。

## 檔

| 檔 | 是什麼 |
|---|---|
| [plan.md](plan.md) | 第 2 波實作計畫（英文） |
| [review.md](review.md) | Argon 的審與採納表（英文） |
| [brief-common.md](brief-common.md) | 每條子線共用的任務書（英文） |
| [briefs.md](briefs.md) | 十二條子線各自的任務書（英文） |
| [harness.md](harness.md) | 第 0 步：fit-test 改成只跑 tests-*.tsv 列的格 |
| [base.md](base.md) | 子線 base：base、base/req、base/ext 的 test/ |
| [proc.md](proc.md) | 子線 proc：proc 頂層與 proc/hook 的 test/ |
| [cmd.md](cmd.md) | 子線 cmd：base/cmd 的 test/ |
| [kernel-a.md](kernel-a.md) | 子線 kernel-a：proc/kernel 的 main、main-detail、exec 的 test/ |
| [kernel-b.md](kernel-b.md) | 子線 kernel-b：proc/kernel 的 registry、rename、log、as-kernel 的 test/（sol7 起稿、sonnet 跑通） |
| [agent-main.md](agent-main.md) | 子線 agent-main：agent 的 main、ctl、llm、detail、from、tokens 的 test/（sol7 起稿、sonnet 跑通） |
| [attention.md](attention.md) | 子線 attention：agent/attention 的 main、main-user、as-attention、standard 的 test/（sol7 起稿、sonnet 跑通） |
| [llm-kernel.md](llm-kernel.md) | 子線 llm-kernel：llm/kernel 的 test/（sol7 起稿、sonnet 跑通） |
| [w3-collect-a.md](w3-collect-a.md) | 第 3 波收料：停、重起、睡，長等待，大檔上限（英文） |
| [w3-collect-a-2.md](w3-collect-a-2.md) | 第 3 波收料：停、重起、睡，長等待，大檔上限，第 2 部分（英文） |
| [w3-collect-b.md](w3-collect-b.md) | 第 3 波收料：一台機器的 peer、真模型與真 CLI、留散文的（英文） |
| [w3-collect-b-2.md](w3-collect-b-2.md) | 第 3 波收料：一台機器的 peer、真模型與真 CLI、留散文的，第 2 部分（英文） |
| [w3-summary.md](w3-summary.md) | 第 3 波：opus 匯總（英文） |
| [w3-summary-2.md](w3-summary-2.md) | 第 3 波：opus 匯總，第 2 部分（英文） |
| [w3-fable.md](w3-fable.md) | 第 3 波：fable 設計（英文） |
| [w3-fable-2.md](w3-fable-2.md) | 第 3 波：fable 設計，第 2 部分（英文） |
| [w3-plan.md](w3-plan.md) | 第 3 波：opus 細化的實作計畫（英文） |
| [w3-plan-2.md](w3-plan-2.md) | 第 3 波：opus 細化的實作計畫，第 2 部分（英文） |
| [w3-review.md](w3-review.md) | 第 3 波：Argon 的審與採納表（英文） |
