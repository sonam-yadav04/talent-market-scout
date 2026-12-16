from app.tools import search_jobs

results = search_jobs.invoke({"what": "data analyst", "where": "Bangalore", "country": "in"})
print("Got", len(results), "postings")
for p in results[:5]:
    print(p["title"], "|", p["company"], "|", p["salary_min"], "-", p["salary_max"])