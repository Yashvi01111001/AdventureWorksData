"""Computed facts about the business.

Every number an agent quotes in the boardroom comes from here. Agents never
invent figures: they receive a :class:`Metrics` object and may only argue
from what it contains. That is the core design rule of the prototype —
*no claim without a computed number behind it*.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .data import Dataset


@dataclass
class Totals:
    units: int = 0
    revenue: float = 0.0
    profit: float = 0.0
    orders: set[str] = field(default_factory=set)
    customers: set[int] = field(default_factory=set)

    @property
    def margin(self) -> float:
        return self.profit / self.revenue if self.revenue else 0.0

    @property
    def average_price(self) -> float:
        return self.revenue / self.units if self.units else 0.0

    def as_dict(self) -> dict:
        return {
            "units": self.units,
            "revenue": round(self.revenue, 2),
            "profit": round(self.profit, 2),
            "margin_pct": round(self.margin * 100, 2),
            "average_price": round(self.average_price, 2),
            "orders": len(self.orders),
            "customers": len(self.customers),
        }


@dataclass
class Metrics:
    overall: Totals
    by_year: dict[int, Totals]
    by_category: dict[str, Totals]
    by_subcategory: dict[str, Totals]
    by_territory: dict[str, Totals]
    returned_units_by_subcategory: dict[str, int]
    returned_value_by_subcategory: dict[str, float]
    return_years: dict[int, int]
    accessory_attach_rate: float
    products_never_sold_by_category: dict[str, int]
    dataset: Dataset

    def return_rate(self, subcategory: str) -> float:
        """Returned units / sold units for a subcategory.

        Caveat (surfaced in the transcript): returns start in 2015 while
        sales files start in 2016, so this slightly overstates the rate.
        """
        sold = self.by_subcategory[subcategory].units
        returned = self.returned_units_by_subcategory.get(subcategory, 0)
        return returned / sold if sold else 0.0

    def average_income(self, customer_keys) -> float:
        incomes = [
            self.dataset.customer_income[key]
            for key in customer_keys
            if key in self.dataset.customer_income
        ]
        return sum(incomes) / len(incomes) if incomes else 0.0

    def subcategory_customers(self, subcategory: str) -> set[int]:
        return {
            line.customer_key
            for line in self.dataset.sales
            if line.product.subcategory == subcategory
        }


def compute_metrics(dataset: Dataset) -> Metrics:
    overall = Totals()
    by_year: dict[int, Totals] = defaultdict(Totals)
    by_category: dict[str, Totals] = defaultdict(Totals)
    by_subcategory: dict[str, Totals] = defaultdict(Totals)
    by_territory: dict[str, Totals] = defaultdict(Totals)

    for line in dataset.sales:
        for totals in (
            overall,
            by_year[line.year],
            by_category[line.product.category],
            by_subcategory[line.product.subcategory],
            by_territory[line.territory],
        ):
            totals.units += line.quantity
            totals.revenue += line.revenue
            totals.profit += line.profit
            totals.orders.add(line.order_number)
            totals.customers.add(line.customer_key)

    returned_units: dict[str, int] = defaultdict(int)
    returned_value: dict[str, float] = defaultdict(float)
    return_years: dict[int, int] = defaultdict(int)
    for line in dataset.returns:
        returned_units[line.product.subcategory] += line.quantity
        returned_value[line.product.subcategory] += line.value_at_price
        return_years[line.year] += line.quantity

    # How often does a bike order also contain an accessory? (attach rate)
    orders: dict[str, set[str]] = defaultdict(set)
    for line in dataset.sales:
        orders[line.order_number].add(line.product.category)
    bike_orders = [cats for cats in orders.values() if "Bikes" in cats]
    attach = (
        sum(1 for cats in bike_orders if "Accessories" in cats) / len(bike_orders)
        if bike_orders
        else 0.0
    )

    sold_product_keys = {line.product.key for line in dataset.sales}
    never_sold: dict[str, int] = defaultdict(int)
    for product in dataset.products.values():
        if product.key not in sold_product_keys:
            never_sold[product.category] += 1

    return Metrics(
        overall=overall,
        by_year=dict(by_year),
        by_category=dict(by_category),
        by_subcategory=dict(by_subcategory),
        by_territory=dict(by_territory),
        returned_units_by_subcategory=dict(returned_units),
        returned_value_by_subcategory=dict(returned_value),
        return_years=dict(return_years),
        accessory_attach_rate=attach,
        products_never_sold_by_category=dict(never_sold),
        dataset=dataset,
    )
