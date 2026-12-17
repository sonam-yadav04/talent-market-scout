from app.tools import search_jobs

args = {"what": "data analyst", "where": "Bangalore", "country": "in", "page": 1}

first = search_jobs.invoke(args)
print("First call returned", len(first), "postings\n")

second = search_jobs.invoke(args)
print("Second call returned", len(second), "postings")
print("Same data:", first == second)
for p in first[:5]:
    print(" ", p["title"], "|", p["company"], "|", p["salary_min"], "-", p["salary_max"])