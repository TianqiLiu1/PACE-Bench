# Detailed results

The [main model table](../README.md#reported-results) remains in the README. This page keeps the complementary outcome, quality, and process views together.

## Beyond one score

### 1. Symptom–signal attribution

The loss decomposition shows which requirements remain unmet. The co-occurrence map then connects these symptoms to recorded execution signals. Incomplete implementation and missing integration account for **72.0% of pooled weighted loss** across the eight primary models.

![Weighted loss by outcome symptom](figures/weighted_loss.png)

[![Symptom–signal attribution across eight models](figures/symptom_signal.png)](figures/symptom_signal.png)

*Rows are outcome symptoms; columns are verification, recovery, implementation, retrieval, alignment, and final-check signals. Cells count co-occurring cases and guide trace inspection.*

### 2. Code quality

Conventions, architectural scope, naming-contract adherence, and test delivery describe the implementation alongside its functional result.

| Model | Convention | Architecture | Naming contract | Test delivery |
| :--- | ---: | ---: | ---: | ---: |
| **Unified minimal scaffold** |  |  |  |  |
| GPT-5.6-Sol | 58.2 | 68.4 | 94.3 | 47.2 |
| GLM-5.2 | 57.7 | 66.9 | 93.2 | 51.1 |
| Qwen3.7-Max | 52.5 | 62.8 | 94.0 | 45.4 |
| Kimi-K2.6 | 57.4 | 65.1 | 95.5 | 43.2 |
| Opus-4.8 | 54.9 | 65.9 | 89.9 | 49.6 |
| Gemini-3.1-Pro-Preview | 48.9 | 63.2 | 93.0 | 41.5 |
| DeepSeek-V4-Pro | 53.1 | 64.0 | 91.7 | 22.3 |
| MiniMax-M2.7 | 51.1 | 63.6 | 92.4 | 36.2 |
| **Native scaffolds** |  |  |  |  |
| GPT-5.6-Sol (Codex) | 59.1 | 78.2 | 93.2 | 55.3 |
| Qwen3.7-Max (QwenCode) | 59.5 | 67.9 | 95.5 | 38.3 |

*Scores use a 0–100 scale. Test delivery uses the nine cases requiring tests. Syntax-check scores range from 98.7 to 99.8.*

### 3. Execution observability

These aggregate records describe tool activity and verification timing. Command, self-check, and tool-use values are per-case means; post-edit verification counts successful checks after the last edit.

| Model | Verification commands | Self checks | Post-edit verified / 43 | Tool uses |
| :--- | ---: | ---: | ---: | ---: |
| **Unified minimal scaffold** |  |  |  |  |
| GPT-5.6-Sol | 10.4 | 8.4 | 5/43 | 62.0 |
| GLM-5.2 | 5.9 | 4.0 | 11/43 | 122.8 |
| Qwen3.7-Max | 4.7 | 4.3 | 4/43 | 75.9 |
| Kimi-K2.6 | 8.0 | 6.9 | 10/43 | 110.1 |
| Opus-4.8 | 4.8 | 3.1 | 14/43 | 59.8 |
| Gemini-3.1-Pro-Preview | 4.6 | 3.4 | 3/43 | 73.9 |
| DeepSeek-V4-Pro | 4.4 | 4.3 | 0/43 | 95.8 |
| MiniMax-M2.7 | 5.8 | 5.3 | 10/43 | 84.8 |
| **Native scaffolds** |  |  |  |  |
| GPT-5.6-Sol (Codex) | 20.3 | 14.2 | 16/43 | 116.7 |
| Qwen3.7-Max (QwenCode) | 1.7 | 0.7 | 17/43 | 97.2 |

*Both tables cover ten configurations with quality and trace records. These observations provide diagnostic context without changing functional credit.*

## Knowledge comparison scope

The paper’s static-knowledge comparison uses the 28 cases common to all four inputs and 525 Code Points. Its no-knowledge row is the matched control for that subset; it is separate from the 43-case Qwen row in the main table.
