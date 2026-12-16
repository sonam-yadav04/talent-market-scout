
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