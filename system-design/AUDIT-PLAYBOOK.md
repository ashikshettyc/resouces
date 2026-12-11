# Audit playbook: how to make any AI check a module properly

Use this when you want an AI (Claude or any other model, on any laptop) to check whether a module meets production standards. It's written so you don't need to know the code. You only need to paste the right prompt and judge whether the answer has evidence.

The standards being checked are in `PRODUCTION-STANDARDS.md` in this folder. Always give the AI both files.

---

## 1. The rules every audit must follow

Paste these rules at the top of every audit request. They stop the AI from guessing.

> **Audit rules**
> 1. Trust nothing written about the code: docs, roadmaps, comments, commit messages, or memory. Only the code, the database schema, and things you run count as evidence.
> 2. Every finding must have evidence: a file path and line number, a command and its output, or a query and its result. A finding without evidence is a guess. Label it "UNVERIFIED" or leave it out.
> 3. For every finding, state: the standard broken (area number from PRODUCTION-STANDARDS.md), a concrete failure scenario with real-looking names and numbers, whether a user can trigger it today (and which screen or API), severity S1–S4, and a plain-words fix.
> 4. Also list what passes, with evidence. "Checked and fine" is a result.
> 5. Don't change any code during an audit. Fixes come later, one by one, after I approve.
> 6. If you couldn't check something (no access, too big), say so explicitly. Never mark it as fine.
> 7. Write for someone who understands systems but doesn't read code: plain words, no code blocks unless I ask.

---

## 2. How to judge an AI's audit answer (your quality check)

A good audit answer:
- names files and line numbers for every claim;
- describes a failure as a story ("Bipasha approves payment #42, the network retries, the total goes from ₹50,000 to ₹1,00,000");
- says whether a user can trigger it today;
- lists passes as well as failures;
- separates "checked" from "couldn't check".

A bad audit answer:
- says "consider adding…" or "it's best practice to…" with no file reference;
- repeats what a doc says;
- gives everything the same severity;
- finds nothing wrong (every real codebase has findings);
- starts editing code.

If the answer is bad, reply: **"Show the evidence (file:line or command output) for each finding, and mark anything without evidence as UNVERIFIED."**

---

## 3. The audit, area by area

Run one area at a time, or a few small ones together. A whole-app audit in one go produces shallow results. For each area, the list below is **what the AI must actually look at**.

### Area 1: Requirements and design
- Is there a written requirements doc for the module? Where?
- List every status field, and whether a document defines its legal moves.
- Are non-functional targets written anywhere?

### Area 2: API design
- Build the full route list (method, path, permission) from the controllers. Don't use docs.
- For each route that takes input: is there a validation class, and are unknown fields rejected globally (whitelist / forbid-non-whitelisted in the global validation setup)?
- For each list route: is there a maximum page size enforced in code?
- For each action route (approve, pay, enrol, send, merge): what happens if it's called twice with the same input? Trace the code.
- Error handling: open the global exception filters. Do internal error messages reach the response? Is the trace ID in error responses?
- Frontend vs backend: list every URL the frontend calls for this module and check that each exists in the backend, and the reverse.
- Request size limit and request timeout: where are they set (main.ts / server setup)?

### Area 3: Data layer
- For every entity: list columns with type, nullable, default; foreign keys; unique and check constraints; indexes. Then compare with the real database (the migrations, or a live schema query on a local copy).
- Money columns: type and precision of each.
- Status columns: database enum / check constraint, or free text?
- Every service method that writes more than one row: is it inside one transaction? Are the reads it depends on inside the same transaction?
- Any "read, change in code, save" pattern on shared data (totals, counts, balances): is there a row lock or version check?
- N+1: any query inside a loop or inside a per-row `Promise.all`?
- Missing indexes: for each common query (lists, lookups by parent ID, filters), is there a matching index?
- Soft delete: do totals, counts and lists exclude deleted rows?
- Migrations: is auto-sync (TypeORM `synchronize`) on in any environment? Do migrations match the entities?

### Area 4: Security
- Tenant isolation: for every route that takes an ID (path, query or body, including IDs nested in the body), trace the code and prove the record is checked against the caller's company before it's read or changed. List every table with no company column and how it's protected.
- Permissions: does every route have a permission check? Can any route be reached with only "logged in"?
- Role granting: can a user give out a role or permission they don't hold?
- Tokens: are tokens refused after a password change or account disable?
- CORS, security headers, cookie flags: check main.ts.
- Secrets: search the repo for keys, passwords and connection strings, and check what's ignored by git.
- Raw SQL: list every raw query and check that it's parameterised.
- Uploads: size limit, type check, private storage, signed links.

### Area 5: Business correctness
- For each status field: draw the transitions the code actually allows (from the code, not the docs). Flag any update path that sets a status without checking the current one.
- For each money action: check status, lock, transaction, idempotency, audit row, and separation of duties (can the requester approve?).
- List invariants (e.g. paid ≤ due) and where they're enforced.

### Area 6: Async and jobs
- List every queue, producer and processor. For each job: attempts, backoff, what happens on final failure, and whether it's idempotent.
- Do workers run in the API process?
- Scheduled jobs: which ones, how often, and are they safe with two servers?
- Any "save then send" flow without an outbox?
- Does the trace ID / company travel into jobs?

### Area 7: Performance
- Any per-request work that could be cached (permissions, settings)?
- Upload paths: do files pass through the server?
- The 10 likely-heaviest queries and their indexes.
- Database pool settings.

### Area 8: Reliability
- Health check endpoint: does it exist and check the DB + Redis?
- Timeouts on HTTP clients, mail, S3, Firebase, Google and Zoom calls.
- Graceful shutdown: enableShutdownHooks, connection draining, queue close.
- Process setup: how many copies, restart policy, memory limit.

### Area 9: Observability
- Logger setup: format, fields (trace ID, user, company, version), where it goes, retention, redaction.
- Error tracking, metrics and tracing libraries: present or absent?
- Any alerting configured anywhere?

### Area 10: Testing
- Count spec files for the module. Run them and report pass/fail.
- Which high-risk rules (isolation, permissions, money, transitions) have tests?

### Area 11: Delivery
- CI workflow files: what runs on a pull request, and does a failure block the merge?
- Deploy workflow: steps, downtime, rollback, migrations, tags.
- Environment config validation at startup.

### Areas 12–14: Files, audit trail, operations
- Where are this module's files stored, and how are they viewed?
- Which actions write an audit row? Which money or role actions don't?
- Are there runbooks, a restore procedure and cost alerts?

---

## 4. Copy-paste prompts

**A. Audit one area of one module**
> Read `system-design/PRODUCTION-STANDARDS.md` and `AUDIT-PLAYBOOK.md`. Follow the audit rules in section 1 of the playbook exactly. Audit **Area [N]** for the **[Placement]** module (backend `backend/src/placement`, frontend `NAVISHR-Dashboard/src/modules/placement`, plus the shared code in `backend/src/common`, `main.ts` and `app.module.ts`). Use the checklist for that area in section 3. Output a table of findings (standard, evidence, failure story, reachable today?, severity, fix), then a list of passes with evidence, then what you couldn't check.

**B. Check one specific thing**
> Following the audit rules in AUDIT-PLAYBOOK.md section 1: [e.g. "can a Placement payment be approved twice, and what happens to the totals?"]. Trace the code path from the route to the database and show the evidence.

**C. Before approving a new feature**
> Here is the plan for [feature]. Check it against the 12 questions in `00-what-production-systems-have.html` Part 2 (also listed below) and PRODUCTION-STANDARDS.md. For each question, say how the plan answers it, or that it doesn't.
> 1. What if it runs twice? 2. Two people at once? 3. Server dies halfway? 4. Who is allowed, and only for their company? 5. What states, and which moves are legal? 6. 100× the data? 7. Does the user have to wait? 8. A dependency slow or down? 9. How will we know it broke? 10. Who did what, and can we undo it? 11. How do we prove it works? 12. How do we ship without downtime, and roll back?

**D. After a fix**
> Show me: what was wrong (with the old file:line), what changed, the test that now proves it, and how this would be explained in a system-design interview in 30 seconds.

---

## 5. Where results go

Write each audit result to `system-design/audits/[module]-area-[N]-[date].md`, so results survive any AI's memory. When a finding is fixed, add the fix commit and the test name next to it. Never delete a finding; mark it fixed.
