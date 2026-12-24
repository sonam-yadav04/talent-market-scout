"""Judgements made from numbers: confidence tags and the hiring outlook. 
   analysis.py measures. This file decides what the measurements mean."""
   
# Confidence: postings behind an insight
HIGH_MIN = 30
MEDIUM_MIN = 10


# Hiring outlook: demand signals
THIN_MARKET = 10        # fewer postings than this: we cannot read the market
BIG_MARKET = 60         # at least this many postings counts as high volume
FRESH_SHARE = 0.4       # share of postings from the last 7 days
SPREAD_SHARE = 0.3      # top 3 employers holding less than this = many competitors

_DOWNGRADE = {"High": "Medium", "Medium": "Low", "Low": "Low"}

def confidence(n_postings: int, widened: bool = False) -> str:
    """High / Medium / Low from the number of postings behind an insight."""
    if n_postings >= HIGH_MIN:
        level = "High"
    elif n_postings >= MEDIUM_MIN:
        level = "Medium"
    else:
        level = "Low"
    return _DOWNGRADE[level] if widened else level

def hiring_outlook(stats: dict) -> tuple[str, str]:
    """Return (rating, one-line reason) from demand signals in the facts sheet."""
    total = stats["postings_analysed"]
    if total < THIN_MARKET:
        return "Competitive", (
            f"Only {total} postings were found, so the market signal is weak; "
            "treated as neutral."
        )

    points = 0
    facts = []
    
    if total >= BIG_MARKET:
        points += 1
        facts.append(f"{total} open postings")

    recency = stats["recency"]
    if recency["dated_postings"]:
        fresh = recency["last_7_days"] / recency["dated_postings"]
        if fresh >= FRESH_SHARE:
            points += 1
            facts.append(f"{fresh:.0%} of postings are from the last 7 days")

    top3 = sum(e["share"] for e in stats["employers"][:3])
    if top3 < SPREAD_SHARE:
        points += 1
        facts.append("hiring is spread across many employers")
    
    rating = "Favourable" if points <= 1 else "Competitive" if points == 2 else "Hard to fill"
    detail = "; ".join(facts) if facts else "small market with little recent hiring"
    return rating, f"{points} of 3 demand signals: {detail}."    
   