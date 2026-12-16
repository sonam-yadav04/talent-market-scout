from langgraph.types import interrupt
from app.llm import get_llm
from app.state import State
from app.schemas import ClarityResult,SearchPlanOutput
from app.prompts import CLARITY_SYSTEM_PROMPT,PLAN_SYSTEM_PROMPT

SUPPORTED_COUNTRIES = {"in", "us", "gb", "ca", "au", "de", "fr", "sg"}

def intake(state: State):
    """Start of the run: make sure the question/answer fields are empty."""
    return {"questions": [], "answers": []}
    
def check_clarity(state:State):
    """ask the llm whether the request is clear enough"""
    request =  state["request"]
    checker = get_llm().with_structured_output(ClarityResult)
    result = checker.invoke([
        ("system", CLARITY_SYSTEM_PROMPT),
        ("human", f"Role: {request.get('role')}\nLocation: {request.get('location')}"),
    ])
    return {"questions": [] if result.is_clear else result.questions}

def clarify(state:State):
    """ pause the graph and wait for users ans."""
    answers = interrupt({"questions":state["questions"]})
    return {"answers":answers}

def plan_search(state: State):
  pass