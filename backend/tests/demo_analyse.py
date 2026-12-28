from app.nodes import analyse_batches
from app.tools import search_jobs

postings = search_jobs.invoke(
    {"what": "data analyst", "where": "Bangalore", "country": "in", "page": 1}
)
out = analyse_batches({"postings": postings, "search_plan": {"country": "in"}, "run_notes": []})

stats = out["stats"]
print("Salary:    ", stats["salary"])
print("Top skills:", stats["skills"][:5])
print("Employers: ", stats["employers"][:3])
print("Recency:   ", stats["recency"])
print("Notes:")
for n in out["run_notes"]:
    print("  -", n)