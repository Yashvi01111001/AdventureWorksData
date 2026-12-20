"""Load the AdventureWorks CSV tables and join them into analysis-ready rows.

The dataset ships as separate CSV files (customers, products, sales, ...).
This module is the only place that knows the file names and column names;
everything downstream works with the joined :class:`SaleLine` / ``ReturnLine``
records, so agents and the simulator never touch raw CSVs.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

FILES = {
    "products": "AdventureWorks_Products.csv",
    "categories": "AdventureWorks_Product_Categories.csv",
    "subcategories": "AdventureWorks_Product_Subcategories.csv",
    "territories": "AdventureWorks_Territories.csv",
    "customers": "AdventureWorks_Customers.csv",
    "returns": "AdventureWorks_Returns.csv",
    "sales": ("AdventureWorks_Sales_2016.csv", "AdventureWorks_Sales_2017.csv"),
}


@dataclass(frozen=True)
class Product:
    key: int
    name: str
    category: str
    subcategory: str
    cost: float
    price: float

    @property
    def margin(self) -> float:
        """Gross margin as a fraction of price (0.41 == 41%)."""
        return (self.price - self.cost) / self.price if self.price else 0.0


@dataclass(frozen=True)
class SaleLine:
    order_number: str
    year: int
    product: Product
    customer_key: int
    territory: str
    quantity: int

    @property
    def revenue(self) -> float:
        return self.quantity * self.product.price

    @property
    def profit(self) -> float:
        return self.quantity * (self.product.price - self.product.cost)


@dataclass(frozen=True)
class ReturnLine:
    year: int
    product: Product
    territory: str
    quantity: int

    @property
    def value_at_price(self) -> float:
        return self.quantity * self.product.price


@dataclass
class Dataset:
    products: dict[int, Product]
    sales: list[SaleLine]
    returns: list[ReturnLine]
    customer_income: dict[int, float]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def _year(date_text: str) -> int:
    """Dates in the dataset look like ``1/1/2016`` (M/D/YYYY)."""
    return int(date_text.strip().rsplit("/", 1)[-1])


def _money(text: str) -> float:
    """Customer income looks like ``$170,000 ``."""
    return float(text.replace("$", "").replace(",", "").strip() or 0)


def load_dataset(data_dir: str | Path) -> Dataset:
    """Read every CSV in ``data_dir`` and return the joined dataset."""
    data_dir = Path(data_dir)

    categories = {
        int(row["ProductCategoryKey"]): row["CategoryName"]
        for row in _read_csv(data_dir / FILES["categories"])
    }
    subcategories = {
        int(row["ProductSubcategoryKey"]): (
            row["SubcategoryName"],
            categories.get(int(row["ProductCategoryKey"]), "Unknown"),
        )
        for row in _read_csv(data_dir / FILES["subcategories"])
    }

    products: dict[int, Product] = {}
    for row in _read_csv(data_dir / FILES["products"]):
        sub_key = row["ProductSubcategoryKey"].strip()
        subcategory, category = subcategories.get(
            int(sub_key), ("Unknown", "Unknown")
        ) if sub_key else ("Unknown", "Unknown")
        products[int(row["ProductKey"])] = Product(
            key=int(row["ProductKey"]),
            name=row["ProductName"],
            category=category,
            subcategory=subcategory,
            cost=float(row["ProductCost"]),
            price=float(row["ProductPrice"]),
        )

    territories = {
        int(row["SalesTerritoryKey"]): row["Region"]
        for row in _read_csv(data_dir / FILES["territories"])
    }

    sales: list[SaleLine] = []
    for filename in FILES["sales"]:
        for row in _read_csv(data_dir / filename):
            sales.append(
                SaleLine(
                    order_number=row["OrderNumber"],
                    year=_year(row["OrderDate"]),
                    product=products[int(row["ProductKey"])],
                    customer_key=int(row["CustomerKey"]),
                    territory=territories[int(row["TerritoryKey"])],
                    quantity=int(row["OrderQuantity"]),
                )
            )

    returns = [
        ReturnLine(
            year=_year(row["ReturnDate"]),
            product=products[int(row["ProductKey"])],
            territory=territories[int(row["TerritoryKey"])],
            quantity=int(row["ReturnQuantity"]),
        )
        for row in _read_csv(data_dir / FILES["returns"])
    ]

    customer_income = {
        int(row["CustomerKey"]): _money(row["AnnualIncome"])
        for row in _read_csv(data_dir / FILES["customers"])
    }

    return Dataset(
        products=products,
        sales=sales,
        returns=returns,
        customer_income=customer_income,
    )
