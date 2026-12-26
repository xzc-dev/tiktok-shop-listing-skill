import copy
import json
import unittest
from pathlib import Path

from scripts import listing_qa

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "draft-listing.example.json"


def load_draft():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def errors_of(draft):
    return [r for r in listing_qa.validate(draft) if r["level"] == "error"]


def warnings_of(draft):
    return [r for r in listing_qa.validate(draft) if r["level"] == "warn"]


class ListingQATest(unittest.TestCase):
    def test_example_passes_clean(self):
        res = listing_qa.validate(load_draft())
        self.assertEqual(listing_qa.summarize(res)["errors"], 0)
        self.assertEqual(listing_qa.summarize(res)["warnings"], 0)

    def test_title_too_long(self):
        d = load_draft()
        d["title"] = "Dog Water Bottle " * 20
        self.assertTrue(errors_of(d))

    def test_title_chinese(self):
        d = load_draft()
        d["title"] = "Collapsible Dog Water Bottle 350ml 便携水杯 for Outdoor Walking"
        self.assertTrue(any("中文" in r["msg"] for r in errors_of(d)))

    def test_title_tiktok_word(self):
        d = load_draft()
        d["title"] = "TikTok Collapsible Dog Water Bottle 350ml Portable Pet Dispenser Outdoor"
        self.assertTrue(any("TikTok" in r["msg"] for r in errors_of(d)))

    def test_title_short_for_sea_site(self):
        d = load_draft()
        d["site"] = "SG"
        d["title"] = "Dog Water Bottle"
        self.assertTrue(any("低于下限" in r["msg"] for r in errors_of(d)))

    def test_title_promo_warning(self):
        d = load_draft()
        d["title"] = d["title"] + " 50% off"
        self.assertTrue(any(r["level"] == "warn" and "促销" in r["msg"] for r in listing_qa.validate(d)))

    def test_category_not_leaf(self):
        d = load_draft()
        d["category_is_leaf"] = False
        self.assertTrue(any(r["item"] == "类目" for r in errors_of(d)))

    def test_attributes_missing(self):
        d = load_draft()
        d["attributes"] = {"required": 9, "filled": 7}
        self.assertTrue(any("必填属性" in r["msg"] for r in errors_of(d)))

    def test_brand_not_authorized(self):
        d = load_draft()
        d["brand"] = "SomeBrand"
        self.assertTrue(any(r["item"] == "品牌" for r in errors_of(d)))
        d["brand_authorized"] = True
        self.assertFalse(any(r["item"] == "品牌" for r in errors_of(d)))

    def test_images_count_over_9(self):
        d = load_draft()
        d["images"] = d["images"] + [{"width": 800, "height": 800, "size_mb": 0.5} for _ in range(6)]
        self.assertTrue(any("> 9" in r["msg"] for r in errors_of(d)))

    def test_image_not_square(self):
        d = load_draft()
        d["images"][1] = {"width": 800, "height": 600, "size_mb": 0.5}
        self.assertTrue(any("1:1" in r["msg"] for r in errors_of(d)))

    def test_image_too_small(self):
        d = load_draft()
        d["images"][1] = {"width": 280, "height": 280, "size_mb": 0.5}
        self.assertTrue(any("300" in r["msg"] for r in errors_of(d)))

    def test_image_between_300_and_600_warns_only(self):
        d = load_draft()
        d["images"][1] = {"width": 500, "height": 500, "size_mb": 0.5}
        self.assertTrue(warnings_of(d))
        self.assertFalse(errors_of(d))

    def test_no_main_image(self):
        d = load_draft()
        d["images"][0]["is_main"] = False
        self.assertTrue(any("主图" in r["msg"] for r in errors_of(d)))

    def test_two_main_images(self):
        d = load_draft()
        d["images"][1]["is_main"] = True
        self.assertTrue(any("只能 1 张" in r["msg"] for r in errors_of(d)))

    def test_main_image_compliance_warnings(self):
        d = load_draft()
        d["images"][0]["white_background"] = False
        d["images"][0]["product_ratio"] = 0.4
        warns = [r["msg"] for r in warnings_of(d)]
        self.assertTrue(any("纯色" in w for w in warns))
        self.assertTrue(any("60%" in w for w in warns))

    def test_video_too_long_and_big(self):
        d = load_draft()
        d["video"] = {"duration_s": 75, "size_mb": 12, "aspect_ratio": "1:1"}
        msgs = [r["msg"] for r in errors_of(d)]
        self.assertTrue(any("60" in m for m in msgs))
        self.assertTrue(any("10MB" in m for m in msgs))

    def test_video_bad_ratio(self):
        d = load_draft()
        d["video"] = {"duration_s": 30, "size_mb": 4, "aspect_ratio": "21:9"}
        self.assertTrue(any("9:16" in r["msg"] for r in errors_of(d)))

    def test_variant_name_too_long(self):
        d = load_draft()
        d["variants"] = [{"name": "A" * 21, "values": ["Blue"]}]
        self.assertTrue(any("20 字符" in r["msg"] for r in errors_of(d)))

    def test_variant_value_too_long(self):
        d = load_draft()
        d["variants"] = [{"name": "Color", "values": ["B" * 36]}]
        self.assertTrue(any("35 字符" in r["msg"] for r in errors_of(d)))

    def test_sku_duplicate_and_chinese(self):
        d = load_draft()
        d["skus"][1]["sku"] = "狗水杯"
        msgs = [r["msg"] for r in errors_of(d)]
        self.assertTrue(any("中文" in m for m in msgs))
        d = load_draft()
        d["skus"][1]["sku"] = d["skus"][0]["sku"]
        self.assertTrue(any("重复" in r["msg"] for r in errors_of(d)))

    def test_sku_price_and_stock(self):
        d = load_draft()
        d["skus"][0]["price_local"] = 0
        d["skus"][0]["stock"] = 100000
        msgs = [r["msg"] for r in errors_of(d)]
        self.assertTrue(any("本地展示价" in m for m in msgs))
        self.assertTrue(any("99999" in m for m in msgs))

    def test_sku_over_limit_for_other_region(self):
        d = load_draft()
        d["site"] = "PH"
        d["skus"] = [{"sku": f"SKU-{i}", "price_local": 10, "stock": 1} for i in range(101)]
        self.assertTrue(any("> 100" in r["msg"] for r in errors_of(d)))

    def test_description_short_and_long(self):
        d = load_draft()
        d["description"] = {"text": "too short", "image_count": 0}
        self.assertTrue(any("< 30" in r["msg"] for r in errors_of(d)))
        d["description"] = {"text": "x" * 10001, "image_count": 0}
        self.assertTrue(any("> 10000" in r["msg"] for r in errors_of(d)))

    def test_description_image_count(self):
        d = load_draft()
        d["description"]["image_count"] = 31
        self.assertTrue(any("30 张" in r["msg"] for r in errors_of(d)))

    def test_description_url_warning(self):
        d = load_draft()
        d["description"]["text"] += " More at https://example.com"
        self.assertTrue(any(r["level"] == "warn" and "链接" in r["msg"] for r in listing_qa.validate(d)))

    def test_weight_out_of_range(self):
        d = load_draft()
        d["package_weight_kg"] = 25
        self.assertTrue(any("20" in r["msg"] for r in errors_of(d)))
        d["package_weight_kg"] = 0.0005
        self.assertTrue(any("0.001" in r["msg"] for r in errors_of(d)))

    def test_dims_limits(self):
        d = load_draft()
        d["package_dims_cm"] = [61, 10, 10]
        self.assertTrue(any("60" in r["msg"] for r in errors_of(d)))
        d["package_dims_cm"] = [59, 41, 10]
        self.assertTrue(any("40" in r["msg"] for r in errors_of(d)))
        d["package_dims_cm"] = [59, 39, 36]
        self.assertTrue(any("35" in r["msg"] for r in errors_of(d)))
        d["package_dims_cm"] = [59, 39, 34]
        self.assertFalse(errors_of(d))

    def test_cli_exit_codes(self):
        import io
        import tempfile
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = listing_qa.main([str(EXAMPLE)])
        self.assertEqual(rc, 0)
        self.assertIn("可保存", buf.getvalue())

        bad = load_draft()
        bad["package_weight_kg"] = 30
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(bad, f)
            tmp = f.name
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = listing_qa.main([tmp])
        self.assertEqual(rc, 1)
        self.assertIn("不可保存", buf.getvalue())
        Path(tmp).unlink()

    def test_does_not_mutate_input(self):
        d = load_draft()
        before = copy.deepcopy(d)
        listing_qa.validate(d)
        self.assertEqual(d, before)


if __name__ == "__main__":
    unittest.main()