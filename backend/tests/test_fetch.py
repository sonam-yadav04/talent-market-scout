from app.nodes import fetch_postings

state = {
    "search_plan": {
        "titles": ["Data Analyst", "Business Data Analyst"],
        "location": "Bangalore",
        "country": "in",
        "target_postings": 100,
        "date_range_days": 30,
    },
    "run_notes": [],
    "fetch_errors": [],
}

out = fetch_postings(state)
print("Postings kept:", len(out["postings"]))
print("Errors:", out["fetch_errors"])
for note in out["run_notes"]:
    print("-", note)