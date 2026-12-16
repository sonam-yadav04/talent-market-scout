from app.nodes import choose_tool_calls

plan = {
    "titles": ["Data Analyst", "Business Data Analyst", "Reporting Analyst"],
    "location": "Bangalore",
    "country": "in",
    "target_postings": 100,
    "date_range_days": 30,
}

calls, filled = choose_tool_calls(plan)

print("Total calls to run:", len(calls))
for c in calls:
    print(" ", c)
print("Titles the model skipped (filled by code):", filled)