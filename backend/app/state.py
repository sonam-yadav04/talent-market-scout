from typing import TypedDict

class HiringRequest(TypedDict, total=False):
    role: str
    location: str
    seniority: str
    work_mode: str
    currency: str
    additional_details: str


class SearchPlan(TypedDict):
    titles: list[str]
    location: str
    country:str
    target_postings: int
    date_range_days: int
    max_pages: int 


class Posting(TypedDict, total=False):
    id: str
    title: str
    company: str
    location: str
    description: str
    created: str
    salary_min: float | None
    salary_max: float | None
    salary_is_predicted: bool  # True = Adzuna's guess, not the employer's number
    url: str


class State(TypedDict, total=False):
    request: HiringRequest
    questions: list[str]      # clarifying questions for the user
    answers: list[str]        # the user's answers, in the same order
    search_plan: SearchPlan
    postings: list[Posting]
    retry_count: int          
    fetch_errors: list[str]   
    run_notes: list[str] 
    stats : dict        # the facts sheet: salary, skills, employers, recency
    brief: dict   # the final brief (JSON-ready)
    brief_markdown : str