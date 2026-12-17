from app.llm import get_llm
from app.prompts import SKILLS_SYSTEM_PROMPT
from app.schemas import BatchSkills


def extract_skills(postings: list[dict], batch_size: int = 25) -> tuple[list[list[str]], list[str]]:
    """Ask the LLM for the skills in each posting, in batches.

    Returns (skills_per_posting, errors). The first list lines up with `postings`:
    entry i holds the skills for postings[i].
    """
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
            out = extractor.invoke([("system", SKILLS_SYSTEM_PROMPT), ("human", text)])
        except Exception as e:
            errors.append(
                f"Skill extraction failed for postings {start}-{start + len(batch) - 1}: {e}"
            )
            continue

        for item in out.postings:
            if 0 <= item.index < len(batch):
                result[start + item.index] = item.skills

    return result, errors