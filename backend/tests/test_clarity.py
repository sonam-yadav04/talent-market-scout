from app.llm import get_llm
from app.schemas import ClarityResult
from app.prompts import CLARITY_SYSTEM_PROMPT

checker = get_llm().with_structured_output(ClarityResult)

cases = [
    {"role": "Data Analyst", "location": "Bangalore"},   # expect clear
    {"role": "Engineer", "location": "Texas"},           # expect unclear
    {"role": "Registered Nurse", "location": "Chicago"}, # expect clear
]

for case in cases:
    res= checker.invoke([
        ("system",CLARITY_SYSTEM_PROMPT),
        ("human", f"Role: {case['role']}\nLocation: {case['location']}")
    ])
    print(case)
    print("is_clear",res.is_clear)
    print("questions",res.questions)
