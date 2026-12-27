import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import tools
from app.nodes import broaden_search, choose_tool_calls

class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {"results": [{"id": 1, "title": "Data Analyst"}]}


class TestDateFilterInTool(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = patch.object(tools, "CACHE_DIR", Path(tmp.name))   # a throwaway cache folder
        patcher.start()
        self.addCleanup(patcher.stop)

    @patch("app.tools.requests.get", return_value=FakeResponse())
    def test_days_are_sent_to_adzuna(self, fake_get):
        tools.search_jobs.invoke({"what": "x", "where": "y", "country": "in", "page": 1, "max_days_old": 30})
        self.assertEqual(fake_get.call_args.kwargs["params"]["max_days_old"], 30)

    @patch("app.tools.requests.get", return_value=FakeResponse())
    def test_no_days_means_no_filter_is_sent(self, fake_get):
        tools.search_jobs.invoke({"what": "x", "where": "y", "country": "in", "page": 1})
        self.assertNotIn("max_days_old", fake_get.call_args.kwargs["params"])

    @patch("app.tools.requests.get", return_value=FakeResponse())
    def test_same_search_is_cached_but_different_days_is_not(self, fake_get):
        args = {"what": "x", "where": "y", "country": "in", "page": 1}
        tools.search_jobs.invoke({**args, "max_days_old": 30})
        tools.search_jobs.invoke({**args, "max_days_old": 30})   # cache hit
        self.assertEqual(fake_get.call_count, 1)
        tools.search_jobs.invoke({**args, "max_days_old": 90})   # different key: real call
        self.assertEqual(fake_get.call_count, 2)


class FakeBound:
    def __init__(self, tool_calls):
        self.tool_calls = tool_calls

    def invoke(self, messages):
        return self


class FakeLLM:
    def __init__(self, tool_calls):
        self.tool_calls = tool_calls

    def bind_tools(self, tools):
        return FakeBound(self.tool_calls)


PLAN = {"titles": ["Data Analyst", "BI Analyst"], "location": "Bangalore", "country": "in",
        "target_postings": 100, "date_range_days": 30, "max_pages": 1}


class TestPlanForcesTheDateRange(unittest.TestCase):
    @patch("app.nodes.get_llm")
    def test_model_value_is_overridden_and_filled_calls_get_it_too(self, fake_get_llm):
        model_call = {"name": "search_jobs", "args": {"what": "Data Analyst", "page": 1, "max_days_old": 999}}
        fake_get_llm.return_value = FakeLLM([model_call])

        calls, filled = choose_tool_calls(PLAN)

        self.assertEqual(len(calls), 2)
        self.assertTrue(all(c["max_days_old"] == 30 for c in calls))
        self.assertEqual(filled, ["BI Analyst (page 1)"])


class TestBroadenWidensDates(unittest.TestCase):
    def test_retry_one_widens_to_90_days(self):
        out = broaden_search({"search_plan": dict(PLAN), "retry_count": 0, "run_notes": []})
        self.assertEqual(out["search_plan"]["date_range_days"], 90)
        self.assertEqual(out["search_plan"]["max_pages"], 2)
        self.assertEqual(out["search_plan"]["location"], "Bangalore")   # location unchanged
        self.assertIn("90 days", out["run_notes"][0])


if __name__ == "__main__":
    unittest.main()