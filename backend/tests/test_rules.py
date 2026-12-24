import unittest

from app.rules import confidence, hiring_outlook
from app.schemas import Brief, HiringOutlook, Insight, Recommendations, RunNotes


def make_stats(total, dated, last_7, top_shares):
    return {
        "postings_analysed": total,
        "recency": {"dated_postings": dated, "last_7_days": last_7},
        "employers": [{"company": f"C{i}", "postings": 1, "share": s} for i, s in enumerate(top_shares)],
    }


class TestConfidence(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(confidence(30), "High")
        self.assertEqual(confidence(29), "Medium")
        self.assertEqual(confidence(10), "Medium")
        self.assertEqual(confidence(9), "Low")
        self.assertEqual(confidence(0), "Low")

    def test_widened_search_lowers_one_level(self):
        self.assertEqual(confidence(40, widened=True), "Medium")
        self.assertEqual(confidence(15, widened=True), "Low")
        self.assertEqual(confidence(5, widened=True), "Low")


class TestOutlook(unittest.TestCase):
    def test_thin_market_is_neutral_and_says_so(self):
        rating, reason = hiring_outlook(make_stats(5, 5, 5, [0.4, 0.2]))
        self.assertEqual(rating, "Competitive")
        self.assertIn("Only 5 postings", reason)

    def test_all_three_signals_means_hard_to_fill(self):
        rating, reason = hiring_outlook(make_stats(80, 60, 30, [0.05, 0.05, 0.04]))
        self.assertEqual(rating, "Hard to fill")
        self.assertIn("3 of 3", reason)

    def test_two_signals_means_competitive(self):
        rating, _ = hiring_outlook(make_stats(70, 60, 30, [0.2, 0.15, 0.1]))   # big + fresh, concentrated
        self.assertEqual(rating, "Competitive")

    def test_no_signals_means_favourable(self):
        rating, _ = hiring_outlook(make_stats(40, 40, 1, [0.2, 0.15, 0.1]))
        self.assertEqual(rating, "Favourable")


class TestBriefShape(unittest.TestCase):
    def test_a_valid_brief_builds(self):
        brief = Brief(
            summary="A test summary.",
            insights=[Insight(text="x", confidence="High", postings_count=30)],
            recommendations=Recommendations(job_title="Data Analyst", salary_band=None, top_skills=["SQL"]),
            hiring_outlook=HiringOutlook(rating="Competitive", reason="because"),
            run_notes=RunNotes(postings_analysed=30),
        )
        self.assertEqual(brief.insights[0].confidence, "High")

    def test_bad_confidence_tag_is_rejected(self):
        with self.assertRaises(Exception):
            Insight(text="x", confidence="Very high", postings_count=3)


if __name__ == "__main__":
    unittest.main()