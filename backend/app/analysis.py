
import statistics
def _norm(text:str)->str:
    return "".join((text or "").lower().split())

def dedupe_postings(postings:list[dict])->list[dict]:
    """Remove duplicate postings. Keeps the first one seen."""
    seen_ids = set()
    seen_content = set()
    unique =[]
    for p in postings:
        posting_id = p.get("id","")
        content_key=(_norm(p.get("title")),_norm(p.get("company")),_norm(p.get("location")))
        
        if posting_id and posting_id in seen_ids:
           continue
        if content_key in seen_content:
            continue
        if posting_id:
            seen_ids.add(posting_id)
        seen_content.add(content_key)
        unique.append(p)

    return unique 

def posting_salary(p:dict)->float | None:
    if p.get("salary is predicted"):
        return None
    low , high = p.get("salary_min"),p.get("salary_max")
    if not low and not high:
        return None
    if not low:
        return high
    if not high:
        return low
    return low+high//2

def salary_stats(postings:list[dict])->dict: 
    #median and quartile
    total = len(postings)
    val = [v for p in postings if( v:= posting_salary(p) is not None)]
    predicted = sum(1 for p in postings if p.get("salary_is_predicted")) 
    stats ={
        "total_postings": total,
        "with_salary" : len(val),
        "disclosure_rate": round(len(val) / total, 3) if total else 0.0,
        "predicted_only":predicted,
        "median":None,
        "p75":None,
        "p25":None
    }
    
    if val:
        stats["median"]=round(statistics.median(val))
    if len(val) >= 4:
        q1, _, q3 = statistics.quantiles(val, n=4)
        stats["p25"], stats["p75"] = round(q1), round(q3)   
    return stats     
        
    
    