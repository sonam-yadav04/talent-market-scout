import unittest
from unittest.mock import patch

from app.brief import build_brief, money, salary_band, to_markdown
from app.nodes import write_brief
from app.schemas import BriefText

STATS = {
    "postings_analysed": 50, "postings_with_skills": 20,
    "salary": {"with_salary": 27, "disclosure_rate": 0.54, "median": 800000, "p25": 600000, "p75": 1300000},
    "skills": [{"skill": "SQL", "postings": 16, "share": 0.8}, {"skill": "Python", "postings": 10, "share": 0.5}],
    "employers": [{"company": "Multi Recruit", "postings": 3, "share": 0.06},
                  {"company": "Wissen", "postings": 2, "share": 0.04}],
    "recency": {"dated_postings": 50, "last_7_days": 5, "last_30_days": 30, "median_age_days": 20.0},
}


def make_state(**changes):
    state = {
        "stats": STATS,
        "search_plan": {"titles": ["Data Analyst", "BI Analyst"], "location": "Bangalore", "country": "in"},
        "questions": [], "answers": [], "run_notes": ["note one"],
    }
    state.update(changes)
    return state


class FakeWriter:
    def __init__(self, answer=None, error=None):
        self.answer, self.error = answer, error

    def invoke(self, messages):
        if self.error:
            raise self.error
        return self.answer


class FakeLLM:
    def __init__(self, writer):
        self.writer = writer

    def with_structured_output(self, schema):
        return self.writer


class TestMoney(unittest.TestCase):
    def test_indian_amounts_use_lpa(self):
        self.assertEqual(money(800000, "in"), "₹8.0 LPA")
        self.assertEqual(salary_band(STATS["salary"], "in"), "₹6.0–13.0 LPA")

    def test_no_band_without_quartiles(self):
        self.assertIsNone(salary_band({"p25": None, "p75": None}, "in"))


class TestBuildBrief(unittest.TestCase):
    def test_numbers_and_tags_come_from_the_facts_sheet(self):
        brief = build_brief(make_state(), "S", "Data Analyst")
        by_start = {i.text.split()[0]: i for i in brief.insights}
        self.assertEqual(brief.insights[0].confidence, "High")      # 50 postings
        self.assertEqual(by_start["Median"].confidence, "Medium")   # 27 postings with pay
        self.assertEqual(by_start["Most"].confidence, "Medium")     # 20 postings with skills
        self.assertIn("₹8.0 LPA", by_start["Median"].text)
        self.assertIn("16 of 20", by_start["Most"].text)
        self.assertEqual(brief.recommendations.top_skills, ["SQL", "Python"])

    def test_widened_location_lowers_confidence(self):
        plan = {"titles": ["Data Analyst"], "location": "", "country": "in"}
        brief = build_brief(make_state(search_plan=plan), "S", "Data Analyst")
        self.assertEqual(brief.insights[0].confidence, "Medium")    # was High

    def test_no_pay_data_gives_low_insight_and_no_band(self):
        stats = {**STATS, "salary": {"with_salary": 0, "disclosure_rate": 0.0,
                                     "median": None, "p25": None, "p75": None}}
        brief = build_brief(make_state(stats=stats), "S", "Data Analyst")
        self.assertIsNone(brief.recommendations.salary_band)
        self.assertEqual(brief.insights[1].confidence, "Low")

    def test_markdown_has_every_section(self):
        md = to_markdown(build_brief(make_state(), "S", "Data Analyst"))
        for heading in ("# Talent Market Brief", "## Summary", "## Insights",
                        "## Recommendations", "## Hiring outlook", "## Run notes"):
            self.assertIn(heading, md)
        self.assertIn("note one", md)


class TestWriteBriefNode(unittest.TestCase):
    @patch("app.nodes.get_llm")
    def test_uses_the_llm_summary_and_title(self, fake_get_llm):
        fake_get_llm.return_value = FakeLLM(FakeWriter(BriefText(summary="LLM summary", job_title="BI Analyst")))
        out = write_brief(make_state())
        self.assertEqual(out["brief"]["summary"], "LLM summary")
        self.assertEqual(out["brief"]["recommendations"]["job_title"], "BI Analyst")
        self.assertIn("# Talent Market Brief", out["brief_markdown"])

    @patch("app.nodes.get_llm")
    def test_title_outside_the_plan_is_replaced_and_noted(self, fake_get_llm):
        fake_get_llm.return_value = FakeLLM(FakeWriter(BriefText(summary="S", job_title="Wizard")))
        out = write_brief(make_state())
        self.assertEqual(out["brief"]["recommendations"]["job_title"], "Data Analyst")
        self.assertTrue(any("Wizard" in n for n in out["run_notes"]))

    @patch("app.nodes.get_llm")
    def test_llm_failure_falls_back_to_a_template(self, fake_get_llm):
        fake_get_llm.return_value = FakeLLM(FakeWriter(error=RuntimeError("boom")))
        out = write_brief(make_state())
        self.assertIn("50 postings were analysed", out["brief"]["summary"])
        self.assertTrue(any("boom" in n for n in out["run_notes"]))


if __name__ == "__main__":
    unittest.main()