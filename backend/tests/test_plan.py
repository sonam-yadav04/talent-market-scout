from app.nodes import plan_search

cases = [
    # Clear request, no Q&A
    {"request": {"role": "Data Analyst", "location": "Bangalore"}},
    # Ambiguous request after clarification
    {
        "request": {"role": "Engineer", "location": "Texas"},
        "questions": ["Which type of engineer?", "Which city in Texas?"],
        "answers": ["Software", "Austin"],
    },
]

for state in cases:
    print(state["request"])
    print("  ->", plan_search(state)["search_plan"])