from app.analysis import salary_stats
from app.tools import search_jobs

# 1. Fake data with a known answer
fake = [
    {"salary_min": 400000, "salary_max": 600000, "salary_is_predicted": False},   # 500000
    {"salary_min": 800000, "salary_max": 1000000, "salary_is_predicted": False},  # 900000
    {"salary_min": 600000, "salary_max": 600000, "salary_is_predicted": False},   # 600000
    {"salary_min": 700000, "salary_max": 900000, "salary_is_predicted": False},   # 800000
    {"salary_min": 300000, "salary_max": 500000, "salary_is_predicted": True},    # predicted: ignored
    {"salary_min": None, "salary_max": None, "salary_is_predicted": False},       # no pay
]
print(salary_stats(fake))
# expect: total 6, with_salary 4, disclosure_rate 0.667, predicted_only 1, median 700000

print(salary_stats([]))   # must not crash

# 2. Real cached data (no new API call if already cached)
real = search_jobs.invoke({"what": "data analyst", "where": "Bangalore", "country": "in", "page": 1})
print(salary_stats(real))

values = sorted(p["salary_min"] for p in real if p["salary_min"])
print("Smallest salary_min values:", values[:5])
print("Largest salary_min values:", values[-5:])