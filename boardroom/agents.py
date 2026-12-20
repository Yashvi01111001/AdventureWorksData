"""The boardroom agents.

Each agent is a deterministic analyser with a point of view:

- **CFO** — margin, profit concentration, mix shift between years.
- **Marketing** — who buys, what they earn, attach behaviour, growth.
- **Supply Chain** — returns, dead catalogue, operational risk.

Design note: agents emit structured :class:`Claim` objects (stance, text,
evidence) rather than free prose. Today the text is templated from computed
metrics, so the prototype runs with no API key and every sentence can be
traced to a number. The same structure is exactly what an LLM narrator
would consume later — it would rephrase claims, never invent them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from .metrics import Metrics
from .simulator import Scenario, SimulationResult


def money(value: float) -> str:
    return f"${value:,.0f}"


def pct(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


@dataclass
class Claim:
    agent: str
    stance: str  # "for" | "against" | "caution" | "context"
    text: str
    evidence: dict = field(default_factory=dict)


@dataclass
class AgentView:
    agent: str
    role: str
    claims: list[Claim]
    vote: str  # "approve" | "approve with conditions" | "reject"
    vote_reason: str


class Agent(Protocol):
    name: str
    role: str

    def analyse(
        self,
        metrics: Metrics,
        scenario: Scenario,
        simulations: list[SimulationResult],
    ) -> AgentView: ...


class CFOAgent:
    name = "CFO"
    role = "Margin and profit"

    def analyse(self, metrics, scenario, simulations):
        years = sorted(metrics.by_year)
        first, last = metrics.by_year[years[0]], metrics.by_year[years[-1]]
        target = metrics.by_subcategory[scenario.subcategory]
        bike_subs = {
            name: t
            for name, t in metrics.by_subcategory.items()
            if name.endswith("Bikes")
        }
        margin_rank = sorted(bike_subs, key=lambda n: bike_subs[n].margin).index(
            scenario.subcategory
        ) + 1
        revenue_rank = sorted(
            metrics.by_subcategory,
            key=lambda n: metrics.by_subcategory[n].revenue,
            reverse=True,
        ).index(scenario.subcategory) + 1
        mid = simulations[len(simulations) // 2]
        harsh = simulations[-1]

        claims = [
            Claim(
                self.name,
                "context",
                f"We sold {pct(last.units / first.units - 1)} more units in "
                f"{years[-1]} than {years[0]}, yet revenue went from "
                f"{money(first.revenue)} to {money(last.revenue)}. Volume is "
                "not our problem — mix is. Growth is coming from low-price "
                "accessories while bike revenue shrinks.",
                {
                    "units_growth_pct": round((last.units / first.units - 1) * 100, 1),
                    f"revenue_{years[0]}": round(first.revenue),
                    f"revenue_{years[-1]}": round(last.revenue),
                },
            ),
            Claim(
                self.name,
                "for",
                f"{scenario.subcategory} is our #{revenue_rank} revenue line "
                f"({money(target.revenue)}, {target.units:,} units) but runs "
                f"at {pct(target.margin)} margin — "
                + (
                    "the lowest of any bike line. "
                    if margin_rank == 1
                    else f"the #{margin_rank} lowest of {len(bike_subs)} bike lines. "
                )
                + "That gap is exactly where a price move earns its keep.",
                {
                    "revenue": round(target.revenue),
                    "units": target.units,
                    "margin_pct": round(target.margin * 100, 1),
                    "profit": round(target.profit),
                },
            ),
            Claim(
                self.name,
                "for",
                f"Under the middle demand assumption (elasticity "
                f"{mid.elasticity}), the move adds {money(mid.profit_delta)} "
                f"of profit on {money(mid.revenue_delta)} of revenue. Even "
                f"under the harsh assumption (elasticity {harsh.elasticity}, "
                f"volume {pct(harsh.volume_change)}), profit still rises "
                f"{money(harsh.profit_delta)} because unit cost does not move.",
                {
                    "mid_profit_delta": round(mid.profit_delta),
                    "harsh_profit_delta": round(harsh.profit_delta),
                },
            ),
        ]
        vote = "approve" if harsh.profit_delta > 0 else "reject"
        return AgentView(
            self.name,
            self.role,
            claims,
            vote,
            "Profit rises under every demand assumption tested."
            if vote == "approve"
            else "Profit falls under harsh demand assumptions.",
        )


class MarketingAgent:
    name = "Marketing"
    role = "Customers and demand"

    def analyse(self, metrics, scenario, simulations):
        target = metrics.by_subcategory[scenario.subcategory]
        buyers = metrics.subcategory_customers(scenario.subcategory)
        buyer_income = metrics.average_income(buyers)
        overall_income = metrics.average_income(metrics.dataset.customer_income)
        repeat = target.units - len(buyers)

        claims = [
            Claim(
                self.name,
                "context",
                f"{len(buyers):,} distinct customers bought "
                f"{scenario.subcategory}; average income "
                f"{money(buyer_income)} versus {money(overall_income)} across "
                "the customer base. This is a considered purchase, not an "
                "impulse buy — buyers compare, but they also pay for fit and "
                "brand.",
                {
                    "buyers": len(buyers),
                    "buyer_avg_income": round(buyer_income),
                    "overall_avg_income": round(overall_income),
                },
            ),
            Claim(
                self.name,
                "caution",
                f"Only about {repeat:,} of {target.units:,} units are repeat "
                "purchases by the same customer. We cannot rely on loyalty "
                "to absorb a price rise; the case has to be made to new "
                "buyers every time, so the rise should land with a visible "
                "reason — fit service, warranty, or bundled accessories.",
                {"repeat_units": repeat, "units": target.units},
            ),
            Claim(
                self.name,
                "for",
                f"{pct(metrics.accessory_attach_rate, 0)} of bike orders "
                "already include an accessory, and accessories run at "
                f"{pct(metrics.by_category['Accessories'].margin)} margin. "
                "Bundle a helmet or bottle cage into the higher price and "
                "the customer sees more value while we protect margin.",
                {
                    "attach_rate_pct": round(metrics.accessory_attach_rate * 100),
                    "accessories_margin_pct": round(
                        metrics.by_category["Accessories"].margin * 100, 1
                    ),
                },
            ),
        ]
        return AgentView(
            self.name,
            self.role,
            claims,
            "approve with conditions",
            "Approve if the rise is packaged with visible added value.",
        )


class SupplyChainAgent:
    name = "Supply Chain"
    role = "Returns and operations"

    def analyse(self, metrics, scenario, simulations):
        target = metrics.by_subcategory[scenario.subcategory]
        rate = metrics.return_rate(scenario.subcategory)
        ranked = sorted(
            metrics.by_subcategory,
            key=lambda name: metrics.return_rate(name),
            reverse=True,
        )
        rank = ranked.index(scenario.subcategory) + 1
        returned_value = metrics.returned_value_by_subcategory.get(
            scenario.subcategory, 0.0
        )
        never_sold = metrics.products_never_sold_by_category
        mid = simulations[len(simulations) // 2]

        claims = [
            Claim(
                self.name,
                "against",
                f"{scenario.subcategory} has a {pct(rate, 2)} return rate — "
                f"rank #{rank} of {len(ranked)} subcategories, "
                f"{metrics.returned_units_by_subcategory.get(scenario.subcategory, 0):,} "
                f"units worth {money(returned_value)} at price. Raising the "
                "price of our most-returned line before fixing why it comes "
                "back is putting a higher sticker on a known problem.",
                {
                    "return_rate_pct": round(rate * 100, 2),
                    "return_rank": rank,
                    "returned_value": round(returned_value),
                },
            ),
            Claim(
                self.name,
                "caution",
                f"The simulator projects about "
                f"{mid.projected_returned_units:,.0f} returned units worth "
                f"{money(mid.projected_returned_value)} under the middle "
                "assumption. Every point of return-rate reduction is worth "
                "more than it looks, because a returned bike also burns "
                "freight, inspection and resale discount — none of which "
                "are in this dataset.",
                {
                    "projected_returned_units": round(mid.projected_returned_units),
                    "projected_returned_value": round(mid.projected_returned_value),
                },
            ),
            Claim(
                self.name,
                "context",
                "Meanwhile the catalogue carries "
                + ", ".join(
                    f"{count} {category} products"
                    for category, count in sorted(never_sold.items())
                    if count
                )
                + " that never sold a single unit in 2016-17. Dead range "
                "ties up working capital that could fund a returns-fix "
                "programme.",
                {"never_sold": dict(never_sold)},
            ),
        ]
        return AgentView(
            self.name,
            self.role,
            claims,
            "approve with conditions",
            "Approve only alongside a funded plan to cut the return rate.",
        )


def default_agents() -> list[Agent]:
    return [CFOAgent(), MarketingAgent(), SupplyChainAgent()]
