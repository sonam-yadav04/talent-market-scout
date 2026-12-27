from app.llm import get_llm
from app.prompts import SKILLS_SYSTEM_PROMPT
from app.schemas import BatchSkills


def _ask_llm(extractor, text: str, expected: int):
    """Ask up to 2 times. Retry on an exception,a short answer, or an all-empty answer.Returns (answer_or_None, problem_or_None)."""
    out, problem = None, None
    for _ in range(2):
       try:
          out = extractor.invoke([("system", SKILLS_SYSTEM_PROMPT), ("human", text)]) 
       except Exception as e:
           out,problem = None , f"call failed: {e}" 
           continue
       if len(out.postings) < expected:
           problem = f"model returned {len(out.postings)} of {expected} postings"
       elif not any(item.skills for item in out.postings):
            problem = "model returned no skills at all"
       else:
            return out, None
    return out, problem
   
          

def extract_skills(postings: list[dict], batch_size: int = 10) -> tuple[list[list[str]], list[str]]:
    
    extractor = get_llm().with_structured_output(BatchSkills)
    result = [[] for _ in postings]
    errors = []

    for start in range(0, len(postings), batch_size):
        batch = postings[start:start + batch_size]
        text = "\n\n".join(
            f"[{i}] {p.get('title', '')}\n{(p.get('description') or '')[:700]}"
            for i, p in enumerate(batch)
        )
        try:
            out, problem = _ask_llm(extractor, text, len(batch))
            if problem:
              errors.append( f"Skill extraction for postings {start}-{start + len(batch) - 1}: {problem}")
            if out is None:
               continue
        except Exception as e:
            errors.append( f"Skill extraction failed for postings {start}-{start + len(batch) - 1}: {e}" )
            continue

        for item in out.postings:
            if 0 <= item.index < len(batch):
                result[start + item.index] = item.skills

    return result, errors