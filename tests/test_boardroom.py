"""Tests on a tiny synthetic dataset with hand-checkable numbers.

Run from the repo root:  python -m unittest discover -s tests
"""

import json
import tempfile
import unittest
from pathlib import Path

from boardroom import Scenario, run_meeting
from boardroom.data import load_dataset
from boardroom.manifest import validate_manifest
from boardroom.metrics import compute_metrics
from boardroom.simulator import simulate

CSV_FILES = {
    "AdventureWorks_Product_Categories.csv": (
        "ProductCategoryKey,CategoryName\n1,Bikes\n2,Accessories\n"
    ),
    "AdventureWorks_Product_Subcategories.csv": (
        "ProductSubcategoryKey,SubcategoryName,ProductCategoryKey\n"
        "1,Road Bikes,1\n2,Helmets,2\n"
    ),
    "AdventureWorks_Products.csv": (
        "ProductKey,ProductSubcategoryKey,ProductSKU,ProductName,ModelName,"
        "ProductDescription,ProductColor,ProductSize,ProductStyle,"
        "ProductCost,ProductPrice\n"
        "10,1,SKU1,Road-100,Road,desc,Red,52,,600,1000\n"
        "11,2,SKU2,Helmet-1,Helmet,desc,Blue,M,,20,50\n"
    ),
    "AdventureWorks_Territories.csv": (
        "SalesTerritoryKey,Region,Country,Continent\n"
        "1,Northwest,United States,North America\n"
    ),
    "AdventureWorks_Customers.csv": (
        "CustomerKey,Prefix,FirstName,LastName,BirthDate,MaritalStatus,"
        "Gender,EmailAddress,AnnualIncome,TotalChildren,EducationLevel,"
        "Occupation,HomeOwner\n"
        '100,Mr.,A,B,1/1/1980,M,M,a@example.com,"$80,000 ",1,Bachelors,'
        "Professional,Y\n"
        '101,Ms.,C,D,1/1/1990,S,F,c@example.com,"$60,000 ",0,Bachelors,'
        "Professional,N\n"
    ),
    # 2016: 2 road bikes + 1 helmet in one order.
    # 2017: 1 road bike.
    "AdventureWorks_Sales_2016.csv": (
        "OrderDate,StockDate,OrderNumber,ProductKey,CustomerKey,"
        "TerritoryKey,OrderLineItem,OrderQuantity\n"
        "1/1/2016,1/1/2010,SO1,10,100,1,1,2\n"
        "1/1/2016,1/1/2010,SO1,11,100,1,2,1\n"
    ),
    "AdventureWorks_Sales_2017.csv": (
        "OrderDate,StockDate,OrderNumber,ProductKey,CustomerKey,"
        "TerritoryKey,OrderLineItem,OrderQuantity\n"
        "2/1/2017,1/1/2010,SO2,10,101,1,1,1\n"
    ),
    "AdventureWorks_Returns.csv": (
        "ReturnDate,TerritoryKey,ProductKey,ReturnQuantity\n"
        "3/1/2017,1,10,1\n"
    ),
}


def write_dataset(directory: Path) -> Path:
    for name, content in CSV_FILES.items():
        (directory / name).write_text(content, encoding="utf-8")
    return directory


class MetricsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = write_dataset(Path(self.tmp.name))
        self.metrics = compute_metrics(load_dataset(self.data_dir))

    def tearDown(self):
        self.tmp.cleanup()

    def test_revenue_and_profit(self):
        # 3 road bikes x $1000 + 1 helmet x $50
        self.assertEqual(self.metrics.overall.revenue, 3050)
        # 3 x (1000-600) + 1 x (50-20)
        self.assertEqual(self.metrics.overall.profit, 1230)
        self.assertEqual(self.metrics.by_subcategory["Road Bikes"].units, 3)

    def test_return_rate(self):
        self.assertAlmostEqual(self.metrics.return_rate("Road Bikes"), 1 / 3)

    def test_attach_rate(self):
        # Both bike orders: SO1 has a helmet, SO2 does not.
        self.assertAlmostEqual(self.metrics.accessory_attach_rate, 0.5)


class SimulatorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = write_dataset(Path(self.tmp.name))
        self.metrics = compute_metrics(load_dataset(self.data_dir))

    def tearDown(self):
        self.tmp.cleanup()

    def test_price_rise_no_volume_loss(self):
        result = simulate(
            self.metrics, Scenario("Road Bikes", 0.10), elasticity=0.0
        )
        # Revenue 3000 -> 3300; profit 1200 -> 1500.
        self.assertAlmostEqual(result.projected_revenue, 3300)
        self.assertAlmostEqual(result.projected_profit, 1500)
        self.assertAlmostEqual(result.profit_delta, 300)

    def test_price_rise_with_elasticity(self):
        result = simulate(
            self.metrics, Scenario("Road Bikes", 0.10), elasticity=-1.0
        )
        # Volume -10%: revenue 3000*1.1*0.9, profit (1200+300)*0.9.
        self.assertAlmostEqual(result.projected_revenue, 2970)
        self.assertAlmostEqual(result.projected_profit, 1350)


class MeetingTest(unittest.TestCase):
    def test_meeting_produces_grounded_claims_and_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = write_dataset(Path(tmp))
            meeting = run_meeting(data_dir, Scenario("Road Bikes", 0.05))
            self.assertEqual(
                [view.agent for view in meeting.views],
                ["CFO", "Marketing", "Supply Chain"],
            )
            for view in meeting.views:
                self.assertTrue(view.claims)
                for claim in view.claims:
                    self.assertTrue(claim.evidence, claim.text)
            payload = json.loads(meeting.to_json())
            self.assertEqual(payload["baseline"]["overall"]["revenue"], 3050)
            self.assertIn("AI Boardroom", meeting.to_markdown())


class ManifestTest(unittest.TestCase):
    def test_valid_manifest_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = write_dataset(Path(tmp))
            entries = [
                {
                    "p_rel_url": f"owner/repo/refs/heads/main/Data/{name}",
                    "p_sink_folder": name.removesuffix(".csv"),
                    "p_sink_file": name,
                }
                for name in CSV_FILES
            ]
            (data_dir / "git.json").write_text(json.dumps(entries))
            self.assertEqual(validate_manifest(data_dir), [])

    def test_typo_and_missing_entry_are_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = write_dataset(Path(tmp))
            entries = [
                {
                    "p_rel_url": f"owner/repo/refs/heads/main/Data/{name}",
                    "p_sink_folder": name.removesuffix(".csv"),
                    # reproduce the .cvsv-style typo on one entry
                    "p_sink_file": name.replace(
                        "Sales_2016.csv", "Sales_2016.cvsv"
                    ),
                }
                for name in CSV_FILES
                if "Returns" not in name  # and drop Returns entirely
            ]
            (data_dir / "git.json").write_text(json.dumps(entries))
            problems = validate_manifest(data_dir)
            self.assertTrue(any(".cvsv" in p for p in problems), problems)
            self.assertTrue(any("Returns" in p for p in problems), problems)


if __name__ == "__main__":
    unittest.main()
