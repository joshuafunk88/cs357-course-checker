# Token, energy, carbon and cost estimate

Assumptions: 150 W average draw (assumed, not measured); 270.8 g CO2e/kWh (EPA eGRID2023 RFCE); $0.12/M input and $0.24/M output tokens (OpenRouter qwen3-14b list price, a hosted comparison). Seconds are model time only (idle time and the Python checks are not counted).

## Totals by system and run

| system | run | model calls | tokens | seconds | Wh | g CO2e | hosted $ |
|---|---|---|---|---|---|---|---|
| baseline | b1 | 13 | 175,505 | 800 | 33.32 | 9.02 | $0.0211-0.0421 |
| baseline | b2 | 13 | 186,831 | 1119 | 46.64 | 12.63 | $0.0224-0.0448 |
| baseline | b3 | 13 | 191,926 | 1264 | 52.65 | 14.26 | $0.0230-0.0461 |
| pipeline | p1 | 45 | 15,698 | 36 | 1.50 | 0.41 | $0.0021 |
| pipeline | p2 | 45 | 15,698 | 36 | 1.50 | 0.41 | $0.0021 |
| pipeline | p3 | 45 | 15,698 | 36 | 1.50 | 0.41 | $0.0021 |
| pipeline | real | 70 | 21,852 | 74 | 3.08 | 0.83 | $0.0029 |

## Where the tokens go (by agent)

| system | agent | calls | tokens (all runs) | tokens per run | seconds |
|---|---|---|---|---|---|
| baseline | monolith | 39 | 554,262 | 184,754 | 3183 |
| pipeline | reporter | 25 | 6,154 | 6,154 | 27 |
| pipeline | rules | 180 | 62,792 | 15,698 | 155 |

## Cost per workbook (the comparison that matters)

| system | tokens | seconds | Wh | g CO2e | hosted $ | basis |
|---|---|---|---|---|---|---|
| monolith baseline | 14,212 | 82 | 3.40 | 0.921 | $0.00171-0.00341 | 39 workbooks |
| pipeline (one real workbook, Rules + Reporter) | 21,852 | 74 | 3.08 | 0.833 | $0.00294 | 1 workbook |

Quality beside cost (planted errors found, 3 runs): pipeline 33/33; baseline 13/33.

## Sensitivity to the one unmeasured assumption (power draw)

| power draw | g CO2e per workbook (baseline) | g CO2e per workbook (pipeline) |
|---|---|---|
| 50 W | 0.307 g | 0.278 g |
| 150 W | 0.921 g | 0.833 g |
| 300 W | 1.842 g | 1.667 g |

Reading the numbers: all three conversions are linear, so doubling the power draw doubles the energy and carbon and leaves tokens and dollars unchanged. Rows whose input/output split was not recorded (older baseline runs) are priced between the all-input and all-output bounds.
