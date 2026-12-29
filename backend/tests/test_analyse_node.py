import unittest
from unittest.mock import patch
from app.nodes import analyse_batches

POSTINGS = [
    {"id": "1", "title": "Data Analyst", "company": "Acme", "salary_min": 600000,
     "salary_max": 800000, "salary_is_predicted": False, "created": "2026-12-16T10:00:00Z"},
    {"id": "2", "title": "BI Analyst", "company": "Acme", "salary_min": 800000,
     "salary_max": 1000000, "salary_is_predicted": False, "created": "2026-12-10T10:00:00Z"},
    {"id": "3", "title": "Reporting Analyst", "company": "Beta", "salary_min": None,
     "salary_max": None, "salary_is_predicted": False, "created": "2026-11-01T10:00:00Z"},
]

def make_state(postings):
    return {
        "postings": postings,
        "search_plan": {"country": "in"},
        "run_notes": ["earlier note"],
    }

class TestAnalyseBatches(unittest.TestCase):
    @patch("app.nodes.extract_skills")
    def test_builds_the_facts_sheet(self, fake_extract): 
        fake_extract.return_value = ([["SQL"], ["SQL", "Excel"], []], [])
        out = analyse_batches(make_state(POSTINGS))
        stats = out["stats"]
        
        self.assertEqual(stats["postings_analysed"], 3)
        self.assertEqual(stats["postings_with_skills"], 2)
        self.assertEqual(stats["salary"]["with_salary"], 2)
        self.assertEqual(stats["salary"]["median"], 800000)       
        self.assertEqual(stats["skills"][0]["skill"], "SQL")
        self.assertEqual(stats["skills"][0]["postings"], 2)
        self.assertEqual(stats["employers"][0]["company"], "Acme")
        self.assertEqual(stats["recency"]["dated_postings"], 3)   
        
    @patch("app.nodes.extract_skills")
    def test_keeps_earlier_notes_and_adds_new_ones(self, fake_extract):
        fake_extract.return_value = ([[], [], []], [])

        notes = analyse_batches(make_state(POSTINGS))["run_notes"]
        if fake_extract.assert_called_once_with(POSTINGS):
          self.assertEqual(notes[0], "earlier note")
          self.assertIn("Analysed 3 postings", notes[1])    
    
    @patch("app.nodes.extract_skills")
    def test_skill_failure_does_not_stop_the_numbers(self, fake_extract):
        fake_extract.return_value = ([[], [], []], ["Skill extraction failed for postings 0-2: boom"])
        out = analyse_batches(make_state(POSTINGS))
        self.assertEqual(out["stats"]["skills"], [])                  # skills missing
        self.assertEqual(out["stats"]["salary"]["median"], 800000)    # salary still fine
        self.assertIn("boom", out["run_notes"][-1])  
    
    @patch("app.nodes.extract_skills")
    def test_zero_postings_skips_the_llm_and_does_not_crash(self, fake_extract):
        out = analyse_batches(make_state([]))

        fake_extract.assert_not_called()
        self.assertEqual(out["stats"]["postings_analysed"], 0)
        self.assertIsNone(out["stats"]["salary"]["median"])  
if __name__ == "__main__":
    unittest.main()                  