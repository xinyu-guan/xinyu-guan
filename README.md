# Xinyu Guan · 关鑫宇

[Homepage](https://guanxinyu.blog/) · [Publications](https://guanxinyu.blog/#papers) · [Email](mailto:xinyuguanphd@outlook.com)

I’m an AI agent researcher at **Alibaba’s TaoTian Group**. I study how agents decide what to remember, use feedback from failed experiments, and recognize when they need more evidence.

Previously, I worked on multilingual post-training for **Baidu ERNIE** and training data for **Tencent Hunyuan**.

## Selected research

### [CICL](https://github.com/stephen-guan-researcher/CICL) · Agent memory

Which files and test results could change a coding agent’s next step? CICL ranks evidence by its expected effect on that decision and compresses it into memory cards.

On 50 tasks from SWE-bench Verified, reranking BM25 results with Qwen3.6-Plus raised the share of queries with a relevant file in first place from **58% to 78%**.

[ICONIP 2026 paper](https://arxiv.org/abs/2606.08151) · [Minimal example](https://github.com/stephen-guan-researcher/CICL#minimal-example)

### [SILICA](https://github.com/explcre/silica) · Knowing when to abstain

The same three clues about an unfamiliar language can settle one question and leave another open. We built **6,144 pairs** of questions to test whether language models can tell the difference.

[Accepted to Findings of EACL 2027](https://arxiv.org/abs/2611.37377) · [Dataset](https://huggingface.co/datasets/ryan1025-x/silica) · [Quickstart](https://github.com/explcre/silica#quickstart)

### [TIMBRE](https://github.com/stephen-guan-researcher/TIMBRE) · Time series forecasting

When a new report resembles a past event, should a forecast change in the same way? TIMBRE combines text and historical responses with a frozen Chronos-2 model to study when that analogy helps or hurts.

[Preprint](https://arxiv.org/abs/2610.04795) · [Model weights](https://huggingface.co/XinyuGuan/TIMBRE) · [Reproduction notes](https://github.com/stephen-guan-researcher/TIMBRE/blob/main/REPRODUCING.md)

If you’re working on agent memory or evaluation, I’d be glad to [compare notes](mailto:xinyuguanphd@outlook.com).
