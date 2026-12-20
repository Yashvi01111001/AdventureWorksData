# AdventureWorks

AdventureWorks business data (customers, products, sales 2016-2017, returns,
territories, calendar) as CSV files in `Data/`, with `Data/git.json` as the
copy manifest describing where each file should land downstream.

## AI Boardroom (prototype)

Most AdventureWorks projects stop at dashboards. This prototype asks a
different question: **what if the company could argue with itself?**

Three agents analyse the real CSVs and debate one concrete decision —
currently *"Raise Road Bikes prices by 5%"*:

- **CFO** — margin, profit concentration, and the mix shift between years
  (2017 sold 25.1% more units than 2016, yet revenue fell: growth came from
  low-price accessories while bike revenue shrank).
- **Marketing** — who buys Road Bikes (4,501 customers), what they earn,
  repeat-purchase behaviour, and the 63% accessory attach rate on bike orders.
- **Supply Chain** — Road Bikes has the highest return rate of any
  subcategory (4.40%, 223 units worth $358,978), plus 176 catalogue products
  that never sold a unit in 2016-17.

A **what-if simulator** then scores the decision against 2016-17 history
across a range of demand-elasticity assumptions (an assumption, labelled as
such — never presented as a fact from the data). Under the middle assumption
the price rise adds ~$265k profit; even under the harshest assumption profit
still rises ~$182k. The board approves — with conditions from Marketing
(package the rise with visible value) and Supply Chain (fund a returns-fix
plan alongside it).

**The core rule: no claim without a computed number behind it.** Agents
receive a metrics object computed from the CSVs and may only argue from what
it contains. Every claim carries its evidence as structured data.

See [`examples/boardroom_transcript.md`](examples/boardroom_transcript.md) for
a full meeting run on this data, and
[`examples/boardroom_metrics.json`](examples/boardroom_metrics.json) for the
machine-readable version.

### Run it

No dependencies beyond Python 3.10+ (standard library only):

```bash
python -m boardroom --data Data
python -m boardroom --data Data --subcategory "Mountain Bikes" --price-change 0.08
python -m boardroom --data Data --format json
python -m boardroom --data Data --check-manifest   # validate Data/git.json
python -m unittest discover -s tests
```

### How it works

```
Data/*.csv ──> boardroom/data.py      join sales/products/customers/returns
           ──> boardroom/metrics.py   every number an agent may quote
           ──> boardroom/agents.py    CFO / Marketing / Supply Chain claims + votes
           ──> boardroom/simulator.py price-change what-if with elasticity range
           ──> boardroom/boardroom.py transcript (Markdown) + metrics (JSON)
```

Honest note: the agents are currently deterministic analysers with templated
reasoning — no LLM, no API key, fully reproducible. They emit structured
`Claim` objects (stance, text, evidence) precisely so an LLM can be plugged
in later as a *narrator* that rephrases and challenges claims without ever
inventing the numbers behind them.

### Roadmap ideas

- **LLM narrator / chair** — an LLM chairs the meeting, asks follow-up
  questions, and forces agents to defend claims against the evidence.
- **More agents** — Pricing, Customer Success (churn/repeat buyers),
  Territory managers arguing for their regions.
- **More decisions** — exit a territory, cut the dead Components range,
  bundle pricing, return-rate reduction programmes scored the same way.
- **Forecasting** — replace replayed history with a demand forecast so the
  simulator scores next year, not last year.
- **Chair the meeting yourself** — a small UI where you propose the decision,
  watch agents debate, and cast the deciding vote.

## Data notes

- Sales files cover 2016-2017; returns and calendar start in 2015, so return
  rates computed against 2016-17 sales are slightly overstated (the
  transcript says so wherever it quotes one).
- Revenue is not stored in the sales files: it is `OrderQuantity x
  ProductPrice`, profit is `OrderQuantity x (ProductPrice - ProductCost)`.
- `Data/git.json` lists every CSV with its destination folder/file.
  `python -m boardroom --check-manifest` verifies the manifest stays in sync
  with the files actually present, so a typo or missing entry fails loudly
  instead of silently dropping data downstream.
