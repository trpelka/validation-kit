import unittest
from datetime import date
from pathlib import Path

from validation_kit.checks import check
from validation_kit.model import load_idea
from validation_kit.render import brief
from validation_kit.verdict import verdict

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 28)


def good_idea():
    return {
        "slug": "demo",
        "idea": "Demo idea",
        "buyer": "Small shops",
        "price_planned_eur": 50,
        "time_budget_days": 30,
        "stop_rule": "Stop after 30 days with no paid order.",
        "route_to_buyer": ["Contact 10 agencies"],
        "searches": [
            {
                "date": "2026-12-28",
                "where": "Google",
                "target": "paid_demand",
                "query": "demo buyers",
                "result": "found",
                "note": "Forum post",
            }
        ],
        "evidence": [
            {
                "type": "competitor",
                "source_name": "A",
                "source_url": "https://a.test",
                "checked": "2026-12-28",
                "quote": "€20 per pack",
                "value_eur": 20,
            },
            {
                "type": "competitor",
                "source_name": "B",
                "source_url": "https://b.test",
                "checked": "2026-12-28",
                "quote": "€30 per pack",
                "value_eur": 30,
            },
            {
                "type": "paid_demand",
                "demand_proof": "payment",
                "source_name": "Forum",
                "source_url": "https://forum.test",
                "checked": "2026-12-28",
                "quote": "We paid for this pack",
                "value_eur": 50,
            },
            {
                "type": "feasibility",
                "source_name": "Self check",
                "source_url": "https://example.test",
                "checked": "2026-12-28",
                "quote": "Python repos present",
            },
        ],
    }


def fails(issues):
    return [issue for issue in issues if issue.startswith("FAIL:")]


def warns(issues):
    return [issue for issue in issues if issue.startswith("WARN:")]


class CheckTest(unittest.TestCase):
    def test_sample_file_is_valid_and_not_enough_evidence(self):
        idea = load_idea(ROOT / "ideas" / "gpsr-packs.json")
        issues = check(idea, today=TODAY)
        self.assertEqual(fails(issues), [])
        self.assertEqual(warns(issues), [])
        result = verdict(idea)
        self.assertEqual(result["verdict"], "NOT ENOUGH EVIDENCE")
        self.assertEqual(len(result["gaps"]), 1)
        self.assertTrue(any("paid-demand" in gap for gap in result["gaps"]))

    def test_good_idea_is_a_bounded_test(self):
        idea = good_idea()
        issues = check(idea, today=TODAY)
        self.assertEqual(fails(issues), [])
        self.assertEqual(warns(issues), [])
        result = verdict(idea)
        self.assertEqual(result["verdict"], "BOUNDED TEST")
        self.assertEqual(result["gaps"], [])

    def test_two_not_found_demand_searches_drop(self):
        idea = good_idea()
        paid = idea["evidence"].pop(2)
        self.assertEqual(paid["type"], "paid_demand")
        idea["searches"] = [
            {
                "date": "2026-12-28",
                "where": "Google",
                "target": "paid_demand",
                "query": "demo buyers",
                "result": "not_found",
                "note": "",
            },
            {
                "date": "2026-12-28",
                "where": "Bing",
                "target": "paid_demand",
                "query": "demo buyers pay",
                "result": "not_found",
                "note": "",
            },
        ]
        result = verdict(idea)
        self.assertEqual(result["verdict"], "DROP")

    def test_missing_source_and_quote_fail(self):
        idea = good_idea()
        idea["evidence"][0]["source_url"] = "not-a-url"
        idea["evidence"][1]["quote"] = " "
        items = fails(check(idea, today=TODAY))
        self.assertTrue(any("source_url" in item for item in items))
        self.assertTrue(any("quote" in item for item in items))

    def test_missing_paid_demand_is_a_gap(self):
        idea = good_idea()
        idea["evidence"] = [
            item for item in idea["evidence"] if item["type"] != "paid_demand"
        ]
        result = verdict(idea)
        self.assertEqual(result["verdict"], "NOT ENOUGH EVIDENCE")
        self.assertTrue(any("paid-demand" in gap for gap in result["gaps"]))

    def test_signal_does_not_count_as_paid_demand(self):
        idea = good_idea()
        idea["evidence"][2]["demand_proof"] = "signal"
        issues = check(idea, today=TODAY)
        self.assertEqual(fails(issues), [])
        self.assertTrue(any("'signal'" in item for item in warns(issues)))
        result = verdict(idea)
        self.assertEqual(result["verdict"], "NOT ENOUGH EVIDENCE")
        self.assertTrue(any("paid-demand" in gap for gap in result["gaps"]))

    def test_missing_demand_proof_warns_and_does_not_count(self):
        idea = good_idea()
        del idea["evidence"][2]["demand_proof"]
        issues = check(idea, today=TODAY)
        self.assertEqual(fails(issues), [])
        self.assertTrue(any("does not count" in item for item in warns(issues)))
        self.assertEqual(verdict(idea)["verdict"], "NOT ENOUGH EVIDENCE")

    def test_buyer_request_needs_buyer_name(self):
        idea = good_idea()
        idea["evidence"][2] = {
            "type": "paid_demand",
            "demand_proof": "buyer_request",
            "source_name": "Forum",
            "source_url": "https://forum.test",
            "checked": "2026-12-28",
            "quote": "Can you do this audit for us?",
        }
        self.assertTrue(any("needs buyer" in item for item in fails(check(idea, today=TODAY))))
        idea["evidence"][2]["buyer"] = "Example Shop (named buyer)"
        self.assertEqual(fails(check(idea, today=TODAY)), [])
        self.assertEqual(verdict(idea)["verdict"], "BOUNDED TEST")

    def test_payment_needs_positive_amount(self):
        idea = good_idea()
        idea["evidence"][2]["value_eur"] = 0
        self.assertTrue(any("value_eur > 0" in item for item in fails(check(idea, today=TODAY))))
        del idea["evidence"][2]["value_eur"]
        self.assertTrue(any("value_eur > 0" in item for item in fails(check(idea, today=TODAY))))

    def test_price_type_counts_as_competitor_price(self):
        idea = good_idea()
        idea["evidence"][1]["type"] = "price"
        issues = check(idea, today=TODAY)
        self.assertEqual(fails(issues), [])
        self.assertEqual(verdict(idea)["verdict"], "BOUNDED TEST")

    def test_price_type_without_value_warns(self):
        idea = good_idea()
        idea["evidence"][1]["type"] = "price"
        del idea["evidence"][1]["value_eur"]
        items = fails(check(idea, today=TODAY))
        self.assertEqual(items, [])
        self.assertTrue(any("type 'price'" in item for item in warns(check(idea, today=TODAY))))
        self.assertEqual(verdict(idea)["verdict"], "NOT ENOUGH EVIDENCE")

    def test_found_search_without_evidence_warns(self):
        idea = good_idea()
        idea["evidence"] = [
            item for item in idea["evidence"] if item["type"] != "feasibility"
        ]
        idea["searches"][0]["target"] = "feasibility"
        items = warns(check(idea, today=TODAY))
        self.assertTrue(any("no matching evidence" in item for item in items))

    def test_duplicate_evidence_warns(self):
        idea = good_idea()
        idea["evidence"].append(dict(idea["evidence"][0]))
        self.assertTrue(
            any("same source_url and quote" in item for item in warns(check(idea, today=TODAY)))
        )

    def test_stale_evidence_warns(self):
        idea = good_idea()
        idea["evidence"][0]["checked"] = "2026-01-01"
        items = warns(check(idea, today=TODAY))
        self.assertTrue(any("older than" in item for item in items))
        self.assertEqual(fails(check(idea, today=TODAY)), [])

    def test_stale_search_warns(self):
        idea = good_idea()
        idea["searches"][0]["date"] = "2025-01-01"
        self.assertTrue(
            any("search again" in item for item in warns(check(idea, today=TODAY)))
        )

    def test_future_date_fails(self):
        idea = good_idea()
        idea["evidence"][0]["checked"] = "2027-01-01"
        self.assertTrue(any("future" in item for item in fails(check(idea, today=TODAY))))
        idea = good_idea()
        idea["searches"][0]["date"] = "2027-01-01"
        self.assertTrue(any("future" in item for item in fails(check(idea, today=TODAY))))

    def test_bad_slug_fails(self):
        for slug in ("../evil", "Bad Slug", "", "a/b"):
            idea = good_idea()
            idea["slug"] = slug
            self.assertTrue(
                any("slug" in item for item in fails(check(idea, today=TODAY))),
                slug,
            )

    def test_non_object_idea_fails(self):
        self.assertEqual(len(fails(check([], today=TODAY))), 1)

    def test_brief_has_verdict_and_source(self):
        idea = good_idea()
        issues = check(idea, today=TODAY)
        text = brief(idea, verdict(idea), issues)
        self.assertIn("**Verdict: BOUNDED TEST**", text)
        self.assertIn("https://a.test", text)
        self.assertIn("€20 per pack", text)

    def test_long_budget_is_a_gap(self):
        idea = good_idea()
        idea["time_budget_days"] = 60
        idea["searches"][0]["result"] = "maybe"
        result = verdict(idea)
        self.assertEqual(result["verdict"], "NOT ENOUGH EVIDENCE")
        self.assertTrue(any("30 days" in gap for gap in result["gaps"]))
        items = fails(check(idea, today=TODAY))
        self.assertTrue(any("result must be" in item for item in items))
        self.assertTrue(any("time_budget_days" in item for item in warns(check(idea, today=TODAY))))


if __name__ == "__main__":
    unittest.main()
