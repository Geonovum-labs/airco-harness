# airco-harness report

Logs: `logs/2026-12-01T18-10-19`. Runs: 216, of which with an error: 0, and at a limit: 0.

Per model and variant: first the mean over the epochs of each sample, then the mean over the samples; the standard error over the samples in parentheses. A run at a limit counts with the scores it got, a run with an error is left out.

## Quality metrics per model and variant

| Model | Agent | Variant | Samples | Runs | Error | Limit | correct | complete | invented | parseable | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-haiku-5-5 | claude-code | mcp-dsfl-context | 18 | 54 | 0 | 0 | 0.17 (0.08) | 0.34 (0.07) | 0.09 (0.05) | 0.94 (0.06) | 0.02 (0.02) |
| anthropic/claude-haiku-5-5 | claude-code | mcp-dsfl-context+skill-mim-combi | 18 | 54 | 0 | 0 | 0.24 (0.09) | 0.40 (0.08) | 0.06 (0.04) | 0.94 (0.06) | 0.04 (0.04) |
| anthropic/claude-sonnet-5-5 | claude-code | mcp-dsfl-context | 18 | 54 | 0 | 0 | 0.30 (0.09) | 0.50 (0.08) | 0.07 (0.06) | 0.93 (0.06) | 0.00 (0.00) |
| anthropic/claude-sonnet-5-5 | claude-code | mcp-dsfl-context+skill-mim-combi | 18 | 54 | 0 | 0 | 0.31 (0.10) | 0.56 (0.07) | 0.02 (0.02) | 0.94 (0.06) | 0.02 (0.02) |

## Trajectory metrics and cost per model and variant

| Model | Agent | Variant | Tool calls | Skill used | Tokens | Total time (s) | Working time (s) | Cost per correct answer ($) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| anthropic/claude-haiku-5-5 | claude-code | mcp-dsfl-context | 6.4 |  | 201416 | 140.8 | 119.7 | 0.0407 |
| anthropic/claude-haiku-5-5 | claude-code | mcp-dsfl-context+skill-mim-combi | 6.3 | 0.00 | 210834 | 233.9 | 199.6 | 0.0377 |
| anthropic/claude-sonnet-5-5 | claude-code | mcp-dsfl-context | 10.1 |  | 229515 | 143.4 | 120.2 | 0.3474 |
| anthropic/claude-sonnet-5-5 | claude-code | mcp-dsfl-context+skill-mim-combi | 10.9 | 0.09 | 255915 | 235.8 | 203.4 | 0.3829 |

## `correct` / `complete` per sample (mean over epochs)

| Model                       | Agent       | Variant                          | bgt-01      | bgt-02      | bgt-03      | bgt-04      | bgt-05      | bgt-07      | bgt-08      | bgt-09      | bgt-10      | bgt-12      | bgt-13      | bgt-15      | bgt-16      | bgt-18      | bgt-19      | bgt-22      | bgt-24      | bgt-27      |
|:----------------------------|:------------|:---------------------------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|:------------|
| anthropic/claude-haiku-5-5  | claude-code | mcp-dsfl-context                 | 0.00 / 0.25 | 0.00 / 0.33 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.50 | 0.00 / 0.07 | 0.00 / 0.33 | 0.33 / 0.44 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.22 | 0.00 / 0.67 | 0.00 / 0.00 | 0.33 / 0.50 | 0.00 / 0.00 | 0.00 / 0.22 | 0.33 / 0.33 | 0.00 / 0.17 |
| anthropic/claude-haiku-5-5  | claude-code | mcp-dsfl-context+skill-mim-combi | 0.00 / 0.58 | 0.00 / 0.42 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.08 | 0.00 / 0.27 | 0.00 / 0.33 | 0.00 / 0.11 | 0.00 / 0.00 | 1.00 / 1.00 | 0.00 / 0.22 | 0.33 / 0.78 | 0.67 / 0.67 | 0.67 / 0.67 | 0.00 / 0.00 | 0.00 / 0.44 | 0.67 / 0.67 | 0.00 / 0.00 |
| anthropic/claude-sonnet-5-5 | claude-code | mcp-dsfl-context                 | 0.33 / 0.67 | 0.00 / 0.42 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.67 | 0.00 / 0.40 | 0.00 / 0.33 | 0.67 / 0.67 | 1.00 / 1.00 | 0.33 / 0.33 | 0.00 / 0.44 | 0.00 / 0.67 | 0.00 / 0.00 | 0.67 / 0.83 | 0.00 / 0.00 | 0.33 / 0.56 | 1.00 / 1.00 | 0.00 / 0.00 |
| anthropic/claude-sonnet-5-5 | claude-code | mcp-dsfl-context+skill-mim-combi | 0.00 / 0.42 | 0.00 / 0.75 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.50 | 0.00 / 0.47 | 0.00 / 0.44 | 0.67 / 0.67 | 0.33 / 0.56 | 0.67 / 0.67 | 0.00 / 0.22 | 0.00 / 0.67 | 0.33 / 0.56 | 1.00 / 1.00 | 0.00 / 0.00 | 0.00 / 0.44 | 1.00 / 1.00 | 0.67 / 0.67 |
