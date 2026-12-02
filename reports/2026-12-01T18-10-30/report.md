# airco-harness report

Logs: `logs/2026-12-01T18-10-30`. Runs: 18, of which with an error: 0, and at a limit: 0.

Per model and variant: first the mean over the epochs of each sample, then the mean over the samples; the standard error over the samples in parentheses. A run at a limit counts with the scores it got, a run with an error is left out.

## Quality metrics per model and variant

| Model | Agent | Variant | Samples | Runs | Error | Limit | correct | complete | invented | parseable | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-haiku-5-5 | claude-code | 0 | 1 | 3 | 0 | 0 | 0.00 () | 0.00 () | 0.00 () | 1.00 () | 0.00 () |
| anthropic/claude-haiku-5-5 | inspect | 0 | 1 | 3 | 0 | 0 | 0.00 () | 0.00 () | 0.00 () | 1.00 () | 0.00 () |
| anthropic/claude-haiku-5-5 | model | 0 | 1 | 3 | 0 | 0 | 0.00 () | 0.00 () | 0.00 () | 1.00 () | 0.00 () |
| anthropic/claude-sonnet-5-5 | claude-code | 0 | 1 | 3 | 0 | 0 | 0.00 () | 0.00 () | 0.00 () | 1.00 () | 0.33 () |
| anthropic/claude-sonnet-5-5 | inspect | 0 | 1 | 3 | 0 | 0 | 0.00 () | 0.17 () | 0.33 () | 1.00 () | 0.33 () |
| anthropic/claude-sonnet-5-5 | model | 0 | 1 | 3 | 0 | 0 | 0.00 () | 0.33 () | 0.00 () | 1.00 () | 0.00 () |

## Trajectory metrics and cost per model and variant

| Model | Agent | Variant | Tool calls | Skill used | Tokens | Total time (s) | Working time (s) | Cost per correct answer ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-haiku-5-5 | claude-code | 0 | 0.7 |  | 69113 | 88.0 | 67.3 |  |
| anthropic/claude-haiku-5-5 | inspect | 0 | 2.0 |  | 85545 | 16.7 | 16.6 |  |
| anthropic/claude-haiku-5-5 | model | 0 | 0.0 |  | 3210 | 10.8 | 10.7 |  |
| anthropic/claude-sonnet-5-5 | claude-code | 0 | 3.7 |  | 214290 | 105.9 | 96.0 |  |
| anthropic/claude-sonnet-5-5 | inspect | 0 | 22.7 |  | 246517 | 82.6 | 82.5 |  |
| anthropic/claude-sonnet-5-5 | model | 0 | 0.0 |  | 4222 | 20.9 | 20.7 |  |

## `correct` / `complete` per sample (mean over epochs)

| Model                       | Agent       |   Variant | bgt-19      |
|:----------------------------|:------------|----------:|:------------|
| anthropic/claude-haiku-5-5  | claude-code |         0 | 0.00 / 0.00 |
| anthropic/claude-haiku-5-5  | inspect     |         0 | 0.00 / 0.00 |
| anthropic/claude-haiku-5-5  | model       |         0 | 0.00 / 0.00 |
| anthropic/claude-sonnet-5-5 | claude-code |         0 | 0.00 / 0.00 |
| anthropic/claude-sonnet-5-5 | inspect     |         0 | 0.00 / 0.17 |
| anthropic/claude-sonnet-5-5 | model       |         0 | 0.00 / 0.33 |
