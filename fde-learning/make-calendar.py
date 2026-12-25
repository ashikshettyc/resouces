"""Builds fde-calendar.ics from the FDE plan (00-plan.html calendar).

Run:  py make-calendar.py
Then import fde-calendar.ics into a separate Google Calendar called "FDE plan"
(so the whole thing can be deleted and re-imported when dates shift).

Rules:
- Study 16:00-18:00 on workdays (Mon-Fri, minus HOLIDAYS)
- DSA 14:00-14:30 Mon/Wed/Fri
- Monday 9:15 write the week's work deliverables
- 1st and 3rd Saturdays off  -> Saturday = day off, Sunday 15:00-17:30 project block
- 2nd/4th/5th Saturday working -> Saturday 16:00-18:00 project block, Sunday = day off
"""
from datetime import date, datetime, timedelta, timezone

FIRST_DAY = date(2026, 12, 18)
HOLIDAYS = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 15), date(2027, 1, 26),
            date(2027, 4, 7), date(2027, 5, 1)}  # office list; 1 May is a 1st Saturday anyway

STUDY_NOTE = ("Work on track this week? If yes: open today's page and do task 1 first. "
              "If not: skip it, no guilt.\n"
              "No page yet? Ask Claude: \"write today's page\".\n"
              "Plan: fde-learning/00-plan.html")

UNITS = [
    ("W1", "SQL", date(2026, 12, 18), date(2026, 12, 27),
     ["Check Day 2 (JOINs) with Claude, redo anything wrong",
      "Day 3a: GROUP BY + HAVING",
      "Day 3b: NULLs + CASE",
      "Day 4a: CTEs",
      "Day 4b: window functions (rank, running total, latest row per group, % of total)"],
     ["Ship w1-client-report.sql: queries 1-5 (single table + JOINs), each with its business question",
      "Ship w1-client-report.sql: queries 6-10 (GROUP BY, windows) + review + done-when check"],
     "write \"latest row per group\" and \"% of total\" without looking anything up"),
    ("W2", "Python", date(2026, 12, 28), date(2027, 1, 10),
     ["Python setup: venv, scripts, functions, lists and dicts",
      "Files: read and write CSV, JSON, Excel; handle errors",
      "requests: call a public API, handle errors, save the JSON",
      "pandas: load, inspect, clean (types, blanks, spaces, dates)",
      "pandas: duplicates, merge, groupby, export",
      "Load pandas data into a database + 2 matplotlib charts",
      "pytest: first tests, fixtures, parametrize",
      "pytest on cleaning functions; break one on purpose and watch the test catch it",
      "Review + done-when check + ONE-MONTH CHECKPOINT: commit to the switch or not? (use your FDE friend's answers)"],
     ["Ship import_employees.py part 1: make a messy CSV, write the cleaning functions",
      "Ship import_employees.py part 2: rejects report, 2-chart summary, 5 pytest tests, README"],
     "an unfamiliar CSV becomes a clean table in under 45 min, and your tests catch a bug you add on purpose"),
    ("W3", "APIs", date(2027, 1, 11), date(2027, 1, 24),
     ["REST in practice (status codes, curl) + API keys vs OAuth2 (OAuth 2 Simplified)",
      "Pagination + rate limits: page through GitHub issues",
      "Retry with backoff on 429/5xx; idempotency keys (Stripe docs)",
      "Sync design: one-way vs two-way, updated_at cursor, upserts",
      "FastAPI basics: routes + validation (tutorial sections 1-4)",
      "FastAPI + database (tutorial sections 5-8)",
      "Webhooks: receive, verify the signature, respond fast",
      "Queue table + worker; process each event exactly once"],
     ["Ship: sync job (GitHub issues to DB), safe to re-run, retries on 429/5xx",
      "Ship: FastAPI webhook receiver + queue + worker; run the done-when tests"],
     "running the sync twice doesn't change the row count, a killed run finishes on re-run, a duplicate webhook is processed once"),
    ("W4", "Ship it", date(2027, 1, 25), date(2027, 2, 7),
     ["Shell: ssh, grep, tail -f, env vars, processes and ports",
      "Docker: Dockerfile for the W3 sync job",
      "docker compose: app + Postgres; secrets in .env, never in Git",
      "12-factor (III, V, VI, X, XI), health check, structured logs",
      "AWS: IAM basics, deploy the container (App Runner or ECS Fargate)",
      "AWS Lambda: one function on a schedule",
      "GitHub Actions: run pytest on push, then deploy",
      "Network debugging: curl -v, DNS, TLS errors, CORS, refused vs timeout"],
     ["Ship: containerise W3 with docker compose + README",
      "Ship: deployed, on a schedule, CI runs pytest before deploy"],
     "a stranger runs your repo from the README; you diagnose a broken env var, wrong port and bad DNS name from logs"),
    ("W5", "LLM APIs", date(2027, 2, 8), date(2027, 2, 14),
     ["Claude Platform 101 part 1: first API call, system prompt, tokens and cost",
      "Claude Platform 101 part 2: prompting, XML tags, JSON output",
      "Claude Platform 101 part 3: streaming, retries, caching; redo one call in Python",
      "Start ship: extractor schema + 20 fake résumés"],
     ["Ship résumé extractor: validation + retry, cost log, README"],
     "20 of 20 outputs pass validation and you can say what one call costs"),
    ("W6", "RAG", date(2027, 2, 15), date(2027, 2, 28),
     ["Embeddings + chunking on fake policy docs",
      "pgvector: store vectors, nearest-neighbour search",
      "Hybrid search (keyword + vector) + tenant_id filter",
      "Answers with citations; say \"I don't know\" when not covered",
      "Read Contextual Retrieval; improve chunking",
      "FastAPI Q&A endpoint with streaming",
      "React chat UI: input + message list",
      "React: stream tokens + show citations",
      "Tenant isolation test: never return another tenant's document"],
     ["Ship: write 10-20 fake HR policy docs + ingestion",
      "Ship: wire backend + UI; let a non-engineer try it"],
     "it refuses uncovered questions, never leaks another tenant's document, and a non-engineer uses it without help"),
    ("W7", "Agents", date(2027, 3, 1), date(2027, 3, 14),
     ["Read Building effective agents: workflow vs agent",
      "Tool-use loop with one tool, raw API",
      "Design tools: find_employee, list_overdue_tasks, headcount_by_department",
      "Two tool calls in a row; max steps",
      "Guardrails: read-only tools, confirm before write",
      "MCP quickstart: servers, tools, resources",
      "Expose the 3 tools as an MCP server",
      "LangGraph quickstart: graph, nodes, state",
      "Rebuild the assistant in LangGraph"],
     ["Ship: HR ops assistant, raw loop version",
      "Ship: MCP + LangGraph versions + README: which you'd pick for a client and why"],
     "it answers a question needing two tool calls in a row, and refuses or asks before any write"),
    ("W8", "Evals", date(2027, 3, 15), date(2027, 3, 21),
     ["Read Your AI product needs evals; write 30 eval cases for the W6 bot",
      "Code checks (citation, refusal) + LLM-as-judge",
      "Tracing: input, output, latency, cost per call",
      "Start ship: one command prints accuracy, citation rate, refusal rate, cost"],
     ["Ship: change one thing (chunk size, prompt or model), re-run, write up the winner with numbers"],
     "you show with numbers that a change made things better or worse, and cut cost without losing accuracy"),
    ("W9", "Discovery", date(2027, 3, 22), date(2027, 3, 28),
     ["The Mom Test ch. 1-3; write discovery questions",
      "Interview one NAVISHR user about a pain point (30 min)",
      "One-page problem doc with a success metric",
      "Scope of work for a 2-week POC",
      "Demo script: problem, hero workflow, results, next step"],
     ["Ship: record a 5-minute demo of the W6 bot; no dead air"],
     "someone who wasn't on the call can explain the problem back, and the demo has no dead air"),
    ("W10", "Hardening", date(2027, 3, 29), date(2027, 4, 11),
     ["Unfamiliar code: trace one request in an open-source repo; reproduce before fixing",
      "Audit W6/W7 against your production standards; list top 5 issues",
      "Fix issues 1-3",
      "Fix issues 4-5; tenant isolation + PII check",
      "SSO concepts: OIDC vs SAML",
      "Add OIDC login (Auth0 or Keycloak) to the W6 UI",
      "Monitoring + alerts; runbook (deploy, roll back, rotate a key)",
      "Concepts only: Kubernetes, Kafka, microservices"],
     ["Ship starter kit part 1: FastAPI skeleton, LLM client with retries + logging",
      "Ship starter kit part 2: eval runner, Dockerfile, CI; start a project from it in 10 min"],
     "you explain an unfamiliar repo's request flow in 30 min and start a project from your starter kit in 10"),
    ("W11", "Capstone", date(2027, 4, 12), date(2027, 4, 25),
     ["Capstone: fake client brief + discovery questions",
      "Capstone: scope of work",
      "Capstone build: data import (from starter kit)",
      "Capstone build: one integration",
      "Capstone build: AI feature",
      "Capstone: evals for the AI feature",
      "Capstone: React UI + SSO",
      "Capstone: deploy, get a live URL",
      "Capstone: handoff doc (setup, architecture, limits, next steps)",
      "Capstone: field-feedback memo"],
     ["Capstone: catch up on the build",
      "Capstone: record the 10-minute demo, live without touching code"],
     "the demo runs live without touching code and the handoff doc covers setup, architecture, limits and next steps"),
    ("W12", "Interviews", date(2027, 4, 26), date(2027, 5, 2),
     ["Mock with Claude: practical coding (parse data, call an API, 45 min)",
      "Mock: SQL on an unfamiliar schema + one DSA medium",
      "Mock: decomposition (a hospital wants X) + customer scenario",
      "Mock: project deep-dive + production story",
      "Retry your weakest format; list remaining gaps"],
     ["Ship: portfolio README linking 3 projects with demo videos"],
     "2 passed mock interviews per format"),
]

DSA_TOPICS = [  # (from date, topic, example problems)
    (date(2026, 12, 18), "linked lists", "Reverse Linked List, Merge Two Sorted Lists, Linked List Cycle, Middle of the List"),
    (date(2027, 1, 11), "hash maps + arrays", "Two Sum, Valid Anagram, Group Anagrams, Top K Frequent"),
    (date(2027, 2, 8), "two pointers + sliding window", "Valid Palindrome, 3Sum, Best Time to Buy Stock, Longest Substring Without Repeats"),
    (date(2027, 3, 8), "stacks, sorting, binary search", "Valid Parentheses, Merge Intervals prep, Binary Search, Search in Rotated Array"),
    (date(2027, 4, 5), "trees, BFS/DFS, intervals", "Max Depth, Level Order, Number of Islands, Merge Intervals"),
]

FRIEND_QUESTIONS = ("1. What does a normal week look like?\n"
                    "2. What do the interviews test? Is there a coding round?\n"
                    "3. What should I build in the first month, and how many hours a week?\n"
                    "4. Are you offering a referral, mentoring, or both?")


def saturday_off(d):  # d is a Saturday; 1st and 3rd of the month are off
    return (d.day - 1) // 7 in (0, 2)


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    out, cur = [], ""
    for ch in line:
        limit = 75 if not out else 74
        if len((cur + ch).encode("utf-8")) > limit:
            out.append(cur)
            cur = ch
        else:
            cur += ch
    out.append(cur)
    return "\r\n ".join(out)


events = []


def add(day, start, end, title, desc="", alarms=(10, 0)):
    events.append((day, start, end, title, desc, alarms))


def add_allday(day, title, desc=""):
    events.append((day, None, None, title, desc, ()))


def dsa_for(d):
    cur = DSA_TOPICS[0]
    for t in DSA_TOPICS:
        if d >= t[0]:
            cur = t
    return cur


# Study + project blocks per unit
for code, name, start, end, topics, projects, done in UNITS:
    workdays = [start + timedelta(i) for i in range((end - start).days + 1)]
    workdays = [d for d in workdays if d.weekday() < 5 and d not in HOLIDAYS]
    if len(topics) == len(workdays) - 1:
        topics = topics + [f"Review + {code} done-when check"]
    assert len(workdays) == len(topics), (code, len(workdays), len(topics))
    for i, (d, topic) in enumerate(zip(workdays, topics)):
        desc = topic + "\n\n" + STUDY_NOTE
        if i == len(topics) - 1:
            desc += f"\n\nLast weekday of {code}: also redo anything shaky without notes, write 3 lines in field-notes.md.\nDone when: {done}"
        add(d, (16, 0), (18, 0), f"📘 {code} · {topic}", desc)

    blocks = []
    d = start
    while d <= end:
        if d.weekday() == 5:
            blocks.append((d, (16, 0), (18, 0)) if not saturday_off(d) else (d + timedelta(1), (15, 0), (17, 30)))
        d += timedelta(1)
    blocks = [b for b in blocks if b[0] <= end]
    assert len(blocks) == len(projects), (code, len(blocks), len(projects))
    for (d, s, e), p in zip(blocks, projects):
        add(d, s, e, f"🛠 {code} project · {p}",
            p + "\n\nSomething that runs, saved in Git, with a README.\n"
                "Working Saturday and work is busy? Skip it, no guilt.")

# Daily rhythm: DSA, Monday deliverables, day off
d = FIRST_DAY
while d <= date(2027, 5, 2):
    wd = d.weekday()
    if wd < 5 and d not in HOLIDAYS:
        if wd in (0, 2, 4):
            _, topic, probs = dsa_for(d)
            add(d, (14, 0), (14, 30), f"🧩 DSA 30 min · {topic}",
                f"One problem. Brute force first, then hand trace, then code.\nSuggested: {probs}")
        if wd == 0:
            add(d, (9, 15), (9, 25), "📝 Write this week's work deliverables",
                "2 minutes. Study only happens if these are on track.", alarms=(0,))
    if wd == 5 and saturday_off(d):
        add_allday(d, "🌴 Day off: no learning", "Rest. Time with your wife, Meesho, whatever you like.")
    if wd == 6 and not saturday_off(d - timedelta(1)):
        add_allday(d, "🌴 Day off: no learning", "Rest. Time with your wife, Meesho, whatever you like.")
    d += timedelta(1)

add(date(2026, 12, 21), (13, 40), (13, 55), "💬 Message FDE friend: 4 questions", FRIEND_QUESTIONS, alarms=(0,))

# Write ICS
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//fde-plan//EN", "CALSCALE:GREGORIAN",
         "X-WR-CALNAME:FDE plan", "X-WR-TIMEZONE:Asia/Kolkata",
         "BEGIN:VTIMEZONE", "TZID:Asia/Kolkata", "BEGIN:STANDARD", "DTSTART:19700101T000000",
         "TZOFFSETFROM:+0530", "TZOFFSETTO:+0530", "TZNAME:IST", "END:STANDARD", "END:VTIMEZONE"]
for n, (day, s, e, title, desc, alarms) in enumerate(sorted(events, key=lambda x: (x[0], x[1] or (0, 0)))):
    lines += ["BEGIN:VEVENT", f"UID:fde-{day:%Y%m%d}-{n}@fde-plan", f"DTSTAMP:{stamp}"]
    if s is None:
        lines += [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + timedelta(1):%Y%m%d}",
                  "TRANSP:TRANSPARENT"]
    else:
        lines += [f"DTSTART;TZID=Asia/Kolkata:{day:%Y%m%d}T{s[0]:02d}{s[1]:02d}00",
                  f"DTEND;TZID=Asia/Kolkata:{day:%Y%m%d}T{e[0]:02d}{e[1]:02d}00"]
    lines += [f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(desc)}"]
    for m in alarms:
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}",
                  f"TRIGGER:-PT{m}M", "END:VALARM"]
    lines.append("END:VEVENT")
lines.append("END:VCALENDAR")

with open("fde-calendar.ics", "w", encoding="utf-8", newline="") as f:
    f.write("\r\n".join(fold(l) for l in lines) + "\r\n")
print(f"Wrote fde-calendar.ics with {len(events)} events")
