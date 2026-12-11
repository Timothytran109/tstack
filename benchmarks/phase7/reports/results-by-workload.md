# Results by workload

## D1

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1-A-1 | A | False | True | done | 325.6 | 325.6 | False | 1227 | 1229 | 2828011 | unavailable | unavailable | unavailable | unavailable | unavailable |
| D1-B-1 | B | False | True | done | 695.3 | 695.3 | False | 1227 | 1229 | 2012792 | 2 | 2576667 | 602323 | 10 | 1 |
| D1-C-1 | C | False | True | done | 877.0 | 877.0 | False | 1227 | 1229 | 2053257 | 6 | 7030927 | 905992 | 10 | 2 |

## D2

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D2-A-1 | A | False | True | done | 188.0 | 188.0 | False | 28 | 35 | 1398006 | unavailable | unavailable | unavailable | 3 | 0 |
| D2-B-1 | B | False | True | done | 2023.4 | 2023.4 | True | 35 | 35 | 3888905 | 4 | 5074964 | 1280692 | 9 | 1 |
| D2-C-1 | C | False | True | done | 2508.1 | 2508.1 | True | 35 | 35 | 6072173 | 7 | 10149362 | 749178 | 13 | 2 |

## I1

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I1-A-1 | A | False | True | done | 281.8 | 281.8 | False | 41 | 52 | 755692 | unavailable | unavailable | unavailable | 2 | 1 |
| I1-B-1 | B | False | False | failed | 959.5 | 959.5 | True | 52 | 52 | unavailable | 1 | 3045956 | unavailable | 6 | 0 |
| I1-B-2 | B | False | True | done | 1884.6 | 1884.6 | True | 52 | 52 | 2705021 | 3 | 5090839 | 223580 | 9 | 1 |
| I1-C-1 | C | False | False | unavailable | unavailable | unavailable | False | 49 | 52 | unavailable | 6 | 4857042 | 412212 | unavailable | unavailable |
| I1-C-2 | C | False | True | done | 1177.8 | 1177.8 | True | 52 | 52 | 4506214 | 4 | 5309702 | 391508 | 10 | 2 |

## I2

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I2-A-1 | A | False | True | done | 311.4 | 311.4 | True | 367 | 367 | 3064449 | unavailable | unavailable | unavailable | 5 | 1 |
| I2-B-1 | B | False | True | done | 1854.6 | 789.0 | True | 367 | 367 | 2072630 | 2 | 2516301 | 766370 | 8 | 1 |
| I2-C-1 | C | False | True | done | 788.8 | 788.8 | True | 367 | 367 | 2318810 | 6 | 4656670 | 922034 | 10 | 1 |

## S1

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1-A-1 | A | False | True | done | 19.8 | 19.8 | True | 4 | 4 | 215666 | unavailable | unavailable | unavailable | 1 | 0 |
| S1-B-1 | B | False | True | done | 232.4 | 232.4 | True | 4 | 4 | 986208 | 1 | 667963 | 72203 | 4 | 1 |

## S2

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S2-A-1 | A | False | True | done | 22.5 | 22.5 | True | 2 | 2 | 231763 | unavailable | unavailable | unavailable | 4 | 0 |
| S2-B-1 | B | False | True | done | 149.6 | 149.6 | True | 2 | 2 | 772494 | 1 | 266675 | 45913 | 3 | 0 |

## SM

| run_id | config | dry | valid | result | wall_seconds | e2e_seconds | resolved | passed | total | top_tokens | builder_runs | builder_tokens | reviewer_tokens | claude_5h_delta | claude_weekly_delta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dry-A | A | True | True | done | 0.0 | 0.0 | False | 17 | 171 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |
| dry-C | C | True | True | done | 0.0 | 0.0 | False | 17 | 171 | unavailable | 0 | unavailable | unavailable | unavailable | unavailable |
| smoke-A | A | False | True | done | 34.8 | 34.8 | True | 171 | 171 | 447585 | unavailable | unavailable | unavailable | 2 | 0 |
| smoke-C | C | False | True | done | 207.5 | 207.5 | True | 171 | 171 | 1264878 | 2 | 478315 | 156600 | 6 | 1 |
