# AI Boardroom — Raise Road Bikes prices by 5%

**Decision on the table:** Raise Road Bikes prices by 5% (average price $1,265 → $1,328).

Every number below is computed from the CSVs in `Data/` (81,544 units sold, $18,509,653 revenue, $7,856,113 gross profit across 2016-2017). Agents may only argue from computed metrics; assumptions are labelled as assumptions.

## Baseline

| Year | Units | Revenue | Gross profit | Margin |
| --- | ---: | ---: | ---: | ---: |
| 2016 | 36,230 | $9,324,204 | $3,967,084 | 42.5% |
| 2017 | 45,314 | $9,185,449 | $3,889,029 | 42.3% |

**Road Bikes:** 5,072 units, $6,414,699 revenue, $2,455,330 profit (38.3% margin), return rate 4.40% (returns include 2015; sales files start 2016, so the rate is slightly overstated).

## CFO — Margin and profit

- **[context]** We sold 25.1% more units in 2017 than 2016, yet revenue went from $9,324,204 to $9,185,449. Volume is not our problem — mix is. Growth is coming from low-price accessories while bike revenue shrinks.
- **[for]** Road Bikes is our #2 revenue line ($6,414,699, 5,072 units) but runs at 38.3% margin — the #2 lowest of 3 bike lines. That gap is exactly where a price move earns its keep.
- **[for]** Under the middle demand assumption (elasticity -0.4), the move adds $265,214 of profit on $186,026 of revenue. Even under the harsh assumption (elasticity -1.0, volume -5.0%), profit still rises $181,932 because unit cost does not move.

**Vote: approve.** Profit rises under every demand assumption tested.

## Marketing — Customers and demand

- **[context]** 4,501 distinct customers bought Road Bikes; average income $55,868 versus $57,269 across the customer base. This is a considered purchase, not an impulse buy — buyers compare, but they also pay for fit and brand.
- **[caution]** Only about 571 of 5,072 units are repeat purchases by the same customer. We cannot rely on loyalty to absorb a price rise; the case has to be made to new buyers every time, so the rise should land with a visible reason — fit service, warranty, or bundled accessories.
- **[for]** 63% of bike orders already include an accessory, and accessories run at 62.8% margin. Bundle a helmet or bottle cage into the higher price and the customer sees more value while we protect margin.

**Vote: approve with conditions.** Approve if the rise is packaged with visible added value.

## Supply Chain — Returns and operations

- **[against]** Road Bikes has a 4.40% return rate — rank #1 of 17 subcategories, 223 units worth $358,978 at price. Raising the price of our most-returned line before fixing why it comes back is putting a higher sticker on a known problem.
- **[caution]** The simulator projects about 219 returned units worth $369,389 under the middle assumption. Every point of return-rate reduction is worth more than it looks, because a returned bike also burns freight, inspection and resale discount — none of which are in this dataset.
- **[context]** Meanwhile the catalogue carries 7 Accessories products, 22 Bikes products, 15 Clothing products, 132 Components products that never sold a single unit in 2016-17. Dead range ties up working capital that could fund a returns-fix programme.

**Vote: approve with conditions.** Approve only alongside a funded plan to cut the return rate.

## What-if simulator

Elasticity is an assumption about demand, not a fact in the data, so the decision is scored across a range:

| Elasticity | Volume change | Revenue | Δ Revenue | Profit | Δ Profit | Returned units |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 | 0.0% | $6,735,434 | $320,735 | $2,776,065 | $320,735 | 223 |
| -0.4 | -2.0% | $6,600,725 | $186,026 | $2,720,544 | $265,214 | 219 |
| -1.0 | -5.0% | $6,398,662 | $-16,037 | $2,637,262 | $181,932 | 212 |

## Decision

Approved with conditions — Marketing: Approve if the rise is packaged with visible added value. Supply Chain: Approve only alongside a funded plan to cut the return rate.

