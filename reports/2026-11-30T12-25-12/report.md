# airco-harness report

Logs: `logs/2026-11-30T12-25-12`. Runs: 324, of which with an error: 0, and at a limit: 2.

Per model and variant: first the mean over the epochs of each sample, then the mean over the samples; the standard error over the samples in parentheses. A run at a limit counts with the scores it got, a run with an error is left out.

## Quality metrics per model and variant

| Model | Agent | Variant | Samples | Runs | Error | Limit | correct | complete | invented | parseable | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-haiku-5-5 | claude-code | 0 | 18 | 54 | 0 | 0 | 0.28 (0.09) | 0.47 (0.08) | 0.13 (0.07) | 0.94 (0.04) | 0.13 (0.07) |
| anthropic/claude-haiku-5-5 | inspect | 0 | 18 | 54 | 0 | 0 | 0.57 (0.11) | 0.72 (0.09) | 0.07 (0.04) | 0.94 (0.06) | 0.00 (0.00) |
| anthropic/claude-haiku-5-5 | model | 0 | 18 | 54 | 0 | 0 | 0.13 (0.07) | 0.31 (0.08) | 0.19 (0.09) | 0.98 (0.02) | 0.00 (0.00) |
| anthropic/claude-sonnet-5-5 | claude-code | 0 | 18 | 54 | 0 | 0 | 0.43 (0.10) | 0.62 (0.09) | 0.04 (0.04) | 0.96 (0.04) | 0.09 (0.05) |
| anthropic/claude-sonnet-5-5 | inspect | 0 | 18 | 54 | 0 | 2 | 0.43 (0.11) | 0.74 (0.07) | 0.06 (0.06) | 0.98 (0.02) | 0.39 (0.09) |
| anthropic/claude-sonnet-5-5 | model | 0 | 18 | 54 | 0 | 0 | 0.07 (0.06) | 0.34 (0.09) | 0.17 (0.07) | 0.91 (0.06) | 0.00 (0.00) |

## Trajectory metrics and cost per model and variant

| Model | Agent | Variant | Tool calls | Skill used | Tokens | Total time (s) | Working time (s) | Cost per correct answer ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-haiku-5-5 | claude-code | 0 | 1.1 |  | 92130 | 81.1 | 68.6 | 0.0457 |
| anthropic/claude-haiku-5-5 | inspect | 0 | 2.0 |  | 88403 | 19.0 | 16.8 | 0.0458 |
| anthropic/claude-haiku-5-5 | model | 0 | 0.0 |  | 3339 | 12.3 | 9.6 | 0.0081 |
| anthropic/claude-sonnet-5-5 | claude-code | 0 | 1.3 |  | 95825 | 92.4 | 77.1 | 0.2551 |
| anthropic/claude-sonnet-5-5 | inspect | 0 | 9.2 |  | 156099 | 42.3 | 36.3 | 0.3971 |
| anthropic/claude-sonnet-5-5 | model | 0 | 0.0 |  | 3771 | 23.3 | 18.3 | 0.3172 |

## `correct` / `complete` per sample (mean over epochs)

| Model                       | Agent       |   Variant | bgt-01      | bgt-02      | bgt-03      | bgt-04      | bgt-05      | bgt-07      | bgt-08      | bgt-09      | bgt-10      | bgt-12      | bgt-13      | bgt-15      | bgt-16      | bgt-18      | bgt-19      | bgt-22      | bgt-24      | bgt-27      |
|:----------------------------|:------------|----------:|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|
| anthropic/claude-haiku-5-5  | claude-code |         0 | 0.00 / 0.17 | 0.00 / 0.33 | 1.00 / 1.00 | 0.00 / 0.18 | 0.00 / 0.33 | 0.00 / 0.27 | 0.00 / 0.33 | 0.33 / 0.33 | 0.00 / 0.22 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.56 | 0.67 / 0.89 | 0.67 / 0.83 | 0.00 / 0.00 | 0.00 / 0.33 | 1.00 / 1.00 | 0.33 / 0.67 |
| anthropic/claude-haiku-5-5  | inspect     |         0 | 0.67 / 0.83 | 0.00 / 0.75 | 1.00 / 1.00 | 0.00 / 0.00 | 0.33 / 0.83 | 0.00 / 0.47 | 0.33 / 0.67 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 0.00 / 0.22 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.22 | 1.00 / 1.00 | 1.00 / 1.00 |
| anthropic/claude-haiku-5-5  | model       |         0 | 0.00 / 0.08 | 0.00 / 0.25 | 0.67 / 0.92 | 0.00 / 0.39 | 0.00 / 0.00 | 0.00 / 0.20 | 0.00 / 0.33 | 0.00 / 0.22 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.67 | 0.00 / 0.11 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.67 | 0.67 / 0.67 | 0.00 / 0.00 |
| anthropic/claude-sonnet-5-5 | claude-code |         0 | 0.33 / 0.50 | 0.00 / 0.58 | 1.00 / 1.00 | 0.00 / 0.27 | 0.00 / 0.08 | 0.00 / 0.53 | 0.00 / 0.56 | 1.00 / 1.00 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.22 | 0.33 / 0.78 | 1.00 / 1.00 | 0.67 / 0.83 | 0.00 / 0.00 | 0.67 / 0.89 | 1.00 / 1.00 | 0.67 / 0.83 |
| anthropic/claude-sonnet-5-5 | inspect     |         0 | 0.00 / 0.67 | 0.00 / 0.92 | 1.00 / 1.00 | 0.33 / 0.91 | 0.00 / 0.08 | 0.00 / 0.67 | 0.00 / 0.56 | 1.00 / 1.00 | 0.67 / 0.89 | 1.00 / 1.00 | 0.00 / 0.67 | 0.33 / 0.78 | 0.33 / 0.78 | 0.00 / 0.50 | 0.00 / 0.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| anthropic/claude-sonnet-5-5 | model       |         0 | 0.00 / 0.25 | 0.00 / 0.33 | 0.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.53 | 0.00 / 0.67 | 0.00 / 0.00 | 0.00 / 0.67 | 0.00 / 0.00 | 0.00 / 0.00 | 0.33 / 0.78 | 0.00 / 0.11 | 0.00 / 0.50 | 0.00 / 0.00 | 0.00 / 0.22 | 1.00 / 1.00 | 0.00 / 0.00 |

## Runs with an error or at a limit

| Model | Agent | Variant | Sample | Epoch | Reason | Tokens |
| --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-sonnet-5-5 | inspect | 0 | bgt-05 | 3 | token | 846035 |
| anthropic/claude-sonnet-5-5 | inspect | 0 | bgt-07 | 1 | token | 626012 |
