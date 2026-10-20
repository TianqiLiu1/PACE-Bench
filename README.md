# PACE-Bench

**🌐 [Project Page](https://tianqiliu1.github.io/PACE-Bench/)** · **[📄 Paper](https://arxiv.org/abs/2610.26394)** · **[PDF](https://arxiv.org/pdf/2610.26394)**

**PACE-Bench** (PRD-Anchored Coding-agent Evaluation) evaluates whether coding agents complete evolving product requirements in existing enterprise repositories.

![PACE-Bench framework](docs/figures/method_overview.png)

*From a final PRD to audited Code Points, cited code verdicts, and traceable delivery gaps.*

[Overview](#overview) · [Benchmark snapshot](#benchmark-snapshot) · [Installation](#installation) · [Quick start](#quick-start) · [Run the method](docs/RUNNING.md) · [Agent integration](#agent-integration) · [Results](#reported-results) · [Project Page](#project-page)

## Overview

PACE-Bench measures **complete PRD fulfillment**, not just whether an agent produces a plausible patch. It combines four pieces:

- **Intent-preserving PRD reconstruction:** task documents and user turns define the final requested behavior.
- **Bidirectional Code Point synthesis:** the PRD and accepted change provide independent views; experts audit the resulting atomic acceptance criteria.
- **Reference-grounded validation:** frozen contracts guide structural checks, evidence localization, semantic judgment, and weighted scoring.
- **Symptom–signal attribution:** unmet requirements are linked to code evidence and execution signals without changing the functional score.

Across 11 reported model–scaffold settings, the highest complete-delivery rate is **14.0%**. The full evaluator reaches **95.2% agreement** with expert consensus. The [detailed results](docs/RESULTS.md) keep diagnostic, code-quality, and process evidence together.

## Benchmark snapshot

| Item | Value |
| :--- | :--- |
| Paper suite | 43 incremental enterprise tasks; 750 expert-audited Code Points |
| Public checkout | One real task with an English PRD and 17 weighted Code Points; business identifiers anonymized |
| Reported settings | 11 model–scaffold configurations |
| Point verdicts | Covered, Partial, Missing |
| Complete delivery | Case score ≥95/100 and zero Missing Code Points |

Code Point weights reflect **verifiability and business importance, not code volume**. Covered, Partial, and Missing contribute 1, 0.5, and 0 to a weighted case score; cases are averaged equally.

## Installation

### Requirements

- Python 3.11 or newer
- No runtime dependencies; input preparation and sandbox export work offline
- A configured model service for online construction and semantic judging

### Setup

```bash
python3 -m pip install -e .
```

## Quick start

### 1. Understand the real task

Start with the [original conversation excerpts](examples/anonymized/legacy_source_migration/conversation.md): the user requests a service migration, then clarifies result isolation and how to preserve unrelated sources. The [rewritten Java code context](examples/anonymized/legacy_source_migration/code_context.md) shows the existing integration points; it is not original repository code. The task spans **four entry points** and 17 acceptance contracts.

Follow the [visual walkthrough](examples/anonymized/legacy_source_migration/README.md), then read the [standard English PRD](examples/anonymized/legacy_source_migration/prd.md) and [17 weighted Code Points](examples/anonymized/legacy_source_migration/code_points.json).

| Follow the request | Inspect the delivery | Check the contract |
| :--- | :--- | :--- |
| Use the unified service | Does the real decision entry reach it? | CP-03 |
| Preserve other source results | Does conversion keep unrelated contributions? | CP-14 |
| Preserve discovery behavior | Do filtering, deduplication, and ordering remain connected? | CP-17 |

### 2. Prepare the real input or a PRD file

```bash
pace prepare examples/anonymized/legacy_source_migration --output output/prepared
pace prepare /path/to/your/prd.md --output output/prd-only
```

The real example is **document plus user clarifications**. Both input paths use the same evidence boundary. Edit [`settings.example.toml`](settings.example.toml) for your own service and models; [run the complete method](docs/RUNNING.md) with your reference, reviewed contracts, and candidate exports.

### 3. Load the acceptance contracts

```python
import json
from pathlib import Path
from pace.models import CodePoint

case = Path("examples/anonymized/legacy_source_migration")
data = json.loads((case / "code_points.json").read_text())
points = [CodePoint.from_dict(row) for row in data["code_points"]]
print(f"{len(points)} acceptance contracts loaded")
```

The [integration guide](docs/GETTING_STARTED.md) explains how to supply candidate evidence and criterion-bound judgments for scoring. The public case releases the PRD and acceptance contracts; original business repositories and patches are excluded.

### 4. Validate the checkout

```bash
python3 -m unittest discover -s tests -q
python3 scripts/audit_release.py
```

## Agent integration

PACE does not require a particular coding-agent framework. For a new task:

1. Fix the base revision, final PRD, Code Points, and weights before evaluating candidate code.
2. Give the agent only the **base repository and final PRD**. Record its patch and execution trajectory; do not expose the accepted reference patch or acceptance contract to the agent.
3. Reconstruct post-patch files, collect criterion-ID-bound evidence, and pass the candidate to the scorer. Review the point verdicts, case score, and diagnosis.

The [agent task template](prompts/agent_task.md) shows the coding instructions. [Data formats](docs/DATA_FORMATS.md) specify the input boundary, while [judge prompt templates](prompts/README.md) show the scoring contract. Teams supply their own agent runner and repository access. Input preparation and sandbox export run locally; the workflow can call your configured model service or aggregate saved criterion judgments.

## Data

| Public example | What it shows |
| :--- | :--- |
| [Real benefit-service migration](examples/anonymized/legacy_source_migration/README.md) | Customer scenarios, a system-flow diagram, a standard PRD, and 17 original weighted acceptance contracts |

The 43-case paper profile spans application domains, PRD objectives, and language combinations. An anonymized requirement view of one real task is included above; original production repositories and patches are not distributed.

![PACE-Bench case profile](docs/figures/case_profile.png)

The [getting-started guide](docs/GETTING_STARTED.md) connects the real task to the scoring API and evidence format.

## Repository layout

| Path | Content |
| :--- | :--- |
| [`src/pace/`](src/pace/) | Requirement construction, scoring, attribution, and observability |
| [`examples/anonymized/`](examples/anonymized/) | Real-task PRD and acceptance contracts with public role aliases |
| [`prompts/`](prompts/) | Public prompt templates and criterion-bound judgment format |
| [`docs/`](docs/) | Setup, data formats, and detailed results |
| [`website/`](website/) | Source of the interactive project page |

## Project Page

**Public project page:** [TianqiLiu1.github.io/PACE-Bench/](https://tianqiliu1.github.io/PACE-Bench/).

The project page source is in [`website/`](website/). To preview it locally:

```bash
python3 -m http.server 8127 --directory website
```

Open the [local PACE-Bench website](http://127.0.0.1:8127/) on the machine running that command.

## Reported results

The table follows the manuscript's two scaffold groups and reports the same 43 cases for each setting. Score is mean ± standard error; success rate is complete delivery.

| Model | Score (mean ± SE) | Success rate |
| :--- | ---: | ---: |
| **Unified minimal scaffold** | | |
| **GPT-5.6-Sol** | **78.08 ± 2.71** | **14.0%** |
| GLM-5.2 | 68.80 ± 3.72 | 9.3% |
| Qwen3.7-Max | 66.70 ± 3.45 | 7.0% |
| Kimi-K2.6 | 63.09 ± 3.79 | 4.7% |
| Opus-4.8 | 61.68 ± 4.39 | 7.0% |
| Gemini-3.1-Pro-Preview | 61.30 ± 3.84 | 2.3% |
| DeepSeek-V4-Pro | 61.00 ± 3.65 | 9.3% |
| MiniMax-M2.7 | 52.13 ± 3.64 | 2.3% |
| Qwen3.8-27B | 12.25 ± 3.12 | 0.0% |
| **Native scaffolds** | | |
| GPT-5.6-Sol (Codex) | 76.78 ± 2.81 | 14.0% |
| Qwen3.7-Max (QwenCode) | 65.69 ± 3.83 | 11.6% |

The two scaffold groups follow the paper’s main table.

![Model mean scores with standard errors](docs/figures/model_scores.png)

*Mean functional score ± SE for all 11 model–scaffold settings; exact success rates appear in the table.*

### Requirement composition

The figure groups tasks by the share of acceptance points derived or implicit in the PRD: **<25%**, **25–50%**, and **>50%**. Across the eight primary models, grouped mean scores are **75.0**, **61.6**, and **56.8**.

[![Scores by derived or implicit Code Point share](docs/figures/difficulty_by_requirements.png)](docs/figures/difficulty_by_requirements.png)


The [detailed results](docs/RESULTS.md) present symptom–signal attribution, code quality, and execution observability. The interactive website source is in [`website/`](website/).

## Citation

If you use PACE-Bench, please cite:

    @misc{liu2026pacebench,
      title = {When Coding Agents Outpace Review: Evaluating PRD-Driven Development in Mature Enterprise Repositories},
      author = {Tianqi Liu and Yandong Guan and Songze Li and Wenkai Wang and Gang Yu and Chengfei Lv},
      year = {2026},
      eprint = {2610.26394},
      archivePrefix = {arXiv},
      primaryClass = {cs.SE},
      url = {https://arxiv.org/abs/2610.26394}
    }
