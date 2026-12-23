import unittest
from app.analysis import(
    count_skills,
    normalise_skill,
    dedupe_postings,
    recency_stats,
    salary_stats,
    top_employers
    
)
from datetime import timezone, datetime
# 1. tests dubplicate posting
class TestDedupPosting(unittest.TestCase):
    def test_removes_same_id_and_reports(self):
        postings =[
                     {"id": "1", "title": "Data Analyst", "company": "Acme", "location": "Bangalore"},
                     {"id": "1", "title": "Data Analyst", "company": "Acme", "location": "Bangalore"},  # same id
                     {"id": "2", "title": "data analyst ", "company": "ACME", "location": "Bangalore"},  # repost
                     {"id": "3", "title": "Data Analyst", "company": "Beta", "location": "Bangalore"},
        ]
        res = dedupe_postings(postings)
        self.assertEqual([p["id"] for p in res],["1","3"])
# 2.

class TestSalary(unittest.TestCase):
   def test_median_ignores_predicted_and_missing_pay(self):
        postings = [
            {"salary_min": 400000, "salary_max": 600000, "salary_is_predicted": False},   
            {"salary_min": 800000, "salary_max": 1000000, "salary_is_predicted": False},  
            {"salary_min": 600000, "salary_max": 600000, "salary_is_predicted": False},   
            {"salary_min": 700000, "salary_max": 900000, "salary_is_predicted": False},   
            {"salary_min": 300000, "salary_max": 500000, "salary_is_predicted": True},    # guessed
            {"salary_min": None, "salary_max": None, "salary_is_predicted": False},       # no pay
        ]
        stats = salary_stats(postings,country="in")
        self.assertEqual(stats["total_postings"],6)
        self.assertEqual(stats["with_salary"],4)
        self.assertEqual(stats["predicted_only"],1)
        self.assertEqual(stats["disclosure_rate"], 0.667)
        self.assertEqual(stats["median"],700000)
        
    
   def test_monthly_and_hourly_pay_become_yearly(self):
        postings = [
            {"salary_min": 600000, "salary_max": 800000, "salary_is_predicted": False},   # 700k yearly
            {"salary_min": 800000, "salary_max": 1000000, "salary_is_predicted": False},  
            {"salary_min": 30000, "salary_max": 50000, "salary_is_predicted": False},     
            {"salary_min": 400, "salary_max": 600, "salary_is_predicted": False},         
            {"salary_min": 5, "salary_max": 5, "salary_is_predicted": False},             # nonsense
        ]
        stats = salary_stats(postings, country="in")
        self.assertEqual(stats["converted_from_monthly"], 1)
        self.assertEqual(stats["converted_from_hourly"], 1)
        self.assertEqual(stats["excluded_implausible"], 1)
        self.assertEqual(stats["with_salary"], 4)
        self.assertEqual(stats["median"], 800000)  
        
   def test_empty_list_does_not_crash(self):
        stats = salary_stats([])
        self.assertIsNone(stats["median"])
        self.assertEqual(stats["disclosure_rate"], 0.0)   

class TestSkills(unittest.TestCase):
    def test_spelling_variants_become_one_name(self):
        self.assertEqual(normalise_skill("  postgres "), "PostgreSQL")
        self.assertEqual(normalise_skill("PowerBI"), "Power BI")
        self.assertEqual(normalise_skill("ms excel"), "Excel")
        self.assertEqual(normalise_skill("Apache  Spark"), "Apache Spark")  # unknown: only tidied

    def test_each_skill_counts_once_per_posting(self):
        skills_per_posting = [
            ["SQL", "Python", "SQL"],   # SQL twice, still one posting
            ["postgres", "SQL"],
            ["PostgreSQL"],
            [],                          # no skills, but still counts in the total
        ]
        rows = count_skills(skills_per_posting)
        counts = {row["skill"]: row["postings"] for row in rows}
        self.assertEqual(counts["SQL"], 2)
        self.assertEqual(counts["PostgreSQL"], 2)   # "postgres" and "PostgreSQL" merged
        self.assertEqual(counts["Python"], 1)
        self.assertEqual(rows[0]["share"], 0.5)     # 2 of 4 postings

    def test_empty_input_gives_empty_list(self):
        self.assertEqual(count_skills([]), [])
 
class TestEmployers(unittest.TestCase):
    def test_merges_names_and_skips_unknown(self):
        postings = [
            {"company": "Acme"}, {"company": "ACME "}, {"company": "Acme"},
            {"company": "Beta"},
            {"company": "Unknown"}, {"company": ""},
        ]
        rows = top_employers(postings)
        self.assertEqual(rows[0], {"company": "Acme", "postings": 3, "share": 0.5})
        self.assertEqual(rows[1]["company"], "Beta")
        self.assertEqual(len(rows), 2)

class TestRecency(unittest.TestCase):
    def test_counts_with_a_fixed_clock(self):
        now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
        postings = [
            {"created": "2026-12-16T10:00:00Z"},   # 1 day old
            {"created": "2026-12-10T10:00:00Z"},   # 7 days old
            {"created": "2026-11-20T10:00:00Z"},   # 27 days old
            {"created": "2026-10-01T10:00:00Z"},   # 77 days old
            {"created": ""},                        # no date
            {"created": "garbage"},                 # bad date
        ]
        result = recency_stats(postings, now=now)
        self.assertEqual(result["dated_postings"], 4)
        self.assertEqual(result["last_7_days"], 2)
        self.assertEqual(result["last_30_days"], 3)
        self.assertEqual(result["median_age_days"], 17.0)

    def test_empty_list_does_not_crash(self):
        self.assertIsNone(recency_stats([])["median_age_days"])


if __name__ == "__main__":
    unittest.main()        
        

             