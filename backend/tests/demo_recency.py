from app.analysis import recency_stats
from app.tools import search_jobs

postings = search_jobs.invoke(
    {"what": "data analyst", "where": "Bangalore", "country": "in", "page": 1, "max_days_old": 30}
)
print("Postings:", len(postings))
print(recency_stats(postings))