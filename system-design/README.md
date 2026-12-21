# System design, learned by building our own product

This folder is a self-contained course and toolkit. It doesn't rely on any AI's memory. Copy the folder to any laptop, open it with any AI model, and carry on.

- **This folder:** `C:\ashik\res\system-design`, inside the resources repo. `C:\ashik\res\index.html` links every page.
- **The product code it teaches from:** `C:\pms` (`backend/` and `NAVISHR-Dashboard/`).
- **Keep private:** `00-what-production-systems-have.html` and everything in `audits/` describe real weaknesses in a live product. The resources repo on GitHub is public, so never push those files there.

## The files, in reading order

| File | What it's for |
|---|---|
| `00-what-production-systems-have.html` | **Start here.** A visual map of every part a production system has, the 12 questions to ask about any feature, and the vocabulary (uptime, p95, RPO…). Open it in a browser. |
| `PRODUCTION-STANDARDS.md` | The mentor's handbook: for each of 14 areas, what "good" looks like, why, how Amazon/Google/Stripe/Razorpay do it, and red flags you can spot without reading code. |
| `AUDIT-PLAYBOOK.md` | How to make any AI check a module properly: rules that force evidence, what to inspect per area, copy-paste prompts, and how to tell a good audit answer from a bad one. |
| `01-trace-ids.html` | Lesson 1: how trace IDs and AsyncLocalStorage work in our backend, with animations. |
| `03-rules-as-data.html` | Lesson 3: HR slabs as data, checking it on save, snapshotting rules onto each plan, maths in whole cents, and changing a live column without losing data. |
| `04-several-reviewers-one-score.html` | Lesson 4: several department reviewers on one KPI. A child table, a summary kept by one function, privacy enforced in the query, a row lock against lost updates, comparing lists instead of wiping them, and an additive rollout. |
| `05-two-step-sign-in.html` | Lesson 5: two-step sign-in with authenticator codes, and idle sign-out. How the 6 digits are made (live), the challenge token between steps, why wrong codes share the password lockout, one-time codes under a row lock, encrypted secrets and hashed backup codes, Admin reset, idle sign-out across tabs, honest gaps and interview answers. |
| `audits/` | Audit results, one file per module and area, with evidence. These are the truth about the code, not the old roadmap. |

## How a feature gets built here (the proper way)

1. **Requirements:** who, what, rules, out of scope, non-functional targets.
2. **Design doc:** options and trade-offs, data model, APIs, state machine, failure cases, rollout and undo.
3. **Check the design against the 12 questions** (prompt C in the playbook).
4. **Build:** the AI writes the code, migration and tests.
5. **Prove it:** tests pass, the real UI is checked in a browser, and no regressions.
6. **Lesson:** a visual HTML explainer of what was built and why, with interview Q&A.
7. **Record:** the audit file is updated, and the finding is marked fixed with its test.

## Instructing an AI with no memory of this project

Start the conversation with:

> Read `C:\ashik\res\system-design\README.md`, `PRODUCTION-STANDARDS.md` and `AUDIT-PLAYBOOK.md` first. The product code is in `C:\pms`. I'm the team lead. I don't write code; you do. Hold every change to those standards, follow the audit rules when checking anything, and explain things to me in plain words with real examples.
