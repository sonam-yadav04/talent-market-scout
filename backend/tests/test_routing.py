from app.graph import route_after_fetch
from app.nodes import broaden_search

few = [{"id": str(i)} for i in range(5)]
many = [{"id": str(i)} for i in range(40)]

print(route_after_fetch({"postings": many, "retry_count": 0}))   # analyse
print(route_after_fetch({"postings": few, "retry_count": 0}))    # broaden
print(route_after_fetch({"postings": few, "retry_count": 1}))    # broaden
print(route_after_fetch({"postings": few, "retry_count": 2}))    # analyse (retries used up)

plan = {"titles": ["Welder"], "location": "Hubli", "country": "in",
        "target_postings": 100, "date_range_days": 30, "max_pages": 1}
step1 = broaden_search({"search_plan": plan, "retry_count": 0, "run_notes": []})
print(step1["search_plan"]["max_pages"], step1["retry_count"])
step2 = broaden_search({"search_plan": step1["search_plan"], "retry_count": 1, "run_notes": step1["run_notes"]})
print(repr(step2["search_plan"]["location"]), step2["retry_count"])
for n in step2["run_notes"]:
    print("-", n)