from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import unittest

from scripts.build import compile_data
from scripts.j17 import expand, SUMMARIES


class J17(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = json.loads((Path(__file__).resolve().parents[1]/"data/j17.json").read_text())
        cls.items = {x["id"]: x for x in compile_data([cls.source])["items"]}

    def test_hours(self):
        counts = Counter(x["kind"] for x in self.items.values())
        self.assertEqual(counts, dict(area=19, unit=168, topic=1146, outcome=1143))
        areas = [i for i in self.items.values() if i["kind"] == "area"]
        for metric, total in [("tier1Hours", 166), ("tier2Hours", 142)]:
            self.assertEqual(sum(a["details"][metric] for a in areas), total)
            for a in areas:
                units = [u for u in self.items.values() if u.get("parent") == a["id"]]
                self.assertTrue(units)
                self.assertEqual(sum(u["details"][metric] for u in units), a["details"][metric], a["id"])
            self.assertEqual(self.items["j17.PBD"]["details"][metric], 0)

    def test_requirements(self):
        goals = [x for x in self.items.values() if x["kind"] == "outcome"]
        self.assertEqual(Counter(x["expected"] for x in goals), {1:605, 2:379, 3:159})
        self.assertEqual(Counter(x["details"]["tier"] for x in goals),
                         {"Core-Tier1":260, "Core-Tier2":303, "Elective":580})
        self.assertEqual({x["id"] for x in goals if "summary" in x}, set(SUMMARIES))
        self.assertTrue(all(x["details"]["review"] in ("indexed", "summarized") and
                            x["details"]["followup"].endswith("/292") for x in goals))
        x = self.items["j17.AL.basic-analysis.outcome8"]
        self.assertEqual((x["details"]["tier"], x["expected"]), ("Core-Tier2", 2))
        self.assertEqual(x["parent"], self.items["j17.AL.basic-analysis.topic7"]["parent"])
        self.assertTrue(x["url"].endswith("#page=2"))

    def test_invalid_metadata(self):
        data = deepcopy(self.source)
        unit = next(i for i in data["items"] if i["kind"] == "unit")
        unit["details"]["outcomes"][0][2] = "unknown"
        with self.assertRaises(ValueError):
            expand(data)
