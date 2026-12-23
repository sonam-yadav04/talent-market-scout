import unittest
from app.analysis import(
    count_skills,
    normalise_skill,
    dedupe_postings,
    recency_stats,
    salary_stats,
    top_employers
    
)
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