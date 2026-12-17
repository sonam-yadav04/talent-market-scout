from datetime import datetime, timezone

from app.analysis import recency_stats, top_employers

fake_jobs = [
    {"company": "Acme"}, {"company": "ACME "}, {"company": "Acme"},
    {"company": "Beta"},
    {"company": "Unknown"}, {"company": ""},
]
for row in top_employers(fake_jobs):
    print(row)
# {'company': 'Acme', 'postings': 3, 'share': 0.5}
# {'company': 'Beta', 'postings': 1, 'share': 0.167}

now = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
dated = [
    {"created": "2026-12-16T10:00:00Z"},   # 1 day old
    {"created": "2026-12-10T10:00:00Z"},   # 7 days old
    {"created": "2026-11-20T10:00:00Z"},   # 27 days old
    {"created": "2026-10-01T10:00:00Z"},   # 77 days old
    {"created": ""},                        # no date
    {"created": "garbage"},                 # bad date
]
print(recency_stats(dated, now=now))
# {'dated_postings': 4, 'last_7_days': 2, 'last_30_days': 3, 'median_age_days': 17.0}
print(recency_stats([]))   # must not crash