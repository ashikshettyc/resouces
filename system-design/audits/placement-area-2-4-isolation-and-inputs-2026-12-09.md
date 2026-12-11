# Placement module audit: Areas 2 and 4 (route permissions, company isolation, input and form security)

- Date: 9 Dec 2026
- Backend: C:\pms\backend at commit 5b1cb4b (placement code identical to live)
- Frontend: C:\pms\NAVISHR-Dashboard\src\modules\placement (working copy)
- Standards: PRODUCTION-STANDARDS.md areas 2 (API design) and 4 (Security); severity per Part C
- Method: read only. Every route list comes from the controllers. Every verdict is traced in the service code. Nothing was run against a database or server.
- Out of scope (another auditor): JWT internals, global HTTP setup other than the validation pipe, Super Admin impersonation.

## Summary

- 83 placement routes in 19 controllers. All 83 sit behind login and the permission guard; 82 declare a permission. The one exception is "read placement settings".
- The global validation pipe rejects unknown fields (whitelist plus forbid-non-whitelisted plus transform, src/main.ts lines 35 to 42). So a client cannot sneak in company id, finance status, paid total, created-by and similar fields through any DTO.
- Most candidate and batch routes check the company properly, through the shared candidate check (candidate-access.service.ts) or a batch-owner check.
- But four places leak other companies' data with no check at all, and one more leaks it if you have another company's batch id. Details below.
- Counts: S1 5, S2 4, S3 10, S4 6 (25 findings).

## Full route table

Notes for reading the table:
- "Cand-check" means the candidate check (candidate-access.service.ts lines 32 to 47): the candidate's batch must belong to the caller's company.
- "Batch-check" means the batch id is looked up together with the caller's company before use.
- File paths are under C:\pms\backend\src\placement.

### Batches (batches/batches.controller.ts, batches/batches.service.ts)

| Route | Permission | IDs accepted | Isolation verdict and evidence |
|---|---|---|---|
| POST /placement/batches | placement:batch:create | body: feeTemplateId, documentTemplateId, cvTemplateId, courseIds | GAP. The service copies the whole body into the new batch (service lines 93 to 97). None of the template ids or course ids is checked against the company. See IS-06. |
| GET /placement/batches | placement:batch:view | query only | OK on the list filter (line 126). GAP: the list also joins and returns the full "merged into" batch row (line 124), which can belong to another company. See IS-06. |
| GET /placement/batches/:id | placement:batch:view | path id | OK (lines 159 to 171). Template names returned through the joined relations can be another company's. See IS-06. |
| GET /placement/batches/:id/students | placement:batch:view | path id | GAP. No batch-check. It filters on batch id only (lines 430 to 471). See IS-04. |
| GET /placement/batches/:id/documents-policies | placement:batch:view | path id | OK, batch-check at line 630. |
| GET /placement/batches/:id/counseling | placement:batch:view | path id | OK, batch-check at line 696. Permission is too broad; see IS-17. |
| GET /placement/batches/:id/exams | placement:batch:view | path id | OK, batch-check at line 752. |
| GET /placement/batches/:id/payments | placement:batch:view | path id | OK, batch-check at line 834. |
| GET /placement/batches/:id/payments/receipts | placement:batch:view | path id | OK, batch-check at line 868. Permission is too broad; see IS-17. |
| POST /placement/batches/:batchId/enroll | placement:batch:update | path batchId; body candidateIds[] | OK. The batch is checked against the company (onboarding.service.ts lines 478 to 483). Every candidate is checked by company, and the count must match (lines 486 to 491). |
| POST /placement/batches/:id/merge-students | placement:batch:update | path id; body candidateIds[], targetBatchId | OK. Source and target batches are both checked (lines 498 to 512). The candidates must be in the source batch and the company, and the count must match (lines 517 to 525). |
| PATCH /placement/batches/:id | placement:batch:update | path id; body template ids, mergedIntoBatchId | GAP. The batch itself is checked (line 259). The body ids are not. mergedIntoBatchId is only checked when the status is also set to MERGED (lines 276 to 293), and then the whole body is copied in (line 296). See IS-06. |
| POST /placement/batches/:id/restore | placement:batch:restore | path id | OK. The lookup includes deleted rows but stays within the company (lines 404 to 410). |
| DELETE /placement/batches/:id | placement:batch:delete | path id | OK (line 366). |

### Candidate documents (candidates/candidate-documents.controller.ts and .service.ts)

| Route | Permission | IDs accepted | Isolation verdict and evidence |
|---|---|---|---|
| GET /placement/batches/:batchId/students/:studentId/documents | placement:batch:view | batchId (ignored), studentId | OK, cand-check at line 45. The batchId in the path is never used; see IS-20. |
| POST .../documents | placement:batch:update | studentId; body requiredDocumentId, fileUrl | OK on ids: cand-check at line 116, and the required document is looked up with the company (lines 125 to 127). fileUrl accepts any text; see IS-14. |
| DELETE .../documents/:documentId | placement:batch:update | studentId, documentId | OK. The document is looked up together with the candidate (lines 188 to 190). |
| PATCH .../documents/:documentId/verify | placement:batch:update | studentId, documentId | OK on isolation (lines 225 to 227). The uploader can verify their own upload; see IS-17. |
| PATCH .../documents/:documentId/physical-status | placement:batch:update | studentId, documentId or requiredDocId | OK on isolation (lines 275 to 286). Broken in practice; see IS-12. |

### Candidate tabs (counseling, Japanese CV, overview, payments)

| Route | Permission | IDs accepted | Isolation verdict and evidence |
|---|---|---|---|
| GET /placement/candidates/:id/counseling-logs | placement:candidate:read | id | OK, cand-check (counseling service line 36). |
| POST /placement/candidates/:id/counseling-logs | placement:candidate:write | id | OK, cand-check at line 55. loggedBy comes from the client; see IS-18. |
| DELETE /placement/candidates/:id/counseling-logs/:logId | placement:candidate:write | id, logId | OK. The log is looked up together with the candidate (lines 91 to 93). |
| GET /placement/candidates/:id/japanese-cv | placement:batch:view | id | GAP. The candidate is checked (line 45), but the CV template is loaded with no company filter, and the newest template in the whole database is the fallback (candidate-japanese-cv.service.ts lines 51 to 63). See IS-07. |
| PATCH /placement/candidates/:id/japanese-cv | placement:batch:update | id; body overrides[].fieldKey | OK on the candidate (line 115). It returns the same template data as the GET route, so it has the same gap. |
| GET /placement/candidates/:id/japanese-cv/export | placement:batch:view | id | Same as the GET route (lines 159 to 162). It returns the same JSON, so it has the same template gap. No other leak found. |
| GET /placement/candidates/:id/overview/profile | placement:batch:view | id | OK. Cand-check at line 51; exam lookups are filtered to the company (lines 59 to 66). |
| GET /placement/candidates/:id/overview/academics | placement:batch:view | id | OK (line 171). It returns placeholder data. |
| GET /placement/candidates/:id/overview/housing-concierge | placement:batch:view | id | OK on the candidate (line 187). The PG name shown comes from the shared PG table; see IS-03. |
| GET /placement/candidates/:id/overview/status-history | placement:batch:view | id | OK (line 216). |
| GET /placement/candidates/:id/payments | placement:batch:view | id | OK, cand-check at line 74. A GET that writes; see IS-23. |
| PATCH /placement/candidates/:id/financial-account | placement:batch:update | id | OK on isolation (line 132). Wrong permission for a fee change; see IS-08. |
| POST /placement/candidates/:id/installments | placement:batch:update | id | OK (line 168). |
| PATCH /placement/candidates/:id/installments/:installmentId | placement:batch:update | id, installmentId | OK. The installment is looked up inside the candidate's own account (lines 200 to 214). |
| DELETE /placement/candidates/:id/installments/:installmentId | placement:batch:update | id, installmentId | OK (same check, line 263). |
| POST /placement/candidates/:id/payments | placement:batch:update | id; body installmentId | OK. Cand-check, and the installmentId is checked against the candidate's account (lines 295 to 297). |
| PATCH /placement/candidates/:id/payments/:paymentId/verify | placement:batch:update | id, paymentId | OK on isolation (lines 341 to 343). Money and duty problems; see IS-05 and IS-08. |

### Concierge

| Route | Permission | IDs accepted | Isolation verdict and evidence |
|---|---|---|---|
| POST /placement/concierge/accommodations | placement:accommodation:create | none | GAP. The PG table has no company column, so the row belongs to nobody (accommodations.service.ts lines 29 to 48; migration 1785991000000 line 107). See IS-03. |
| GET /placement/concierge/accommodations | placement:accommodation:view | none | GAP. It returns every company's PGs and occupancy (lines 50 to 74). See IS-03. |
| POST /placement/candidates/:candidateId/accommodation-allocations | placement:accommodation:update | candidateId; body pgAccommodationId | GAP. The candidate is checked (line 82), but the PG is looked up by id only (lines 83 to 85). See IS-03. |
| PATCH /placement/candidates/:candidateId/accommodation-allocations/:id/checkout | placement:accommodation:update | candidateId, id | OK. The allocation is looked up together with the candidate (lines 117 to 119). |
| POST /placement/batches/:batchId/budget-estimations | placement:budget:create | batchId | OK, batch-check (budget.service.ts lines 20 to 37). |
| GET /placement/batches/:batchId/budget-estimations | placement:budget:view | batchId | OK, batch-check. |
| PATCH /placement/batches/:batchId/budget-estimations/status | placement:budget:update | batchId; body estimationId | OK. The estimation is looked up together with the batch. |
| POST /placement/batches/:batchId/disbursement-requests | placement:disbursement:create | batchId | OK, batch-check (disbursements.service.ts lines 21 to 37). |
| PATCH /placement/batches/:batchId/disbursement-requests/:id/status | placement:disbursement:update | batchId, id | OK on isolation (request looked up together with the batch). Duty problems; see IS-09. |
| POST /placement/candidates/:candidateId/exam-bookings | placement:exam-booking:create | candidateId; body requiredExamId | OK. Cand-check, and the required exam is looked up with the company (exam-bookings.service.ts resolveExamName). |
| POST /placement/concierge/bulk-exam-bookings | placement:exam-booking:create | body candidateIds[], requiredExamId | OK. Every candidate must be in a batch of the company, and the count must match. The required exam is checked with the company. The array has no size limit; see IS-13. |
| PATCH /placement/candidates/:candidateId/exam-bookings/:id/result | placement:exam-booking:update | candidateId, id | OK. The booking is looked up together with the candidate. |
| GET /placement/batches/:batchId/eligible-students | placement:exam-booking:view | batchId | OK, batch-check. |
| GET /placement/concierge/exams/metrics | placement:exam-booking:view | none | OK. Filtered by the batch's company. It loads every booking into memory; see IS-13. |
| POST /placement/reconciliations | placement:reconciliation:create | body disbursementRequestId, lineItems[].candidateId | Partly a GAP. The disbursement is checked through its batch's company (reconciliations.service.ts lines 21 to 42). The line-item candidateIds are not checked at all (lines 80 to 87). See IS-10. |
| PATCH /placement/reconciliations/:id/status | placement:reconciliation:update | id | OK. Checked through the disbursement and its batch (lines 103 to 112). |
| GET /placement/candidates/:candidateId/visa-travel | placement:travel:view | candidateId | OK, cand-check. A GET that writes; see IS-23. |
| PATCH /placement/candidates/:candidateId/visa-travel | placement:travel:update | candidateId | OK, cand-check. |
| POST /placement/concierge/vendors | placement:vendor:create | none | OK. The tenant-scoped repository forces the caller's company. |
| GET /placement/concierge/vendors | placement:vendor:view | none | OK (tenant-scoped). |
| GET /placement/concierge/vendors/:id/ledger | placement:vendor:view | id | OK. Vendor and payments are both tenant-scoped. |
| POST /placement/concierge/vendors/:id/payments | placement:vendor:update | id | OK. The vendor is checked; the payment is saved with the caller's company. |

### Onboarding (onboarding/onboarding.controller.ts and .service.ts)

| Route | Permission | IDs accepted | Isolation verdict and evidence |
|---|---|---|---|
| GET /placement/onboarding/candidates | placement:onboarding:read | query only | GAP. The candidate query has no company filter (service lines 86 to 90). See IS-01. |
| GET /placement/onboarding/candidates/:id | placement:onboarding:view | id | OK. Looked up by id and company (lines 198 to 209). |
| PATCH /placement/onboarding/candidates/:id | placement:onboarding:update | id | OK (lines 283 to 288). Email and passport collide across companies; see IS-16. |
| POST /placement/onboarding/candidates/:id/enroll | placement:batch:update | id; body batchId | OK. Both the candidate and the batch are looked up with the company (lines 429 to 435). |

### Settings

| Route | Permission | IDs accepted | Isolation verdict and evidence |
|---|---|---|---|
| GET /placement/settings/config | none (login only) | none | OK on company, since it reads the caller's own settings. No permission at all; see IS-11. |
| GET /placement/settings/config/departments | placement:settings:view | none | GAP. Lists every company's departments (placement-settings-config.service.ts lines 285 to 293). See IS-02. |
| GET /placement/settings/config/users-by-department | placement:settings:view | query departmentName | GAP. The company id is passed in but never used, so it lists staff from every company (lines 259 to 283). See IS-02. |
| POST /placement/settings/config | placement:settings:update | body mappings.contactUserIds | OK on company (saved under the caller's company). The nested objects are not validated; see IS-15. The assessment side filters contactUserIds by company when reading them (assessment/students/students.service.ts lines 971 to 977). |
| GET /placement/settings/required-documents | placement:settings:view | none | OK (tenant-scoped). |
| POST /placement/settings/required-documents | placement:settings:create | none | OK (tenant-scoped create). |
| POST /placement/settings/required-documents/duplicate | placement:settings:create | body sourceId | OK. The source is looked up with the company (placement-settings.service.ts duplicate). |
| DELETE /placement/settings/required-documents/:id | placement:settings:delete | id | OK (tenant-scoped findOne). |
| POST /placement/settings/required-documents/:id/documents | placement:settings:create | id | OK. The template is checked; the new document is saved with the caller's company. |
| DELETE /placement/settings/required-documents/documents/:docId | placement:settings:delete | docId | OK (tenant-scoped). |
| GET /placement/settings/fee-templates | placement:settings:view | none | OK (tenant-scoped). |
| POST /placement/settings/fee-templates | placement:settings:create | body installments[].triggerExamId | OK. The template gets the caller's company. triggerExamId is never checked, but it is also never used; see IS-24. |
| DELETE /placement/settings/fee-templates/:id | placement:settings:delete | id | OK (tenant-scoped). |
| GET /placement/settings/required-exams | placement:settings:view | none | OK (tenant-scoped). |
| POST /placement/settings/required-exams | placement:settings:create | none | OK (tenant-scoped). |
| DELETE /placement/settings/required-exams/:id | placement:settings:delete | id | OK (tenant-scoped). |
| GET /placement/settings/cv-templates | placement:settings:view | none | OK (tenant-scoped). |
| POST /placement/settings/cv-templates | placement:settings:create | none | OK (tenant-scoped). |
| PATCH /placement/settings/cv-templates/:id | placement:settings:update | id | OK (tenant-scoped). |
| DELETE /placement/settings/cv-templates/:id | placement:settings:delete | id | OK (tenant-scoped). |

### Tables with no company column, and how each is reached

| Table | Reached by | Protected? |
|---|---|---|
| pg_accommodations | create, list, allocate | NO. See IS-03. |
| candidate_documents | documents routes, batch documents-policies, batch detail count | Yes, through the candidate check or the batch check. |
| candidate_financial_accounts, candidate_installments, payment_records | candidate payments routes, batch payments and receipts | Yes. The candidate is checked, and children are looked up inside the candidate's account. |
| counseling_logs | candidate counseling routes, batch counseling tab | Yes. |
| japanese_cv_records | Japanese CV routes | Yes on the record. Its template link points into cv_templates without a company check (IS-07). |
| official_exam_bookings | exam booking routes, batch exams tab, metrics | Yes. |
| pg_stay_allocations | allocate, checkout, housing overview | Yes on the candidate. The PG it points at is the shared, unprotected table. |
| candidate_health_and_motivation | onboarding update, overview profile | Yes. |
| coe_and_visa_process | visa-travel routes | Yes. |
| protocol_signoffs | batch documents-policies (count only) | Yes, through the batch check. |
| batch_budget_estimations, cash_disbursement_requests | budget and disbursement routes | Yes, through the batch check. |
| expense_reconciliations | reconciliation routes | Yes, through disbursement then batch. |
| expense_reconciliation_line_items | reconciliation create | The candidateId inside is not checked (IS-10). |
| placement_fee_installments | fee templates | Yes, through the tenant-scoped template. |
| company_interviews, japan_work_and_welfare_logs | no placement route reaches them | Not reachable today. |
| assessment_submissions, candidate_status_history (shared from Assessment) | onboarding and overview | Yes. Submissions use the exam-of-company filter; history uses the candidate check. |

## Findings (sorted by severity)

| ID | Sev | Finding | Evidence | Failure story | Reachable today? | Plain fix |
|---|---|---|---|---|---|---|
| IS-01 | S1 | The onboarding pool list has no company filter. The only thing stopping a cross-company leak is the "require exam pass" rule, and each company can switch that rule off. | onboarding/onboarding.service.ts lines 86 to 90: the query filters by status only. Lines 149 to 167: the rule filter runs afterwards, in memory. settings/dto/placement-settings-config.dto.ts line 107: the rules are accepted with no validation. Frontend toggle: PlacementSettingsPage.tsx line 839. | A placement lead at Company B unticks "require exam pass" for the FREE track in Placement Settings. Then they call the onboarding pool list. Every FREE-track candidate from Company A whose status is "selected for Japanese training" appears, with name, email and phone. | Yes, by API, for anyone with placement:onboarding:read once their own company unticks the box. No screen calls this list today. | Add a company condition to the query itself, the same way the dossier lookup does. Add a test where another company's candidate never appears, whatever the rules say. |
| IS-02 | S1 | The department list and "people in department" list in Placement Settings show every company. | settings/placement-settings-config.service.ts lines 259 to 283: tenantId is received but never used in the query. Lines 285 to 293: the department list has no filter at all. The frontend calls both (placementSettings.api.ts lines 17 to 26). The Assessment copy of the same query does filter by company (students.service.ts lines 971 to 977). | Varshita at Company B opens Placement Settings and picks "Mobilization" as the contact department. The people picker lists Mobilization staff from every company on the platform (names and designations). The department dropdown shows other companies' department names. | Yes, from the Placement Settings screen, for anyone with placement:settings:view. | Filter both queries by the caller's company (department.tenantId and user.tenantId). |
| IS-03 | S1 | PG accommodations have no company column at all. Every company sees every PG, and can book its own candidates into another company's PG. | entities/concierge/pg-accommodation.entity.ts (no tenant column). Migration 1785991000000 line 107. accommodations.service.ts lines 29 to 48 (the code's own note admits it), 50 to 74 (list) and 83 to 85 (allocate looks the PG up by id only). | Company A adds "Sakura PG, Bengaluru, 20 beds, Rs 6,000 a bed". A concierge at Company B opens Concierge, Accommodations and sees Sakura PG with live occupancy. They allocate a Company B candidate to it. Company A's occupancy count is now wrong. | Yes, from the Concierge accommodations screen. | Add a company column with an additive migration (nullable, backfill, then required). Scope create, list and allocate by it. Until then, block the list for safety. |
| IS-04 | S1 | The batch Students tab skips the batch-owner check that every sibling tab has. | batches/batches.service.ts lines 430 to 471: it filters on batch id only. Compare the batch-check calls at lines 630, 696, 752, 834 and 868. | Someone at Company B gets a Company A batch id (from a shared link, a screenshot or a support ticket). They call GET /placement/batches/that-id/students and get names, katakana names, passport numbers and status for the whole Company A batch. | Yes, for anyone with placement:batch:view who has another company's batch id. Likelihood is low, because ids are random UUIDs. The impact is high (passport numbers). | Call the existing batch-owner check at the top of this method. Add a cross-company test like onboarding.company.spec.ts. |
| IS-05 | S1 | Payment approval can be repeated, and each repeat adds the amount again. Approved-then-rejected never takes it back. | candidates/payments/candidate-payments.service.ts lines 341 to 383: there is no check of the current status before approving. Lines 361 to 366 add amountPaid to totalPaidAmount on every APPROVED call. A REJECTED call after approval changes nothing. | Finance approves Akash's Rs 25,000 receipt, the network retries, and the PATCH lands twice. Akash now shows Rs 50,000 paid and "Fully paid" against a Rs 50,000 fee. A reject afterwards leaves the Rs 50,000 in place. | Yes, by API. The payments screen still shows sample data (CandidateDetailsPage.tsx line 744), so the first real UI wiring will hit this on a double-click. | Only allow PENDING to APPROVED or PENDING to REJECTED, enforced in a single conditional update. Treat a repeat with the same result as a no-op. Recompute totals from approved records instead of adding to them. |
| IS-06 | S2 | Batch create and edit accept template ids and a "merged into" batch id without checking they belong to the company. The batch list then returns the other company's batch row. | batches/dto/create-batch.dto.ts lines 92, 100, 107 and 122. batches.service.ts lines 93 to 97 (copies the body in), 276 to 293 (merge target checked only when status is MERGED), 296 (copies the body in), 124 (joins and returns the full merged-into batch), 159 to 166 and 237 to 241 (returns template names). | A Company B user who knows a Company A batch id sends PATCH with mergedIntoBatchId set to that id and no status change. From then on, their batch list returns Company A's batch: name, trainers, counsellor, dates and template ids. The same works with fee, document and CV template ids, which show Company A's template names on Company B's batch page. | Yes, by API, with a foreign id. | Look up every template id and the merge target with the caller's company before saving. Reject mergedIntoBatchId unless the status is MERGED. |
| IS-07 | S2 | The Japanese CV loads its template with no company filter. When a candidate has no template yet, it takes the newest CV template in the whole database (any company) and saves that choice. | candidates/japanese-cv/candidate-japanese-cv.service.ts lines 51 to 63. The batch's own CV template choice is never used. | Company B created a CV template five minutes ago. Bipasha at Company A opens a candidate's Japanese CV tab for the first time. It renders with Company B's template (its name, programme type and field labels), and the record is pinned to it from then on. | Yes, automatically, every time a CV is opened for the first time. | Scope both lookups by company. Fall back to the batch's CV template, then to the newest template of the same company. Clear template ids that point to another company. |
| IS-08 | S2 | There is no finance separation. One ordinary permission (placement:batch:update) logs a payment, approves the same payment, changes the agreed fee and edits installments. Nothing stops someone approving their own entry. | candidates/payments/candidate-payments.controller.ts lines 52 to 140 (all use BATCH.UPDATE). Service lines 329 to 358 never compare enteredBy with the approver. The permission list has no finance permission (common/constants/permissions.constant.ts, PLACEMENT block). | A counsellor who can edit batches drops a student's agreed fee from Rs 1,50,000 to Rs 50,000. They log a Rs 50,000 receipt, approve it themselves, and the student shows "Fully paid". | Yes, by API, for anyone with batch update. | Add separate permissions such as placement:payment:create, placement:payment:approve and placement:fee:update. Refuse approval when the approver logged the payment. Write every money change to the audit trail with old and new values. |
| IS-09 | S2 | Disbursement and reconciliation approvals have no steps. One permission can jump a request straight to DISBURSED. The requester is never recorded, and the approved amount has no cap. | concierge/disbursements/disbursements.service.ts lines 44 to 70: any status from any status, and approvedAmount is not compared with requestedAmount. The request entity has no requested-by column. reconciliations.service.ts lines 96 to 118: same pattern for reconciliation status. | A concierge staff member raises a Rs 10,000 advance, then sets it to DISBURSED with approvedAmount Rs 1,00,000. The manager, management and finance steps (PENDING_MANAGER, then PENDING_MANAGEMENT, then PENDING_FINANCE) are never seen. | Yes, from the concierge disbursement screen and the API, for anyone with disbursement update. | Record who requested it. Allow only the next step, with a different permission per step. The approver must not be the requester. Cap approvedAmount at requestedAmount. |
| IS-10 | S3 | Reconciliation line items accept any candidate id. It is not checked against the company or against the disbursement's batch. | concierge/reconciliations/reconciliations.service.ts lines 80 to 87. | Company B files a reconciliation whose line items name Company A candidate ids. The data now links across companies. A made-up id fails with a foreign-key error while a real one succeeds, which tells the caller whether a candidate id exists. | Yes, by API. No read path joins the candidate today, so no personal data leaks. | Check that every line-item candidate is in the disbursement's batch. Check that the line items add up to actualAmountSpent. |
| IS-11 | S3 | "Read placement settings" needs only a login. It is also not blocked when the Placement module is switched off for the company. | settings/placement-settings-config.controller.ts lines 34 to 37 (no permission). common/guards/permissions.guard.ts lines 63 to 65 (no permission means allowed) and 104 to 113 (the module-off check only runs when a permission is declared). | A Task Manager-only employee at a company without Placement can still read its placement settings, including the contact user ids. | Yes, by API. | Add placement:settings:view, or a placement module permission, to this route. |
| IS-12 | S3 | Marking a physical document as received or verified cannot work. The frontend calls the wrong URL, and the backend DTO rejects the very fields it needs. Editing a fee template is also broken. | Frontend: candidates/services/candidates.api.ts line 102 calls .../physical. Backend route: candidate-documents.controller.ts line 101 is .../physical-status. dto/candidate-document.dto.ts lines 62 to 73: physicalReceived and physicalVerified have only Swagger decorators, so the global forbid-unknown-fields setting (main.ts lines 35 to 41) rejects them. Frontend feeTemplates.api.ts line 59 sends PUT /fee-templates/:id, but the backend has no PUT or PATCH. | Staff tick "Original received" on Priya's passport and get a 404. After the URL is fixed they would get a 400 instead. | Yes, on the candidate documents tab and the fee template edit. | Fix the URL. Add boolean validators to both fields. Add an update route for fee templates or remove the edit button. |
| IS-13 | S3 | No placement DTO has a length, array-size or maximum limit, and no list has a maximum page size. | A search of the placement folder finds zero MaxLength, ArrayMaxSize, Max or IsUrl. limit has no maximum: query-batch.dto.ts line 26, query-batch-students.dto.ts line 19, query-onboarding-candidates.dto.ts line 19. Documents-policies runs two queries per candidate (batches.service.ts lines 643 to 686). Exam metrics loads every booking into memory. The bulk arrays (exam-booking.dto.ts line 41, enroll, merge, reconciliation lineItems, CV layout, CV overrides) are capped only by the framework's default body size. | Someone calls documents-policies with limit=100000 on a 3,000-student batch. That is about 6,000 queries in one request, which ties up the database pool. | Yes, by API. | Cap limit (for example at 100). Add MaxLength to strings, matching the column sizes. Add ArrayMaxSize to arrays, and a Max on money fields that matches the column precision. |
| IS-14 | S3 | Every URL field accepts any text pointing at any host, and the app renders some of them as links or images. Document upload is a free-text "Simulated File URL" box. | dto/candidate-document.dto.ts line 35 (fileUrl). Frontend input: CandidateDetailsPage.tsx lines 3619 to 3626; rendered as "View file" at CandidateDocumentsTab.tsx lines 105 to 107. Also photoUrl (onboarding DTO line 148), shown as an image. proofScreenshotUrl and confirmationReceiptUrl (payment.dto.ts lines 97 and 117). receiptUrl (vendor.dto.ts line 94; reconciliation.dto.ts lines 28 and 49). | A user pastes a lookalike login page as Priya's "passport" file. A verifier clicks "View file" and lands on the phishing page. A photoUrl pointing at an outside server logs the IP of everyone who opens the profile. | Yes. React 19.2 neutralises javascript: links inside this app, but outside hosts work, and exports or other clients are not protected. | Accept only keys from your own private storage (the real upload flow), or IsUrl limited to https and your own S3 host. Serve files through signed links. |
| IS-15 | S3 | The settings nested objects (eligibility rules, mappings, status colours) are stored with no validation of shape or size. | settings/dto/placement-settings-config.dto.ts lines 28, 107 and 121: they carry only "optional". | A malformed save (for example requirePayment as a string, or allowedStatuses as a number) is stored as-is. Onboarding and enrolment then behave unpredictably for the whole company. This also enables IS-01. | Yes, from Placement Settings or the API. | Give each nested object a validated DTO, with ValidateNested and Type, a fixed set of track keys and booleans. |
| IS-16 | S3 | Some unique rules apply across all companies: candidate email, passport number, and payment receipt number. The error message then confirms the value exists somewhere. | entities/candidates/candidate-profile.entity.ts lines 30 and 31. entities/candidates/payment-record.entity.ts line 22. common/filters/database-exception.filter.ts lines 65 to 73 ("column already exists"). Reachable through onboarding update (email, passport) and create payment (receipt). | Company B edits a candidate's email to rahul@example.com and gets "email already exists". They now know Rahul is a candidate at another company. Company B also cannot use receipt number RCPT-001 because Company A already did. | Yes. | Make the unique rules per company (tenant plus value). Return a generic message. |
| IS-17 | S3 | Sensitive tabs sit behind broad permissions, and the person doing the work can also approve it. | Batch counseling tab and payment receipts use only placement:batch:view (batches.controller.ts lines 112 and 145), while the candidate counseling tab needs placement:candidate:read (candidate-counseling.controller.ts line 41). Document upload and verify use the same permission (candidate-documents.controller.ts lines 51 and 84). Japanese CV edit and approve use the same permission (candidate-japanese-cv.controller.ts line 43; DTO approvalStatus). | A trainer who can view batches reads every counselling note (concerns, severity, action plan) for the whole batch. A coordinator uploads a document and approves it themselves. | Yes, within one company. | Put the batch counseling tab behind candidate:read and receipts behind a finance view permission. Add separate verify and approve permissions, and refuse self-approval. |
| IS-18 | S3 | "Logged by" on a counselling session is free text from the client, and any counselling writer can delete anyone's log. | candidates/counseling/dto/counseling-log.dto.ts line 62. candidate-counseling.service.ts lines 61 to 64 (copies the body in) and 91 to 101 (delete has no owner check). | Tharun logs a harsh note but types "Naresh" as the author. Later he deletes Naresh's real log. | Yes. | Set the author from the logged-in user. Restrict deleting to the author or a manager. |
| IS-19 | S3 | Repeated action calls create duplicates or bad totals. | Bulk exam bookings, enrolment, vendor payment and disbursement create have no repeat protection (exam-bookings.service.ts bulkCreateBookings; vendors.service.ts recordPayment). Updating an installment can set the due amount below the paid amount, giving a negative balance with no status recompute (candidate-payments.service.ts lines 230 to 233). | A double-click on "Book exam for 30 students" creates 60 bookings. The re-exam cost metric then counts 30 phantom re-exams. | Yes. | Add idempotency keys or unique rules (candidate plus exam plus date). Recompute installment status on edit and refuse a due amount below the paid amount. |
| IS-20 | S4 | The document routes ignore the batch id in the URL. | candidate-documents.controller.ts lines 42 to 47 and similar: batchId is parsed but never passed on. | The URL can name batch X while acting on a student in batch Y of the same company. This can confuse the audit trail. | Yes, within one company. | Check that the student is in that batch, or drop it from the URL. |
| IS-21 | S4 | Search does not escape the % and _ wildcards. | batches.service.ts lines 141 to 143, 443 and 590. onboarding.service.ts line 104. | Searching "_" matches every name. Harmless, but surprising and slow on big tables. | Yes. | Escape % and _ before building the search pattern. |
| IS-22 | S4 | Small validation gaps. | page=0 or negative gives a negative offset and a database error. score, sequence and triggerDaysAfter have no bounds. Batch create does not check that the end date is on or after the start date (only update does, at lines 270 to 274). Create also allows status MERGED with no target. | A batch is created already MERGED, pointing nowhere. | Yes. | Min(1) on page. Bounds on the numbers. Reuse the date check on create, and forbid MERGED on create. |
| IS-23 | S4 | Some GET routes write rows. | candidate-payments.service.ts line 75 (creates the account), candidate-japanese-cv.service.ts lines 26 to 33 and 59 to 62, travel.service.ts lines 30 to 37. | A read-only viewer, or a crawler, creates empty finance, CV and visa rows for every candidate it opens. | Yes. | Return empty defaults on GET and create the row on the first write. |
| IS-24 | S4 | Fee installment triggerExamId is accepted with no company check and is never used. | dto/fee-template.dto.ts (triggerExamId). The only references are in two entity files. | It stores a reference that could point at anything. | Yes, but harmless today. | Check it against the company's required exams when the feature is built, or remove it. |
| IS-25 | S4 | The candidate-check code comment says candidates have no company column, but they do. | candidate-access.service.ts lines 6 to 18 compared with candidate-profile.entity.ts lines 42 to 44. | A future developer trusts the comment and adds a slower join, or skips the direct company check. | n/a | Correct the comment. Consider also checking candidate.tenantId directly. |

## What passes (with evidence)

- Unknown fields are rejected. The global validation pipe has whitelist, forbid-non-whitelisted and transform (src/main.ts lines 35 to 42). No placement DTO exposes company id, created-by, entered-by, finance status, paid total or acknowledged-by. Where services copy a whole body into an entity, the body is limited to the DTO's fields.
- Every placement controller has JwtAuthGuard plus PermissionsGuard at class level. 82 of 83 routes declare a permission (the exception is IS-11).
- The shared candidate check is used on every candidate-tab write and read: documents, counseling, payments, Japanese CV, overview, travel, accommodation allocate and checkout, exam booking and result.
- Child ids are confirmed against their parent before use: documentId, logId, installmentId, paymentId, allocationId, bookingId, estimationId and disbursement id. The reconciliation is checked through disbursement then batch. requiredDocumentId and requiredExamId are looked up with the company, and so are vendorId and duplicate sourceId. The merge target and merge candidateIds are checked against the batch and company. Bulk enrol and bulk exam candidateIds are checked one by one by company, and the count must match.
- The settings templates (CV, fee, document, required exams) and vendors use TenantScopedRepository. Its create and save force the caller's company (common/repositories/tenant-scoped.repository.ts).
- Batch restore and delete are company-scoped, including deleted rows (batches.service.ts lines 366 and 404 to 410).
- Raw SQL: the only raw fragment is the exam-of-company filter, and it is parameterised (assessment/exams/exam-of-company.ts). All other queries use bound parameters. No sort field comes from the client.
- Shared Assessment data: submissions are always filtered to the caller's company's exams. Exam lookups include the company (onboarding.service.ts lines 136 to 143 and 214 to 229; candidate-overview.service.ts lines 59 to 66).
- Onboarding dossier, update and enrol are company-scoped and covered by onboarding/onboarding.company.spec.ts.
- Money fields have Min(0). Statuses use IsEnum or IsIn. Dates use IsDateString. Nested arrays in CV templates, fee templates, reconciliations and CV overrides use ValidateNested with Type.
- The database enforces one financial account per candidate, one CV record per candidate and one reconciliation per disbursement (migration 1785991000000).
- Frontend: no dangerouslySetInnerHTML anywhere in the placement module. React 19.2 neutralises javascript: links. Filters and lists are fetched from the backend.

## Could not check

- Which roles hold which placement permissions. These are stored in the database with no seed in code, so I cannot say whether a counsellor role holds batch update (IS-08) or settings view (IS-02).
- Live data. I could not check whether any company has unticked "require exam pass" (IS-01), or whether live already has PGs from more than one company (IS-03).
- Super Admin "x-tenant-id" impersonation, which belongs to the auth auditor.
- The exact request body size limit. main.ts sets none, so the framework default of about 100 KB is assumed (UNVERIFIED).
- Whether any public route exposes batch ids, which would raise the likelihood of IS-04.
- Nothing was run (no server, no tests, no browser). The React 19 blocking of javascript: links was not browser-tested.
