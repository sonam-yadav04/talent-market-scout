import os
import requests
from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"

def _clean(raw:dict)->dict:
    return {
    "company": (raw.get("company") or {}).get("display_name", "Unknown"),
    "salary_is_predicted": str(raw.get("salary_is_predicted","0")) == "1",
    "description": raw.get("description", ""),
    "created": raw.get("created", ""),
    "salary_min": raw.get("salary_min"),
    "salary_max": raw.get("salary_max"),
    "salary_is_predicted": str(raw.get("salary_is_predicted", "0")) == "1",
    "url": raw.get("redirect_url", ""),
    }
    
 
#@tool wraps the function so an LLM can use it. The model never sees your code. It only sees:func_name , agr& Type , docstring
@tool
def search_jobs(what:str, where:str , country:str='in',page:int=1 )->list[dict]:
    """Search real job postings.

    Args:
        what: job title or keywords, e.g. "data analyst"
        where: city or region, e.g. "Bangalore"
        country: 2-letter country code, e.g. "in" for India, "us" for USA
        page: page number, starting at 1 (each page has up to 50 postings)
    """
    params = {
        "app_id": os.getenv("ADZUNA_APP_ID"),
        "app_key": os.getenv("ADZUNA_APP_KEY"),
        "what": what,
        "where": where,
        "results_per_page": 50,
    }
    response = requests.get(
        ADZUNA_URL.format(country=country, page=page),params=params, timeout=15
    )
    response.raise_for_status()  # stops with an error if the API says "bad request"
    return [_clean(r) for r in response.json().get("results", [])]   