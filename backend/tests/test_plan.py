from app.nodes import plan_search

cases = [
    
    {"request": {"role": "Data Analyst", "location": "Bangalore"}},
 
    {
        "request": {"role": "Engineer", "location": "Texas"},
        "questions": ["Which type of engineer?", "Which city in Texas?"],
        "answers": ["Software", "Austin"],
    },
]

for state in cases:
    print(state["request"])
    print("  ->", plan_search(state)["search_plan"])