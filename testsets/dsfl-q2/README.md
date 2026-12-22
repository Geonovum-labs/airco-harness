# Test set dsfl-q2

Question 2 of the DSFL use cases, the part "at this address: what is there", on the BAG, the BGT and the CBS wijken en buurten and postcode areas of Amersfoort. Gradient Data Science generated it for the sprint "AI-ready DSFL" with Kadaster and Geonovum (December 2026).

Each question combines one or two quantities (homes, buildings, shops, road surface, inhabitants, ...) with a place (a buurt, a wijk, or an address with a radius) and an operation (a ratio, a share, a comparison of two places, a ranking, a chain from an address to its buurt). Places are named without codes and quantities are described without property names, so the agent has to find both. Most questions take several dependent steps.

## Splits

The samples are split into train, dev and test, by buurt. Dev and test consist mostly of combinations that train does not have: another quantity, another operation, or both.

| Split | Samples | Kinds |
| --- | --- | --- |
| train | 166 | 22 base, 83 hard, 61 expert |
| dev | 75 | 8 hard, 67 expert |
| test | 150 | 13 hard, 137 expert |

The split and the kind are in the sample id, such as `q2-test-expert-035`, and in the tags. Run one split with `--tags test`. Report results on test; train and dev are for work on an agent or a publication form.

## Tags

| Tag | Meaning |
| --- | --- |
| `bag`, `bgt`, `wijkenbuurten`, `postcode6` | The data the answer needs |
| `train`, `dev`, `test` | The split |
| `base`, `hard`, `expert` | The kind: one step, a few steps, or a chain of steps |
| `op-<operation>` | The operation, such as `op-share` or `op-nearest-then-buurt` |
| `seen`, `new-quantity`, `new-operation`, `new-both`, `test-only` | Whether train has the quantity and the operation of the sample |
| `mark`, `anna`, `sam` | The style in which the question is worded |

## Expected answers

Every sample is scored with the rule `fields`: numbers with a tolerance, names with alternatives, such as a buurt by its name or its code. The expected answers were computed with SQL on the PostGIS database of github.com/cportele/dsfl-ai v0.2.7 (BAG 2.0 Extract of 8 October 2026, BGT of 30 October 2026, CBS wijken en buurten 2026 and postcode areas 2024), independent of the servers the agents use. The `source` of each `expected.json` names the quantities and the operation. The generator itself is not in this repository.

All samples have `status: draft`. Because the set is generated, `tests/test_rules.py` checks each sample with its own expected outcome as the good answer, and with one field moved away from it as a wrong answer, instead of with answers written by hand.

## Two readings of the ground area

22 samples ask for "buildings whose footprint differs by more than 10% between the BAG and the BGT", which compares "the ground area in the BAG" with the area of the BGT buildings that refer to it. Up to version 0.8 the expected answer took the area of the BAG geometry. The BAG APIs and the GeoParquet files also give that area ready-made, as `grondoppervlakte`, rounded to whole square metres, and that is a fair reading of the question too. For small buildings the rounding moves the share past 10%, so the counts differ: 18 buildings instead of 12 in buurt Verhoevenstraat e.o.

Since version 0.9 both readings count. In 21 of the 22 samples the reading changes a number, and each such number has both values, each with the same relative tolerance; with `grondoppervlakte` a building counts when its share is more than 10%, as the question says. In two samples the reading also decides which place is higher, `q2-test-expert-102` and `q2-test-expert-109`, and there both answers count. The numbers of the first reading were checked again against the GeoParquet files of dsfl-ai: all 22 samples of the quantity match.
