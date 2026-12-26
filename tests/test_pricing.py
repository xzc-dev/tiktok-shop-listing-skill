import io
import json
import unittest
from contextlib import redirect_stdout

from scripts import pricing


class PricingTest(unittest.TestCase):
    def test_us_example(self):
        r = pricing.compute_price(
            cost=30, domestic_ship=5, intl_ship=40,
            commission=0.06, transaction=0.0, creator=0.10,
            other=0.005, return_loss=0.02, target_profit=0.20,
        )
        # 75 / (1 - 0.385) = 121.9512...
        self.assertAlmostEqual(r["price_cny"], 121.95, places=2)
        self.assertAlmostEqual(r["fixed_cost_cny"], 75.0, places=2)
        self.assertAlmostEqual(r["total_rate"], 0.385, places=6)
        # 拆解之和应与售价一致（允许四舍五入误差）
        total = r["fixed_cost_cny"] + sum(r["breakdown_cny"].values())
        self.assertAlmostEqual(total, r["price_cny"], delta=0.05)
        self.assertAlmostEqual(r["net_profit_cny"], round(121.9512 * 0.20, 2), places=2)

    def test_sea_market_with_transaction_fee(self):
        r = pricing.compute_price(
            cost=20, domestic_ship=5, intl_ship=25,
            commission=0.091, transaction=0.0224, creator=0.0,
            other=0.005, return_loss=0.02, target_profit=0.20,
        )
        denom = 1 - (0.091 + 0.0224 + 0.005 + 0.02 + 0.20)
        self.assertAlmostEqual(r["price_cny"], round(50 / denom, 2), places=2)

    def test_rate_sum_too_high_raises(self):
        with self.assertRaises(ValueError):
            pricing.compute_price(
                cost=10, domestic_ship=5, intl_ship=10,
                commission=0.5, transaction=0.2, creator=0.2,
                other=0.05, return_loss=0.05, target_profit=0.2,
            )

    def test_zero_cost_raises(self):
        with self.assertRaises(ValueError):
            pricing.compute_price(
                cost=0, domestic_ship=0, intl_ship=0,
                commission=0.06, transaction=0, creator=0,
                other=0, return_loss=0, target_profit=0.2,
            )

    def test_markets_config_sane(self):
        cfg = pricing.load_markets()
        self.assertGreaterEqual(len(cfg["markets"]), 8)
        for code, m in cfg["markets"].items():
            self.assertGreater(m["commission_rate"], 0)
            self.assertLess(m["commission_rate"], 1)
            self.assertGreaterEqual(m["transaction_rate"], 0)
            self.assertLess(m["transaction_rate"], 1)

    def test_cli_json(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = pricing.main(["--market", "us", "--cost", "30", "--intl-ship", "40", "--creator-rate", "0.1", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["market"], "US")
        self.assertAlmostEqual(data["price_cny"], 121.95, places=2)

    def test_cli_fx_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = pricing.main(["--market", "US", "--cost", "30", "--intl-ship", "40", "--creator-rate", "0.1", "--fx", "7.2"])
        self.assertEqual(rc, 0)
        self.assertIn("USD", buf.getvalue())

    def test_cli_unknown_market(self):
        import sys
        from contextlib import redirect_stderr
        err = io.StringIO()
        with redirect_stderr(err):
            rc = pricing.main(["--market", "XX", "--cost", "10"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()