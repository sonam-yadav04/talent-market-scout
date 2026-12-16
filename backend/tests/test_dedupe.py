from app.analysis import dedupe_postings

fake = [
    {"id": "1", "title": "Data Analyst", "company": "Acme", "location": "Bangalore"},
    {"id": "1", "title": "Data Analyst", "company": "Acme", "location": "Bangalore"},       # same id
    {"id": "2", "title": "data analyst ", "company": "ACME", "location": "Bangalore"},      # repost
    {"id": "3", "title": "Data Analyst", "company": "Beta", "location": "Bangalore"},       # different company
    {"id": "", "title": "Reporting Analyst", "company": "Acme", "location": "Bangalore"},   # no id
]

result = dedupe_postings(fake)
print("Before:", len(fake), "After:", len(result))
for p in result:
    print(" ", p["id"] or "(no id)", p["title"], "|", p["company"])