"""What-if simulator: score a decision against 2016-17 history.

The simulator is deliberately simple and transparent. A price change is
combined with an assumed price elasticity of demand (how much volume moves
when price moves), and the historical baseline is replayed under those
assumptions. Elasticity is an *assumption*, not a fact from the data, so
results are always reported as a sensitivity table across several values —
never as a single prediction.
"""

from __future__ import annotations

from dataclasses import dataclass

from .metrics import Metrics


@dataclass(frozen=True)
class Scenario:
    """A proposed decision, e.g. 'raise Road Bikes prices by 5%'."""

    subcategory: str
    price_change: float  # 0.05 == +5%

    @property
    def title(self) -> str:
        direction = "Raise" if self.price_change >= 0 else "Cut"
        return f"{direction} {self.subcategory} prices by {abs(self.price_change):.0%}"


@dataclass(frozen=True)
class SimulationResult:
    elasticity: float
    volume_change: float
    projected_units: float
    projected_revenue: float
    projected_profit: float
    projected_returned_units: float
    projected_returned_value: float
    revenue_delta: float
    profit_delta: float

    def as_dict(self) -> dict:
        return {
            "elasticity": self.elasticity,
            "volume_change_pct": round(self.volume_change * 100, 2),
            "projected_units": round(self.projected_units),
            "projected_revenue": round(self.projected_revenue, 2),
            "projected_profit": round(self.projected_profit, 2),
            "projected_returned_units": round(self.projected_returned_units),
            "projected_returned_value": round(self.projected_returned_value, 2),
            "revenue_delta": round(self.revenue_delta, 2),
            "profit_delta": round(self.profit_delta, 2),
        }


def simulate(
    metrics: Metrics, scenario: Scenario, elasticity: float
) -> SimulationResult:
    """Replay the subcategory baseline under the scenario.

    ``elasticity`` of -0.4 means a 5% price rise costs 2% of volume.
    Returns are projected at the historical return rate, valued at the
    new price.
    """
    base = metrics.by_subcategory[scenario.subcategory]
    volume_change = elasticity * scenario.price_change
    volume_factor = 1 + volume_change
    price_factor = 1 + scenario.price_change

    projected_units = base.units * volume_factor
    projected_revenue = base.revenue * price_factor * volume_factor
    # Unit cost is unchanged; the price rise drops straight to profit,
    # scaled by whatever volume remains.
    projected_profit = (
        base.profit + base.revenue * scenario.price_change
    ) * volume_factor

    return_rate = metrics.return_rate(scenario.subcategory)
    projected_returned_units = projected_units * return_rate
    projected_returned_value = (
        metrics.returned_value_by_subcategory.get(scenario.subcategory, 0.0)
        * price_factor
        * volume_factor
    )

    return SimulationResult(
        elasticity=elasticity,
        volume_change=volume_change,
        projected_units=projected_units,
        projected_revenue=projected_revenue,
        projected_profit=projected_profit,
        projected_returned_units=projected_returned_units,
        projected_returned_value=projected_returned_value,
        revenue_delta=projected_revenue - base.revenue,
        profit_delta=projected_profit - base.profit,
    )


def sensitivity(
    metrics: Metrics,
    scenario: Scenario,
    elasticities: tuple[float, ...] = (0.0, -0.4, -1.0),
) -> list[SimulationResult]:
    """Same decision, several demand assumptions: optimistic to harsh."""
    return [simulate(metrics, scenario, e) for e in elasticities]
