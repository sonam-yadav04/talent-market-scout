from app.llm import get_llm
from app.prompts import FETCH_SYSTEM_PROMPT
from app.tools import search_jobs

plan = {
    "titles": ["Data Analyst", "Business Data Analyst", "Reporting Analyst"],
    "location": "Bangalore",
    "country": "in",
    "target_postings": 100,
    "date_range_days": 30,
}

llm = get_llm().bind_tools([search_jobs])
response = llm.invoke([
    ("system", FETCH_SYSTEM_PROMPT),
    ("human", f"Search plan: {plan}"),
])

print("Text reply:", repr(response.content))
print("Number of tool calls:", len(response.tool_calls))
for call in response.tool_calls:
    print(" ", call["name"], call["args"])