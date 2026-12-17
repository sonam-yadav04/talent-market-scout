
import statistics
from collections import Counter
from datetime import datetime , timezone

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

# Plausible raw ranges per country: (min, max) for each unit
SALARY_RANGES = {
    "in": {"annual": (100_000, 20_000_000), "monthly": (8_000, 100_000), "hourly": (100, 2_000)},
    "us": {"annual": (15_000, 1_000_000), "monthly": (1_250, 15_000), "hourly": (8, 300)},
}
HOURS_PER_YEAR = 2080

def to_annual(value: float, country: str) -> tuple[float | None, str]:
    """Convert a raw salary to a yearly amount. Returns (annual, unit_guess); (None, 'excluded') if implausible."""
    ranges = SALARY_RANGES.get(country)
    if ranges is None:
        return value, "annual"          # unknown country: assume yearly, no conversion

    lo, hi = ranges["annual"]
    if lo <= value <= hi:
        return value, "annual"
    lo, hi = ranges["monthly"]
    if lo <= value <= hi:
        return value * 12, "monthly"
    lo, hi = ranges["hourly"]
    if lo <= value <= hi:
        return value * HOURS_PER_YEAR, "hourly"
    return None, "excluded"


def posting_salary(p: dict) -> float | None:
    """One raw salary number per posting (midpoint), or None if pay is not really disclosed."""
    if p.get("salary_is_predicted"):
        return None
    low, high = p.get("salary_min"), p.get("salary_max")
    if low is None and high is None:
        return None
    if low is None:
        return float(high)
    if high is None:
        return float(low)
    return (low + high) / 2


def salary_stats(postings: list[dict], country: str = "in") -> dict:
    """Median, middle 50% and disclosure rate, all in yearly amounts."""
    total = len(postings)
    annual_values = []
    units = {"annual": 0, "monthly": 0, "hourly": 0, "excluded": 0}

    for p in postings:
        raw = posting_salary(p)
        if raw is None:
            continue
        annual, unit = to_annual(raw, country)
        units[unit] += 1
        if annual is not None:
            annual_values.append(annual)

    predicted = sum(1 for p in postings if p.get("salary_is_predicted"))
    stats = {
        "total_postings": total,
        "with_salary": len(annual_values),
        "disclosure_rate": round(len(annual_values) / total, 3) if total else 0.0,
        "predicted_only": predicted,
        "converted_from_monthly": units["monthly"],
        "converted_from_hourly": units["hourly"],
        "excluded_implausible": units["excluded"],
        "median": None,
        "p25": None,
        "p75": None,
    }
    if annual_values:
        stats["median"] = round(statistics.median(annual_values))
    if len(annual_values) >= 4:
        q1, _, q3 = statistics.quantiles(annual_values, n=4)
        stats["p25"], stats["p75"] = round(q1), round(q3)
    return stats 

# step -4 skill counter 

_RAW_ALIASES = {
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL",
    "power bi": "Power BI", "microsoft power bi": "Power BI",
    "excel": "Excel", "ms excel": "Excel", "microsoft excel": "Excel",
    "js": "JavaScript", "javascript": "JavaScript",
    "python": "Python", "python3": "Python",
    "sql": "SQL", "mysql": "MySQL", "tableau": "Tableau",
    "ml": "Machine Learning", "machine learning": "Machine Learning",
    "aws": "AWS", "amazon web services": "AWS",
}
SKILL_ALIASES = {_norm(k): v for k, v in _RAW_ALIASES.items()}

def normalise_skill(raw: str) -> str:
    return SKILL_ALIASES.get(_norm(raw), " ".join(raw.split()))

def count_skills(skills_per_posting: list[list[str]], top_n: int = 15) -> list[dict]:
    """Count how many postings mention each skill (once per posting)."""
    counts = Counter()
    display = {}   # lowercase key -> name to show

    for skills in skills_per_posting:
        found = set()   #to get unique val
        for raw in skills:
            if not raw or not raw.strip():
                continue
            name = normalise_skill(raw)
            key = _norm(name) 
            found.add(key)
            display.setdefault(key, name)
        counts.update(found)

    total = len(skills_per_posting)
    return [
        {"skill": display[key], "postings": n, "share": round(n / total, 3)}
        for key, n in counts.most_common(top_n)
    ] 
        
def top_employers(postings: list[dict], top_n: int = 5) -> list[dict]:
    """Which companies post the most (ignores postings with no company name)."""
    counts = Counter()
    display = {}
    for p in postings:
        name = (p.get("company") or "").strip()
        if not name or name.lower() == "unknown":
            continue
        key = _norm(name)
        counts[key] += 1
        display.setdefault(key, name)

    total = len(postings)
    return [
        {"company": display[key], "postings": n, "share": round(n / total, 3)}
        for key, n in counts.most_common(top_n)
    ]


def _parse_date(text) -> datetime | None:
    """Read an ISO date like '2026-12-16T10:00:00Z'. Returns None if it can't."""
    try:
        d = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def recency_stats(postings: list[dict], now: datetime | None = None) -> dict:
    """How recent the postings are. Pass `now` in tests to get repeatable results."""
    now = now or datetime.now(timezone.utc)
    ages = []
    for p in postings:
        d = _parse_date(p.get("created"))
        if d:
            ages.append(max(0, (now - d).days))

    return {
        "dated_postings": len(ages),
        "last_7_days": sum(1 for a in ages if a <= 7),
        "last_30_days": sum(1 for a in ages if a <= 30),
        "median_age_days": statistics.median(ages) if ages else None,
    }    
    