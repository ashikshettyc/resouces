# Production standards: what "good" looks like

This is written like a senior engineer who has run production systems at payments and big-tech scale (Stripe, Razorpay, Amazon, Google) mentoring a team lead. It doesn't depend on any AI's memory. Read it yourself, or hand it to any AI model with the words "hold our code to these standards".

The visual companion is `00-what-production-systems-have.html` (open it in a browser).

---

## Part A: How a production engineer thinks

Learn these ten habits first. Every rule further down comes from one of them.

1. **Everything fails, so design the failure path first.** Servers restart, networks drop, people double-click, providers time out. A senior engineer's first question isn't "does it work?" but "what happens when it half-works?".
2. **The database is the last line of defence.** Code has bugs, so the database itself must refuse impossible data: a missing link, a duplicate, a negative amount, an unknown status. Rules that live only in code will eventually be broken.
3. **Retries are guaranteed, so every action must be safe to repeat.** Phones retry, browsers retry, queues retry. "Exactly once" is a myth. Real systems do "at least once" plus making the action idempotent: doing it twice has the same effect as doing it once.
4. **If you can't see it, you can't run it.** Every feature ships with a way to know it's broken (logs, a metric, an alert) before a customer phones you.
5. **Make changes small and reversible.** Every deploy, migration and data fix should have an undo. "Add new, switch over, remove old later" beats "change in place".
6. **Keep the blast radius small.** When something breaks, how many people are hurt? One company, not all companies. One feature, not the whole page. One job, not the whole queue.
7. **Give least privilege, and check every time.** Every request proves who it is, what it may do, and which company's data it may touch. That holds on every endpoint, for every ID the user sends.
8. **Measure before you optimise.** No caching or rewriting on a hunch. Find the slow thing with numbers, fix that, measure again.
9. **Choose boring technology.** Postgres, Redis, a queue and S3 run most of the world's businesses. A new tool must earn its place.
10. **Write decisions down.** A design doc or decision record answers "why is it like this?" two years later, when nobody remembers.

---

## Part B: The standards, area by area

Each area has four parts:
- **Standard**: what must be true.
- **Why**: the failure it prevents.
- **How the big companies do it.**
- **Red flags**: things you can spot without reading code. Ask about these.

### 1. Requirements and design

**Standard**
- Every module has a short written requirements doc covering who uses it, what they do, the business rules, and what is out of scope.
- Every non-trivial feature has a design doc before coding. It covers the problem, two or three options with trade-offs, the chosen option, the data model, the APIs, the failure cases, and the rollout and undo plan.
- Non-functional targets are written down: uptime, response time (p95), expected data size, and how much data you can lose after a disaster (RPO) and how fast you recover (RTO).

**Why:** without written rules, every developer builds their own version, edge cases are found by customers, and nobody can say whether the system is fast or reliable enough.

**Big companies:** Amazon writes a "PR/FAQ" (a press release and FAQ, written before building) and then design docs. Google design docs are reviewed by senior engineers before any code. Stripe writes API design reviews for every public endpoint.

**Red flags:** "the code is the spec". Nobody can say how many records the module will hold in a year. Nobody can say who is allowed to approve a payment.

### 2. API design

**Standard**
- URLs name things (nouns); HTTP methods name actions. GET only reads; it never changes data.
- Every input is validated at the edge: types, lengths, ranges, allowed values. Unknown fields are rejected.
- There's one error shape for the whole app, and the status code matches the meaning:
  - 400: bad input.
  - 401: not logged in.
  - 403: not allowed.
  - 404: doesn't exist, or belongs to another company (never reveal which).
  - 409: conflicts with the current state.
  - 422: valid shape but breaks a business rule.
  - 429: too many requests.
  - 500: our bug.

  Internal error text never reaches the user.
- Every list is paged with a hard maximum page size. Filtering and sorting happen on the server.
- Every request that causes an action (pay, approve, enrol, send) is idempotent: a repeat of the same request returns the first result instead of acting twice.
- Every request has a size limit and a time limit.
- The API is documented automatically (OpenAPI/Swagger), and the documentation matches reality.
- Changes are backward compatible: add fields, never rename or remove them in place.

**Why:**
- Missing validation means garbage in the database.
- Missing paging means a page that times out once data grows.
- Missing idempotency means double charges.
- Leaked internal errors hand attackers a map of your system.

**Big companies:** Stripe's public API accepts an `Idempotency-Key` header on every POST. It stores the key with the response for 24 hours, and a repeat returns the stored response. Google's API design guide fixes the naming, paging (page tokens) and error format for every team.

**Red flags:**
- A list endpoint with no limit.
- An approve or pay button that can be clicked twice.
- Error messages that mention table or column names.
- The frontend calling a URL the backend doesn't have.
- A route that works with GET and changes data.

### 3. Data layer

**Standard**
- **Constraints:**
  - foreign keys on every link;
  - NOT NULL wherever a value is required;
  - UNIQUE wherever duplicates are wrong;
  - CHECK constraints for allowed statuses and for amounts of zero or more.
- **Indexes** match the real queries. Every foreign key used for lookups has an index. Every frequent filter has one, and composite indexes are used where queries filter on several columns.
- **Transactions:** any action that writes more than one row is all-or-nothing.
- **Concurrency:** where two people can change the same thing, either lock the row while changing it ("select for update", pessimistic) or keep a version number and refuse stale writes (optimistic).
- **Money** is stored exactly, as integer paise or a fixed decimal like (12,2). Never floating point. Never an unbounded decimal.
- **Migrations:** every schema change is a new, versioned file. Never edit an old one. Auto-sync is off everywhere except a throwaway database.
- **History:** soft delete for business records. Created/updated by and at on every table. Deleted rows never leak into lists or totals.
- **Query shape:** no N+1 queries. Related data is fetched in one query or one batched query, never one query per row.
- **Connections** are pooled with a sensible maximum.
- **Backups** are automatic, stored separately from user files, encrypted, and restored as a test on a schedule. A backup that has never been restored isn't a backup.

**Why:** data bugs are the most expensive kind. A code bug is fixed by a deploy; corrupted data must be found, explained and repaired row by row, often with money or legal consequences.

**Big companies:** Amazon and Google push correctness into the storage layer with constraints, conditional writes ("only update if version = 7") and transactions. Razorpay and Stripe never edit a balance. They write ledger entries (see area 5).

**Red flags:**
- Statuses stored as free text.
- "We check that in the code."
- A page that gets slower every month.
- Totals updated with `total = total + amount`, with no lock and no ledger.
- Anyone running manual UPDATEs on live.

### 4. Security

**Standard**
- **Authentication:**
  - passwords hashed with a slow hash (bcrypt or argon2);
  - short-lived access tokens with a refresh;
  - tokens die when the password changes or the user is disabled;
  - lockout after repeated failures;
  - two-step login for admins.
- **Authorisation:**
  - every route declares the permission it needs;
  - a user can never grant permissions they don't have themselves.
- **Tenant isolation:**
  - every ID that comes from the user is checked against the caller's company before use;
  - ideally the database enforces it too (row-level security), so a forgotten WHERE can't leak data;
  - every table holding company data either has a company column or is only reachable through a parent that has one, checked on every path.
- **Secrets** live in a secret store, never in git, files on disk or logs. Logs redact passwords, tokens and OTPs.
- **Browser protection:**
  - CORS allows only your own sites;
  - security headers are set;
  - cookies are HttpOnly and Secure.
- **Injection:** queries are parameterised, output is escaped, and uploads are checked for type and size and stored privately.
- **Supply chain:** dependency alerts are on (Dependabot / npm audit), and critical ones are fixed within days.
- **Audit:** sensitive actions (money, roles, deletes, exports) are logged in an append-only trail.

**Why:** one tenant-isolation bug in a multi-company product means every customer's data is exposed. That's a company-ending event, not a bug ticket.

**Big companies:** least privilege everywhere, mandatory two-step login, secrets in a vault (AWS Secrets Manager / Parameter Store, HashiCorp Vault), regular outside penetration tests, and "deny by default" (a new route is closed until someone opens it).

**Red flags:**
- An endpoint that takes an ID and loads the record without checking the company.
- A table of company data with no company column.
- A `.env` file with live keys on a laptop.
- CORS set to "allow all".
- A default admin password.

### 5. Business correctness (state, money, rules)

**Standard**
- **State machines:**
  - every status field has a written map of legal moves;
  - the code refuses illegal moves with a 409 or 422;
  - the database refuses unknown values.
- **Invariants** (rules that must always hold, like "paid never exceeds due" or "a candidate belongs to exactly one active batch") are enforced in one place, inside the same transaction as the write.
- **Idempotent side effects:** approving, paying, enrolling, sending. A repeat is detected and does nothing.
- **Money uses a ledger:**
  - every movement is a new, never-edited row (who, what, how much, why, linked to the cause);
  - balances are computed from the rows, or cached but provably equal to them;
  - corrections are new reversing rows, never edits.
- **Reconciliation:** a scheduled check compares your records against the outside truth (bank statement, receipts) and flags differences.

**Why:** "approve twice and the total counts twice" is exactly the bug that loses money and trust. Payment companies are built around making it impossible.

**Big companies:**
- Stripe and Razorpay use double-entry ledgers: every rupee leaves one account and enters another, and the sum is always zero.
- Their idempotency keys are stored with the request fingerprint.
- Webhooks are signed, retried with backoff, and the receiver de-duplicates by event ID.
- Daily reconciliation against bank files.

**Red flags:**
- `balance = balance + x` in code.
- A status that can be set to anything through one update endpoint.
- Approval endpoints that don't check the current status first.
- No history of who changed an amount.

### 6. Async work and jobs

**Standard**
- Anything slow (email, PDF, export, bulk import, third-party calls) goes through a queue. The user's request returns quickly.
- Jobs retry with growing gaps (exponential backoff) and a maximum number of attempts. Jobs that keep failing go to a dead-letter list that a human looks at.
- Jobs are idempotent, because a job can run twice when a worker crashes mid-job.
- Workers run in their own process, so heavy jobs never slow user requests.
- Scheduled jobs run exactly once even with several servers, using a lock or a single scheduler.
- **Transactional outbox:** when saving data must also trigger a message, write the message to an "outbox" table in the same transaction, and have a worker publish it. That way you never get "saved but not sent" or "sent but not saved".
- The trace ID and company ID travel inside the job.

**Why:** without these you get emails that silently never arrive, duplicate reminders, exports that freeze the app for everyone, and failures you can't trace back to their cause.

**Big companies:** Amazon SQS plus dead-letter queues, Kafka for event streams, the outbox pattern for every "save and notify" flow, and alarms on queue depth and on the age of the oldest message.

**Red flags:**
- Emails sent inside the request.
- "Sometimes people get the reminder twice."
- Nobody knows how many jobs failed yesterday.
- A big export makes the app slow for everyone.

### 7. Performance and scale

**Standard**
- Back-of-envelope numbers are known: users, requests per second at peak, rows per table per year, storage per year.
- Servers are stateless (nothing per-user kept in memory), so you can run two or more copies behind a load balancer.
- Hot, rarely changing data (permissions, settings) is cached with a short expiry and a clear rule for when to clear it.
- Big files go straight from the browser to storage using short-lived signed links. They never pass through the app server.
- Slow queries are tracked (pg_stat_statements plus a slow-query log). Load is tested (k6) before big launches.
- Reports and exports can move to a read copy of the database when needed.

**Why:** systems rarely fall over from one thing. They slow down gradually until a busy day pushes them over.

**Big companies:** capacity planning every quarter, load tests before every big event (Swiggy before New Year's Eve, Flipkart before Big Billion Days), autoscaling, CDNs, caches in front of everything hot, and "graceful degradation" (switch off non-essential features under load).

**Red flags:**
- "It's fine with our test data."
- Uploads that go through the server.
- The same lookup on every request.
- Nobody knows the slowest query.

### 8. Reliability and resilience

**Standard**
- **Health checks:** "alive" (the process runs) and "ready" (it can reach the database and Redis), plus the running version.
- **Timeouts** on every outside call, and an overall time limit per request.
- **Retries** only for safe operations, with backoff and jitter (random spacing).
- **Circuit breakers** for flaky dependencies: after repeated failures, stop calling for a short while.
- **Graceful shutdown:** on restart, stop taking new requests, finish the ones in flight, let jobs finish, close connections.
- **Redundancy:** no single point of failure for anything important. At least two app copies, and a database with a standby or point-in-time recovery.
- **Graceful degradation:** if the notification system is down, the rest of the page still works.
- **Disaster recovery:** RPO and RTO are written down, and the recovery steps are practised.

**Why:** every dependency will fail at some point. The question is whether one failure becomes a total outage.

**Big companies:** Amazon designs for whole-datacentre failure (multiple availability zones). Netflix deliberately kills servers in production (Chaos Monkey) to prove the system survives. Google SRE uses "error budgets": if you've used your allowed downtime, new launches stop until reliability is fixed.

**Red flags:**
- Every deploy logs people out or loses a save.
- One slow email provider makes the whole app slow.
- One server.
- Nobody has ever restored a backup.

### 9. Observability

**Standard**
- **Logs:**
  - structured JSON with a request ID, user, company and version;
  - shipped to one central searchable place;
  - kept long enough (30–90 days);
  - no secrets in them.
- **Metrics:** for every endpoint, the RED numbers (Rate, Errors, Duration). For every machine and queue, the USE numbers (Utilisation, Saturation, Errors). Shown on dashboards.
- **Traces:** OpenTelemetry spans show where the time went in one request, across services and queues.
- **Error tracking:** every unexpected error is grouped, with stack, user, company and release (Sentry/GlitchTip).
- **Alerts** go on symptoms users feel (error rate up, latency up, site down, queue backing up, disk filling), with an owner and a runbook link. No alert without an action.
- An outside uptime check every minute.

**Why:** without this, you learn about problems from angry customers, and you debug by guessing.

**Big companies:** Google SRE's "four golden signals" (latency, traffic, errors, saturation), alerting on SLOs, and on-call rotations with runbooks and blameless postmortems.

**Red flags:**
- Debugging means SSH-ing into the server and searching files.
- Nobody knows today's error rate.
- Alerts nobody acts on, or no alerts at all.

### 10. Testing

**Standard**
- **The test pyramid:**
  - many fast unit tests for business rules (state machines, money maths, permissions);
  - fewer integration tests on a real database (queries, constraints, company isolation);
  - a few end-to-end browser tests for the main journeys.
- Every bug fix comes with a test that would have caught it.
- The highest-risk rules always have tests: company isolation, permissions, money, state transitions.
- Tests run automatically on every pull request, and red blocks the merge.

**Why:** without tests, every change is a gamble, and people stop refactoring because they're afraid to touch anything.

**Big companies:** Google won't merge code without tests and review. Stripe runs its money paths against a real ledger in tests. Amazon uses canary deploys (a small slice of traffic first) as a final "test in production" with automatic rollback.

**Red flags:**
- "We tested it manually."
- A test suite that's already red, so nobody notices new failures.
- Tests that mock the database for database rules.

### 11. Delivery: CI/CD and environments

**Standard**
- Every pull request runs lint, type check, tests and build automatically. Merge is blocked if any fail. At least one reviewer.
- There are three environments: local, staging (as close to live as possible) and live. Config comes from environment variables and is validated at startup.
- Deploys need no downtime: rolling restarts across two or more copies.
- Every live deploy is tagged. The last few builds are kept, and rollback is one command.
- **Migrations are backward compatible** (expand → migrate → contract): add the new column, deploy code that writes both, backfill, switch reads, and later remove the old column. Old and new code must both work during a deploy.
- Risky features ship behind a flag (per company or per user), so they can be switched off without a deploy.
- Server setup is reproducible (Docker / infrastructure as code).

**Why:** most outages are caused by changes. Safe delivery is the biggest reliability lever you have.

**Big companies:** trunk-based development, canary releases, automatic rollback on error spikes, feature flags everywhere, and "deploy" kept separate from "release" (code is live but off until the flag turns on).

**Red flags:**
- Deploys done by hand.
- "Don't deploy on Friday" (it means deploys are scary).
- No way back except "fix forward".
- A migration that renames a column in place.

### 12. Files, notifications and integrations

**Standard**
- Files are stored privately. Viewing uses short-lived signed links. Uploads are size- and type-checked. Temporary and permanent files have lifecycle rules.
- **Notifications:** one event fans out to channels (in-app, email, push) through a queue. Users can control preferences. Repeated sends are de-duplicated.
- **Third-party calls:** timeouts, retries and circuit breakers, with secrets in the secret store.
- **Webhooks:**
  - incoming ones are verified by signature and de-duplicated by event ID;
  - outgoing ones are signed and retried with backoff.

**Why:** passports, contracts and payment proofs are high-value targets. A public URL is a data leak waiting to happen.

**Red flags:** files saved as user-typed links. Public buckets. Emails sent in the request with no retry.

### 13. Audit, compliance and data rights

**Standard**
- Append-only audit trail for money, roles, permissions, settings, deletes and exports: who, what, before, after, when, from where.
- Retention rules: how long each kind of data is kept, with automatic clean-up.
- Per-person export and deletion on request. India's DPDP Act expects this, as GDPR does for European customers.
- One defined way to delete or disable a user that handles everything linked to them.

**Why:** enterprise customers ask about this in procurement, and the law requires it.

**Red flags:** "who approved this?" can't be answered. Data kept forever by default. Deleting a user leaves orphan records.

### 14. Operations

**Standard**
- Runbooks for the common emergencies: site down, database restore, leaked key, bad deploy rollback, queue stuck.
- A blameless postmortem after every real incident: timeline, root cause, what we'll change. Action items are tracked to done.
- Someone owns alerts at every hour, even informally.
- Cost alerts on the cloud account.
- A status page for customers once there are several of them.

**Why:** incidents are inevitable. Chaos is optional.

---

## Part C: Severity: how to rank what you find

Use these four levels for every finding:
- **S1, Critical: fix now.** Data leak across companies, money wrong, data loss, security hole reachable today.
- **S2, High: fix this sprint.** Will cause S1-type harm under realistic conditions (a race, retries, growth), or blocks safe operation (no backups restore, no way to know the site is down).
- **S3, Medium: plan it.** Hurts performance, maintainability or debuggability. Gets worse with growth.
- **S4, Low: improve when nearby.** Style, naming, minor inconsistency.

Rank by **likelihood × impact**, and say both. "Reachable today by any logged-in user" is very different from "possible if two finance people click within the same second".

---

## Part D: Money rules, Razorpay/Stripe style (the short version)

1. Store amounts as integer paise, or a fixed decimal. Never float.
2. Every money action has a status machine and checks the current status inside a locked transaction before acting.
3. Every money action is idempotent: same request twice → one effect.
4. Never edit a balance. Append a ledger row; corrections are reversing rows.
5. Every movement records who, when, why, and the document behind it.
6. Approvals follow separation of duties: the person who requests can't approve.
7. Reconcile against outside truth on a schedule, and alert on differences.
8. Every money action is in the audit trail. Money data is never hard-deleted.
