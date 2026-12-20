"""Run a boardroom meeting: agents debate, simulator scores, chair decides."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .agents import Agent, AgentView, default_agents, money, pct
from .data import load_dataset
from .metrics import Metrics, compute_metrics
from .simulator import Scenario, SimulationResult, sensitivity


@dataclass
class Meeting:
    scenario: Scenario
    metrics: Metrics
    views: list[AgentView]
    simulations: list[SimulationResult]

    @property
    def decision(self) -> str:
        votes = [view.vote for view in self.views]
        if "reject" in votes:
            return "Rejected — at least one agent voted against."
        if all(vote == "approve" for vote in votes):
            return "Approved."
        conditions = [
            f"{view.agent}: {view.vote_reason}"
            for view in self.views
            if view.vote != "approve"
        ]
        return "Approved with conditions — " + " ".join(conditions)

    def as_dict(self) -> dict:
        target = self.metrics.by_subcategory[self.scenario.subcategory]
        return {
            "scenario": {
                "subcategory": self.scenario.subcategory,
                "price_change_pct": self.scenario.price_change * 100,
                "title": self.scenario.title,
            },
            "baseline": {
                "overall": self.metrics.overall.as_dict(),
                "by_year": {
                    str(year): totals.as_dict()
                    for year, totals in sorted(self.metrics.by_year.items())
                },
                "target_subcategory": target.as_dict(),
                "target_return_rate_pct": round(
                    self.metrics.return_rate(self.scenario.subcategory) * 100, 2
                ),
            },
            "simulations": [result.as_dict() for result in self.simulations],
            "agents": [
                {
                    "agent": view.agent,
                    "role": view.role,
                    "vote": view.vote,
                    "vote_reason": view.vote_reason,
                    "claims": [
                        {
                            "stance": claim.stance,
                            "text": claim.text,
                            "evidence": claim.evidence,
                        }
                        for claim in view.claims
                    ],
                }
                for view in self.views
            ],
            "decision": self.decision,
        }

    def to_json(self) -> str:
        return json.dumps(self.as_dict(), indent=2)

    def to_markdown(self) -> str:
        m = self.metrics
        target = m.by_subcategory[self.scenario.subcategory]
        years = sorted(m.by_year)
        lines = [
            f"# AI Boardroom — {self.scenario.title}",
            "",
            f"**Decision on the table:** {self.scenario.title} "
            f"(average price {money(target.average_price)} → "
            f"{money(target.average_price * (1 + self.scenario.price_change))}).",
            "",
            "Every number below is computed from the CSVs in `Data/` "
            f"({m.overall.units:,} units sold, {money(m.overall.revenue)} "
            f"revenue, {money(m.overall.profit)} gross profit across "
            f"{years[0]}-{years[-1]}). Agents may only argue from computed "
            "metrics; assumptions are labelled as assumptions.",
            "",
            "## Baseline",
            "",
            "| Year | Units | Revenue | Gross profit | Margin |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for year in years:
            t = m.by_year[year]
            lines.append(
                f"| {year} | {t.units:,} | {money(t.revenue)} | "
                f"{money(t.profit)} | {pct(t.margin)} |"
            )
        lines += [
            "",
            f"**{self.scenario.subcategory}:** {target.units:,} units, "
            f"{money(target.revenue)} revenue, {money(target.profit)} profit "
            f"({pct(target.margin)} margin), return rate "
            f"{pct(m.return_rate(self.scenario.subcategory), 2)} "
            "(returns include 2015; sales files start 2016, so the rate is "
            "slightly overstated).",
            "",
        ]
        for view in self.views:
            lines += [f"## {view.agent} — {view.role}", ""]
            for claim in view.claims:
                lines.append(f"- **[{claim.stance}]** {claim.text}")
            lines += ["", f"**Vote: {view.vote}.** {view.vote_reason}", ""]

        lines += [
            "## What-if simulator",
            "",
            "Elasticity is an assumption about demand, not a fact in the "
            "data, so the decision is scored across a range:",
            "",
            "| Elasticity | Volume change | Revenue | Δ Revenue | Profit | Δ Profit | Returned units |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for result in self.simulations:
            lines.append(
                f"| {result.elasticity} | {pct(result.volume_change)} | "
                f"{money(result.projected_revenue)} | "
                f"{money(result.revenue_delta)} | "
                f"{money(result.projected_profit)} | "
                f"{money(result.profit_delta)} | "
                f"{result.projected_returned_units:,.0f} |"
            )
        lines += ["", "## Decision", "", self.decision, ""]
        return "\n".join(lines)


def run_meeting(
    data_dir: str | Path,
    scenario: Scenario | None = None,
    agents: list[Agent] | None = None,
) -> Meeting:
    scenario = scenario or Scenario(subcategory="Road Bikes", price_change=0.05)
    metrics = compute_metrics(load_dataset(data_dir))
    simulations = sensitivity(metrics, scenario)
    views = [
        agent.analyse(metrics, scenario, simulations)
        for agent in (agents or default_agents())
    ]
    return Meeting(
        scenario=scenario, metrics=metrics, views=views, simulations=simulations
    )
