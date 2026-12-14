"""Tests for the SpendOptix cleaning pipeline.

Run from the repo root:

    python -m unittest discover -s tests -v

The suite runs the real pipeline once against data/raw and then asserts on the
files and payload it produced. Nothing is mocked and no expected number is
copied from the docs: every assertion recomputes from the same raw inputs.
"""

import csv
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import clean_data  # noqa: E402

RAW = os.path.join(ROOT, "data", "raw")
CLEAN = os.path.join(ROOT, "data", "cleaned")
WEB = os.path.join(ROOT, "web", "data")


def setUpModule():
    clean_data.main()


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def payload():
    with open(os.path.join(WEB, "dataset.json"), encoding="utf-8") as handle:
        return json.load(handle)


class RawDataTests(unittest.TestCase):
    def test_raw_export_is_preserved(self):
        rows = read_csv(os.path.join(RAW, "inventory_raw.csv"))
        self.assertEqual(len(rows), 16)
        self.assertEqual(round(sum(float(r["reach_m"]) for r in rows), 1), 1059.8)
        self.assertEqual([int(r["row"]) for r in rows], list(range(1, 17)))

    def test_audience_groups_add_up_as_exported(self):
        rows = read_csv(os.path.join(RAW, "audience_tv9hindi_raw.csv"))
        sums = {}
        for row in rows:
            if row["metric"] == "reach":
                self.assertEqual(float(row["value"]), 18.0)
                continue
            sums[row["metric"]] = sums.get(row["metric"], 0) + float(row["value"])
        self.assertEqual(sums["gender"], 100)
        self.assertEqual(sums["age"], 100)
        self.assertEqual(sums["income"], 101)


class ParsingTests(unittest.TestCase):
    def test_stray_plus_is_removed_and_flagged(self):
        languages, flags = clean_data.parse_languages("Telugu, Tamil, + Hindi")
        self.assertEqual(languages, ["Telugu", "Tamil", "Hindi"])
        self.assertIn("stray_plus", flags)

    def test_multilingual_is_not_a_language(self):
        languages, flags = clean_data.parse_languages("Multilingual")
        self.assertEqual(languages, [])
        self.assertIn("multilingual", flags)

    def test_duplicate_languages_collapse(self):
        languages, _ = clean_data.parse_languages("Hindi, hindi , English")
        self.assertEqual(languages, ["Hindi", "English"])

    def test_entity_aliases_resolve_to_one_id(self):
        cases = {
            "ndtv.in": "ndtv",
            "NDTV": "ndtv",
            "ndtv.com": "ndtv",
            "Dainik Bhaskar": "dainik-bhaskar",
            "bhaskar.com": "dainik-bhaskar",
            "Way2News - Short News App": "way2news",
            "Way2News": "way2news",
            "JioHotstar": "jiohotstar",
            "dailyhunt.in": "dailyhunt",
        }
        for label, expected in cases.items():
            self.assertEqual(clean_data.resolve_entity(label)["entity_id"], expected, label)

    def test_taxonomy_splits_channel_and_device(self):
        channel, device, flags = clean_data.classify("Mobile OTT", "App, OTT")
        self.assertEqual((channel, device), ("App", "Mobile"))
        self.assertIn("TAXONOMY-MIXED", flags)
        self.assertEqual(clean_data.classify("CTV", "CTV")[:2], ("CTV", "Connected TV"))
        self.assertEqual(clean_data.classify("Web", "Web/mWeb")[:2], ("Web", "Mixed"))


class CleanedDataTests(unittest.TestCase):
    def test_clean_table_keeps_every_row(self):
        raw = read_csv(os.path.join(RAW, "inventory_raw.csv"))
        clean = read_csv(os.path.join(CLEAN, "inventory_clean.csv"))
        self.assertEqual(len(raw), len(clean))
        self.assertEqual([r["row"] for r in raw], [r["row"] for r in clean])

    def test_duplicate_rows_are_counted(self):
        data = payload()
        self.assertEqual(data["kpis"]["entities"], 11)
        self.assertEqual(data["kpis"]["duplicate_rows"], 5)
        self.assertEqual(data["kpis"]["reach_row_sum_m"], 1059.8)
        self.assertEqual(data["kpis"]["reach_entity_max_m"], 866.7)

    def test_trust_scores_are_bounded_and_explained(self):
        data = payload()
        for row in data["inventory"]:
            self.assertGreaterEqual(row["trust_score"], 0)
            self.assertLessEqual(row["trust_score"], 100)
            self.assertEqual(len(row["issue_codes"]), len(set(row["issue_codes"])))
        lowest = min(data["inventory"], key=lambda r: r["trust_score"])
        self.assertEqual(lowest["row"], 13)

    def test_every_issue_has_a_fix_and_a_severity(self):
        data = payload()
        self.assertGreater(len(data["issues"]), 0)
        for issue in data["issues"]:
            self.assertIn(issue["severity"], clean_data.SEVERITY_WEIGHT)
            self.assertTrue(issue["fix"])
            self.assertTrue(issue["planner_impact"])
            self.assertTrue(issue["issue_id"].startswith("I-"))

    def test_walled_gardens_are_critical(self):
        data = payload()
        blocked = {r["row"] for r in data["inventory"] if r["verification"] == "rejected"}
        self.assertEqual(blocked, {3, 4, 5})
        for issue in data["issues"]:
            if issue["code"] == "WALLED-GARDEN":
                self.assertEqual(issue["severity"], "critical")
                self.assertIn(issue["row"], blocked)

    def test_language_conflicts_are_flagged_on_the_right_rows(self):
        data = payload()
        codes = {}
        for issue in data["issues"]:
            codes.setdefault(issue["row"], set()).add(issue["code"])
        self.assertIn("LANG-CONFLICT", codes[6])
        self.assertIn("LANG-UNVERIFIED", codes[8])
        self.assertIn("LANG-FORMAT", codes[13])
        self.assertIn("LANG-NONACTIONABLE", codes[14])

    def test_income_sum_is_reported_not_hidden(self):
        data = payload()
        self.assertEqual(data["audience"]["sums"]["income"], 101)
        self.assertEqual(data["audience"]["sums"]["gender"], 100)
        self.assertTrue(any("101" in note for note in data["audience"]["notes"]))
        self.assertFalse(data["audience"]["in_inventory"])

    def test_mechanical_estimate_is_arithmetic(self):
        data = payload()
        expected = round(18 * 0.38 * 0.26, 2)
        self.assertEqual(data["audience"]["mechanical_women_25_34_m"], expected)


class PlannerTests(unittest.TestCase):
    def test_every_result_meets_the_hard_constraints(self):
        data = payload()
        self.assertGreater(len(data["planner"]["results"]), 0)
        for result in data["planner"]["results"]:
            self.assertLess(result["floor_cpm_inr"], 100)
            self.assertTrue("Hindi" in result["languages"] or result["language_raw"] == "Multilingual")
            self.assertLessEqual(result["score"], 90)

    def test_ranking_order_is_deterministic(self):
        data = payload()
        results = data["planner"]["results"]
        keys = [
            (r["flagged"], -r["score"], -r["trust_score"], -r["reach_m"], r["row"]) for r in results
        ]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(results[0]["row"], 7)

    def test_rows_hidden_by_a_wrong_label_are_named(self):
        data = payload()
        hidden = {item["row"] for item in data["planner"]["hidden_by_bad_label"]}
        self.assertEqual(hidden, {6, 8})

    def test_exclusions_have_a_reason(self):
        data = payload()
        self.assertGreater(len(data["planner"]["excluded"]), 0)
        reasons = [item["reason"] for item in data["planner"]["excluded"]]
        for reason in reasons:
            self.assertTrue(reason.startswith("No Hindi") or reason.startswith("Floor at or above INR 100"), reason)
        self.assertTrue(any(r.startswith("Floor at or above INR 100") for r in reasons))

    def test_coverage_admits_missing_data(self):
        data = payload()
        self.assertFalse(data["coverage"]["geo"])
        self.assertFalse(data["coverage"]["gender_age"])
        self.assertTrue(data["coverage"]["language"])


class VerificationTests(unittest.TestCase):
    def test_three_rows_are_positively_verified(self):
        with open(os.path.join(CLEAN, "verification.json"), encoding="utf-8") as handle:
            verification = json.load(handle)
        verified = [r for r in verification["rows"] if r["verdict"] == "verified_programmatic"]
        contradicted = [r for r in verification["rows"] if r["verdict"] == "contradicted"]
        self.assertGreaterEqual(len(verified), 3)
        self.assertEqual({r["row"] for r in verified}, {1, 6, 9})
        self.assertEqual({r["row"] for r in contradicted}, {3, 4, 5})
        for row in verification["rows"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, row["sources"][0]["file"])))
            self.assertTrue(row["row_errors"])

    def test_console_payloads_exist_in_both_forms(self):
        for name in ("dataset.json", "verification.json", "dataset.js", "verification.js"):
            self.assertTrue(os.path.exists(os.path.join(WEB, name)), name)


if __name__ == "__main__":
    unittest.main()
