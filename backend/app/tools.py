import os
import requests
from dotenv import load_dotenv
from langchain_core.tools import tool
import hashlib
import json
from pathlib import Path
load_dotenv()
CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "adzuna"

def _cache_path(what: str, where: str, country: str, page: int, max_days_old: int = 0) -> Path:
    key = f"{what.strip().lower()}|{where.strip().lower()}|{country}|{page}"
    if max_days_old:
        key += f"|{max_days_old}"
    name = hashlib.md5(key.encode()).hexdigest()
    return CACHE_DIR / f"{name}.json"
     

def _fetch_page(what: str, where: str, country: str, page: int,max_days_old: int = 0) -> list[dict]:
     path = _cache_path(what, where, country, page,max_days_old)
     if path.exists():
        print(f"[cache hit] {what} | {where} | page {page}")
        return json.loads(path.read_text(encoding="utf-8"))
    
     #cache miss
     print(f"[API call] {what} | {where} | page {page}")
     params = {
        "app_id": os.getenv("ADZUNA_APP_ID"),
        "app_key": os.getenv("ADZUNA_APP_KEY"),
        "what": what,
        "results_per_page": 50,
       }
     if where:
         params["where"]=where
     if max_days_old :
          params["max_days_old"] = max_days_old    
         
     response = requests.get(ADZUNA_URL.format(country=country, page=page), params=params, timeout=15)
     response.raise_for_status()
     posting =[_clean(r)for r in response.json().get("results",[])]
     CACHE_DIR.mkdir(parents=True,exist_ok=True)
     path.write_text(json.dumps(posting),encoding='utf-8')
     return posting

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"

def _clean(raw:dict)->dict:
    return {
    "id": str(raw.get("id", "")),
    "title" : str(raw.get("title","")) ,     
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
def search_jobs(what:str, where:str , country:str='in',page:int=1,max_days_old:int=0 )->list[dict]:
    """Search real job postings.
    Args:
        what: job title or keywords, e.g. "data analyst"
        where: city or region, e.g. "Bangalore"
        country: 2-letter country code, e.g. "in" for India, "us" for USA
        page: page number, starting at 1 (each page has up to 50 postings)
    """
    return _fetch_page(what,where,country,page,max_days_old)
    # params = {
    #     "app_id": os.getenv("ADZUNA_APP_ID"),
    #     "app_key": os.getenv("ADZUNA_APP_KEY"),
    #     "what": what,
    #     "where": where,
    #     "results_per_page": 50,
    # }
    # response = requests.get(
    #     ADZUNA_URL.format(country=country, page=page),params=params, timeout=15
    # )
    # response.raise_for_status()  # stops with an error if the API says "bad request"
    # return [_clean(r) for r in response.json().get("results", [])]   