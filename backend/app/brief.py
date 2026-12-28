"""Builds the brief from the facts sheet. Pure Python: no LLM calls in this file."""
from app.rules import confidence, hiring_outlook
from app.schemas import Brief, HiringOutlook, Insight, QA, Recommendations, RunNotes

CURRENCY = {"in": "₹", "us": "$", "gb": "£", "ca": "C$", "au": "A$", "de": "€", "fr": "€", "sg": "S$"}


def money(value, country: str) -> str:
    if country == "in":
        return f"₹{value / 100000:.1f} LPA"
    return f"{CURRENCY.get(country, '')}{value:,.0f} per year"


def salary_band(sal: dict, country: str) -> str | None:
    if sal["p25"] is None or sal["p75"] is None:
        return None
    if country == "in":
        return f"₹{sal['p25'] / 100000:.1f}–{sal['p75'] / 100000:.1f} LPA"
    sym = CURRENCY.get(country, "")
    return f"{sym}{sal['p25']:,.0f}–{sym}{sal['p75']:,.0f} per year"


def build_insights(stats: dict, country: str, widened: bool) -> list[Insight]:
    insights = []
    n = stats["postings_analysed"]
    text = f"{n} unique postings were analysed."
    if stats["employers"]:
        top = ", ".join(f"{e['company']} ({e['postings']})" for e in stats["employers"][:3])
        text += f" Top hiring employers: {top}."
    insights.append(Insight(text=text, confidence=confidence(n, widened), postings_count=n))

    sal = stats["salary"]
    if sal["with_salary"]:
        text = f"Median pay is {money(sal['median'], country)}"
        band = salary_band(sal, country)
        if band:
            text += f", with the middle 50% at {band}"
        text += (f". Based on the {sal['with_salary']} postings that disclose real pay "
                 f"({sal['disclosure_rate']:.0%} of all).")
        insights.append(Insight(text=text, confidence=confidence(sal["with_salary"], widened),
                                postings_count=sal["with_salary"]))
    else:
        insights.append(Insight(text="No posting disclosed real pay, so no salary figure is given.",
                                confidence="Low", postings_count=0))

    k = stats["postings_with_skills"]
    if stats["skills"]:
        top = ", ".join(f"{s['skill']} ({s['postings']} of {k}, {s['share']:.0%})" for s in stats["skills"][:3])
        insights.append(Insight(
            text=f"Most requested skills among the {k} postings that list skills: {top}.",
            confidence=confidence(k, widened), postings_count=k))
    else:
        insights.append(Insight(text="No skills could be extracted from the postings.",
                                confidence="Low", postings_count=0))

    rec = stats["recency"]
    if rec["dated_postings"]:
        insights.append(Insight(
            text=(f"{rec['last_30_days']} of {rec['dated_postings']} dated postings are from the "
                  f"last 30 days; the median posting is {rec['median_age_days']:.0f} days old."),
            confidence=confidence(rec["dated_postings"], widened),
            postings_count=rec["dated_postings"]))
    return insights


def build_brief(state: dict, summary: str, job_title: str) -> Brief:
    """Assemble the whole brief. Every number comes from the facts sheet."""
    stats, plan = state["stats"], state["search_plan"]
    country = plan["country"]
    widened = plan.get("location", "") == ""        # location was widened to nationwide

    rating, reason = hiring_outlook(stats)
    qa = [QA(question=q, answer=a) for q, a in zip(state.get("questions", []), state.get("answers", []))]

    return Brief(
        summary=summary,
        insights=build_insights(stats, country, widened),
        recommendations=Recommendations(
            job_title=job_title,
            salary_band=salary_band(stats["salary"], country),
            top_skills=[s["skill"] for s in stats["skills"][:5]],
        ),
        hiring_outlook=HiringOutlook(rating=rating, reason=reason),
        run_notes=RunNotes(
            questions_and_answers=qa,
            postings_analysed=stats["postings_analysed"],
            notes=list(state.get("run_notes", [])),
        ),
    )


def facts_for_llm(draft: Brief, titles: list[str], plan: dict) -> str:
    """The only input the LLM gets: verified sentences, never raw postings."""
    lines = [f"Searched location: {plan.get('location') or 'nationwide'}",
             f"Job title options: {titles}", "Facts:"]
    lines += [f"- {i.text} (confidence {i.confidence})" for i in draft.insights]
    lines.append(f"- Hiring outlook: {draft.hiring_outlook.rating}. {draft.hiring_outlook.reason}")
    return "\n".join(lines)


def fallback_summary(stats: dict, plan: dict, country: str) -> str:
    where = plan["location"] or "the searched country"
    text = f"{stats['postings_analysed']} postings were analysed for {plan['titles'][0]} in {where}."
    if stats["salary"]["median"]:
        text += f" Median disclosed pay is {money(stats['salary']['median'], country)}."
    if stats["skills"]:
        text += f" The most requested skill is {stats['skills'][0]['skill']}."
    return text


def to_markdown(b: Brief) -> str:
    r = b.recommendations
    lines = ["# Talent Market Brief", "", "## Summary", b.summary, "", "## Insights"]
    lines += [f"- {i.text} *(confidence: {i.confidence}; {i.postings_count} postings)*" for i in b.insights]
    lines += [
        "", "## Recommendations",
        f"- **Job title:** {r.job_title}",
        f"- **Salary band:** {r.salary_band or 'not enough disclosed pay to suggest a band'}",
        f"- **Lead the job description with:** {', '.join(r.top_skills) or 'n/a'}",
        "", "## Hiring outlook", f"**{b.hiring_outlook.rating}**: {b.hiring_outlook.reason}",
        "", "## Run notes", f"- Postings analysed: {b.run_notes.postings_analysed}",
    ]
    if b.run_notes.questions_and_answers:
        lines += [f"- Asked: {qa.question} Answer: {qa.answer}" for qa in b.run_notes.questions_and_answers]
    else:
        lines.append("- No clarifying questions were needed.")
    lines += [f"- {n}" for n in b.run_notes.notes]
    return "\n".join(lines) + "\n"