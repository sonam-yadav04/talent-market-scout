from langgraph.types import interrupt
from app.llm import get_llm
from app.state import State
from app.schemas import ClarityResult,SearchPlanOutput, BriefText
from app.tools import search_jobs
from app.prompts import CLARITY_SYSTEM_PROMPT,PLAN_SYSTEM_PROMPT, FETCH_SYSTEM_PROMPT, BRIEF_SYSTEM_PROMPT
from app.analysis import (salary_stats,recency_stats,top_employers,count_skills,dedupe_postings)
from app.extraction import extract_skills
import requests
from app.brief import build_brief ,facts_for_llm ,fallback_summary , to_markdown

SUPPORTED_COUNTRIES = {"in", "us", "gb", "ca", "au", "de", "fr", "sg"}

def intake(state: State):
     return {
        "questions": [],
        "answers": [],
        "retry_count": 0,
        "fetch_errors": [],
        "run_notes": [],
     }
    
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
    # human - in loop concept
    answers = interrupt({"questions":state["questions"]})
    return {"answers":answers}

def plan_search(state: State):
    """Use the LLM to turn the request and answers into a search plan."""
    request = state["request"]
    questions = state.get("questions", [])
    answers = state.get("answers", [])

    qa_text = "\n".join(f"Q: {q}\nA: {a}" for q, a in zip(questions, answers))
    human = f"Role: {request.get('role')}\nLocation: {request.get('location')}"
    if qa_text:
        human += f"\n\nClarifying questions and answers:\n{qa_text}"

    planner = get_llm().with_structured_output(SearchPlanOutput)
    result = planner.invoke([("system", PLAN_SYSTEM_PROMPT), ("human", human)])

    country = result.country.strip().lower()
    if country not in SUPPORTED_COUNTRIES:
        country = "in"  # safe fallback; we will log this in the run notes later

    return {
        "search_plan": {
            "titles": result.titles,
            "location": result.location,
            "country": country,
            "target_postings": 100,
            "date_range_days": 30,
            "max_pages": 1
        }
    }
    
def choose_tool_calls(plan: dict) -> tuple[list[dict], list[str]]:
    """Ask the model for search_jobs calls, then add any title it skipped. Returns (calls, filled_titles)."""
    llm = get_llm().bind_tools([search_jobs])
    resp= llm.invoke([
         ("system", FETCH_SYSTEM_PROMPT),
        ("human", f"Search plan: {plan}"),
    ]) 
    
    calls = [{**c["args"], "where":plan["location"],"country":plan["country"],"max_days_old": plan.get("date_range_days", 0) }
             for c in resp.tool_calls if c["name"]=="search_jobs"]
    
    # covered -set of titles the model already searched for.   
    covered = {(c.get("what", "").strip().lower(), c.get("page", 1)) for c in calls}
    filled = []
    for title in plan["titles"]:
        for page in range(1, plan.get("max_pages", 1) + 1):
           if(title.strip().lower(),page) not in covered:
              calls.append({
                 "what": title,
                 "where": plan["location"],
                 "country": plan["country"],
                 "page": page,
                 "max_days_old": plan.get("date_range_days", 0)})
              filled.append(f"{title} (page {page})")
  
    return calls , filled

def fetch_postings(state: State):
    """Run the model-chosen searches, survive failures, and remove duplicates."""
    plan = state["search_plan"]
    calls, filled = choose_tool_calls(plan)

    notes = list(state.get("run_notes", []))
    errors = list(state.get("fetch_errors", []))
    if filled:
        notes.append(f"Model skipped {len(filled)} title(s); added by code: {', '.join(filled)}")

    fetched = list(state.get("postings", []))  # keep earlier results after a broaden
    for call in calls:
        try:
            fetched.extend(search_jobs.invoke(call))
        except requests.RequestException as e:
            errors.append(f"Search for '{call.get('what')}' failed: {e}")

    unique = dedupe_postings(fetched)
    notes.append(
        f"Fetched {len(fetched)} postings, {len(fetched) - len(unique)} duplicates removed, "
        f"{len(unique)} kept"
    )

    return {"postings": unique, "fetch_errors": errors, "run_notes": notes} 
   
#brodaning search if a few result returned in first call - retry and tool_calling
def broaden_search(state:State):
    """widden the search"""
    plan = dict(state["search_plan"])
    attempt = state.get("retry_count",0)+1
    notes = list(state.get("run_notes",[]))
    if attempt == 1:
        plan["max_pages"] = 2
        plan["date_range_days"] = 90
        notes.append( "Too few postings: widened the date range from 30 to 90 days and fetched "
                     "A second page per title (retry 1)")
    else:
        old_location = plan["location"] or "nationwide"
        plan["location"] = ""
        notes.append(
            f"Still too few postings: widened location from '{old_location}' to "
            "nationwide (retry 2). Results are no longer limited to the requested location."
        )
    return {"search_plan": plan, "retry_count": attempt, "run_notes": notes}    
        
# batching - all the analysis work together and creating notes 

def analyse_batches(state:State):
     """Turn the postings into one facts sheet (stats). The LLM reads, Python counts."""
     postings = state.get("postings",[]) 
     country = state.get("search_plan",{}).get("country","in")
     notes = list(state.get("run_notes",[]))  
     
     # LLM half only run it if there is something
     
     if postings:
         skills_per_postings, errors = extract_skills(postings)
     else:
         skills_per_postings, errors = [],[]
    # py half -: extract numbers     
     salary = salary_stats(postings,country)    
     stats = {
            "postings_analysed": len(postings),
            "postings_with_skills":sum(1 for s in skills_per_postings if s),
            "salary" : salary,
             "skills" : count_skills(skills_per_postings),
             "employers" : top_employers(postings),
             "recency" : recency_stats(postings)
     }
     
     if postings and stats["postings_with_skills"] == 0:
        notes.append("Warning: no skills could be extracted; the skills section is unreliable")
        
     notes.append(
        f"Analysed {len(postings)} postings; real salary in {salary['with_salary']} "
        f"({salary['disclosure_rate']:.0%}); skills found in {stats['postings_with_skills']}"
     )
     
     if salary["converted_from_monthly"] or salary["converted_from_hourly"]:
        notes.append(
            f"Salary units guessed from the size of the number: "
            f"{salary['converted_from_monthly']} monthly and "
            f"{salary['converted_from_hourly']} hourly converted to yearly" 
        )
         
     if salary["excluded_implausible"]: 
        notes.append(f"{salary['excluded_implausible']} salary values looked implausible and were excluded")
     notes.extend(errors) 
        
     return {"stats": stats, "run_notes": notes} 
 
def write_brief(state: State):   
    """Build the brief in Python, then let the LLM write only the summary and pick the title."""
    plan = state["search_plan"]
    stats = state["stats"]
    titles = plan["titles"]
    notes = list(state.get("run_notes", []))
    
    draft = build_brief({**state, "run_notes": notes}, summary="", job_title=titles[0])
    try:
      writer = get_llm().with_structured_output(BriefText)
      text = writer.invoke([
            ("system", BRIEF_SYSTEM_PROMPT),
            ("human", facts_for_llm(draft, titles, plan)),
        ])
      summary, job_title = text.summary, text.job_title
      if job_title not in titles:
            notes.append(f"Model suggested the title '{job_title}', which is not in the search plan; used '{titles[0]}'")
            job_title = titles[0]
    except Exception as e: 
        summary = fallback_summary(stats, plan, plan["country"])  
        job_title = titles[0] 
        notes.append(f"summary came from a template because the llm call failed:{str(e)[:150]}")
    
    brief = build_brief({**state, "run_notes": notes}, summary, job_title)
    return {"brief": brief.model_dump(), "brief_markdown": to_markdown(brief), "run_notes": notes}     
         
         
        
    
             
            
     