from app.analysis import count_skills, normalise_skill

print(normalise_skill("  postgres "), "|", normalise_skill("Power  BI"), "|", normalise_skill("Docker"))
# PostgreSQL | Power BI | Docker

fake = [
    ["SQL", "Python", "SQL"],        # SQL listed twice: still counts once
    ["postgres", "SQL", "Excel"],
    ["PostgreSQL", "ms excel"],
    [],                               # a posting with no skills still counts in the total
]
for row in count_skills(fake):
    print(row)
print(count_skills([]))   # must not crash: []

print(normalise_skill("PowerBI"), "|", normalise_skill("power  bi"), "|", normalise_skill("Postgres"), "|", normalise_skill("Apache  Spark"))
# Power BI | Power BI | PostgreSQL | Apache Spark

rows = count_skills([["Power BI", "SQL"], ["PowerBI", "postgres"], ["power bi"], ["PostgreSQL"]])
for r in rows:
    print(r)
# Power BI: 3 postings (0.75), PostgreSQL: 2 (0.5), SQL: 1 (0.25)