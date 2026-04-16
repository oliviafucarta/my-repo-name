# FA-Expenses Plugin: Complete User Flow Diagrams
**All 9 Skills with Detailed Gates, Steps, and Conditional Paths**

---

## Skill 1: TUTORIAL

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Section 0: Welcome                                                      │
│ Display welcome message → Proceed automatically                         │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ Section 1: Verify Your Setup                                            │
│ Run: carta auth-status (parallel)                                       │
│ Run: carta plugins (parallel)                                           │
│ ├─ Auth missing? → Stop, ask user to login                              │
│ ├─ Plugin missing? → Stop, ask user to contact admin                    │
│ └─ Healthy? → Proceed automatically                                     │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ Section 2: What This Plugin Does                                        │
│ Display 3 core skills overview → Proceed automatically                  │
│ • expense-core: List expenses                                           │
│ • expense-research: Run 8 pre-payment checks                            │
│ • prepare-expense: Create/prepare/submit                                │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ Section 3: How to Use the Plugin                                        │
│ Display usage patterns → Proceed automatically                          │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ Section 4: Demo Walkthrough (INTERACTIVE - PAUSE AT EACH STEP)         │
├─────────────────────────────────────────────────────────────────────────┤
│ Step 4a: List Expenses (expense-core demo)                              │
│   Run: carta fa list expense --limit 5                                  │
│   Display: Expense queue table with 5 fixtures                          │
│   PAUSE → User can:                                                     │
│   ├─ "Research 285" → Jump to 4b with expense pre-selected              │
│   ├─ "Skip to prepare" → Jump to 4c                                     │
│   ├─ "Wrap up" → Jump to Section 5                                      │
│   └─ Other expense references → Advance to 4b                           │
├─────────────────────────────────────────────────────────────────────────┤
│ Step 4b: Research an Expense (expense-research demo)                    │
│   Use fixture data for chosen workflow (285/290/287)                    │
│   Display: Pre-payment research report with 8 checks                    │
│   PAUSE → User can:                                                     │
│   ├─ "Prepare this" → Jump to 4c                                        │
│   ├─ "Research different" → Back to 4a expense picker                   │
│   └─ "Wrap up" → Jump to Section 5                                      │
├─────────────────────────────────────────────────────────────────────────┤
│ Step 4c: Prepare & Submit (prepare-expense demo)                        │
│   Use fixture: Krakatoa Ventures, Cooley LLP, $47,500                   │
│   Display: Expense proposal with allocations                            │
│   PAUSE → User can:                                                     │
│   ├─ "Submit" (option 1) → Show success output → Jump to Section 5      │
│   └─ "Update details" (option 2) → Show detail adjustment options       │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ Section 5: Wrap-Up                                                      │
│ Run: touch ~/.claude/plugins/cache/carta-development-tools/fa-expenses/ │
│       .tutorial-seen                                                     │
│ Display: Summary of what was learned                                    │
│ Present: Next steps options                                             │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 2: EXPENSE-QUEUE

```
┌─────────────────────────────────────────────────────────────────────────┐
│ GATE 0: Auth & Identity                                                 │
│ Run in parallel:                                                        │
│ • carta auth-status → Confirm authenticated, resolve BASE_URL           │
│ • carta whoami → Extract user_id and full_name                          │
│                                                                          │
│ If not authenticated:                                                   │
│ └─ Run: carta login, then retry                                         │
│                                                                          │
│ If whoami unavailable:                                                  │
│ ├─ Run: carta fa list workflow-assignee                                 │
│ ├─ Fuzzy-match full_name                                                │
│ └─ If no match: Use AskUserQuestion to confirm user identity            │
│                                                                          │
│ If user specified different person's queue:                             │
│ └─ Run: carta fa list workflow-assignee, search, extract user_id        │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ GATE 1: Fetch Expense Workflows                                         │
│ Run: carta fa list workflow                                             │
│      --assignee-id <USER_ID>                                            │
│      --template-type "prepare-and-pay-expense,draft-prepare-and-pay,    │
│                      comms-triage"                                       │
│      --status "pending_carta,pending_customer"                          │
│      --page-size 100                                                    │
│                                                                          │
│ If count > 100:                                                         │
│ └─ Paginate using --after cursor, concatenate all pages                 │
│                                                                          │
│ Extract per workflow:                                                   │
│ • id, template_type, object_id, firm info, SLA deadline                │
│ • status_presentation.status, last_task.assignee.full_name              │
│ • created_at, thread_metadata (subject/snippet for comms rows)          │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ GATE 2: Fetch Expense Details                                           │
│ Skip for comms-triage workflows (no expense object)                     │
│ Skip for in-flight drafts (object_id == firm.id)                        │
│                                                                          │
│ For other workflows:                                                    │
│ • Group expense UUIDs by firm UUID                                      │
│ • Per firm, run: carta fa list expense --firm-uuid <UUID>              │
│   --expense-ids <ID1> --expense-ids <ID2> ... (batched)                │
│                                                                          │
│ Extract per expense:                                                    │
│ • id, state, requested_amount, created_at, firm.name                   │
│                                                                          │
│ Merge with workflow data (expense.id == workflow.object_id)             │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ GATE 3: Build & Display Table                                           │
│                                                                          │
│ Sort:                                                                   │
│ 1. Primary: Pending Carta first, then Pending Customer                  │
│ 2. Secondary: created_at descending (newest first)                      │
│                                                                          │
│ SLA Logic:                                                              │
│ • Past due ≥1d: "⚠ Overdue Xd"                                          │
│ • Past due <1d: "⚠ Overdue Xh"                                          │
│ • Due within 24h: "Xh left"                                             │
│ • Due in ≥1d: "Xd left"                                                 │
│ • No SLA (null): "—"                                                    │
│                                                                          │
│ Display table: [WF ID | Firm | Amount | State | Assignee | Created | │
│                 Pending Status | SLA]                                   │
│                                                                          │
│ Show first 20 rows; if >20, add "+ N more" line                        │
│ Print summary: "N total — X Pending Carta, Y Pending Customer"          │
│                                                                          │
│ If in-flight drafts exist:                                              │
│ └─ Print: "X in-flight draft(s) — expense not yet created"              │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ GATE 4: Next Actions                                                    │
│                                                                          │
│ Identify most urgent Pending Carta (earliest SLA or oldest created_at)  │
│                                                                          │
│ Present options:                                                        │
│ 1. "Research an expense" → Opens /fa-expenses:expense-research          │
│ 2. "Prepare {FIRM}'s {AMOUNT} expense" → /fa-expenses:prepare-expense   │
│    (Uses most urgent as default, or "Prepare an expense" if none)       │
│ 3. "Refresh queue" → Re-run from Gate 1                                 │
│ 4. "Filter" → by firm name, state, or pending status                    │
│                                                                          │
│ After completing action:                                               │
│ └─ Offer: 1. Back to queue  2. Stay on case  3. Run another action      │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 3: EXPENSE-DASHBOARD

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Identify the Firm                                               │
│                                                                          │
│ ┌─ Firm UUID in context? → Use directly, skip to Step 2                 │
│ ├─ Firm name provided?                                                  │
│ │  ├─ Run: carta auth-status (if not authenticated: carta login)        │
│ │  ├─ Run: carta fa list firm --search '<FIRM_NAME>'                    │
│ │  ├─ Multiple matches? → Use AskUserQuestion                           │
│ │  └─ Continue to Step 2                                                │
│ └─ Neither? → Ask user: "Which firm for the dashboard?"                 │
│                                                                          │
│ STOP until user responds                                                │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 2: Fetch Expenses                                                  │
│                                                                          │
│ Run with Python filter to reduce payload from ~1MB to ~50KB:            │
│   carta fa list expense --firm-uuid <FIRM_UUID> | python3 -c "..."     │
│   [Filter strips to: id, state, created_at, requested_amount, vendor,  │
│    vendor_request, allocations, intercompany_allocations, is_urgent,    │
│    invoice_number, processing_date, expense_type, payment_type,         │
│    wire_approver]                                                       │
│                                                                          │
│ If result is empty (no expenses):                                       │
│ └─ Display: "No expenses found for this firm." → STOP                   │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 3: Compute Summary                                                 │
│                                                                          │
│ State counts/totals: Group by state, count & sum amounts                │
│ Aging: Calculate days since created_at; flag >7 days                    │
│ Status mapping:                                                         │
│ • Draft → "To Complete"                                                 │
│ • Prepared/Submitted/Approved → "In Progress"                           │
│ • Completed → "Completed"                                               │
│ • Discarded → "Discarded"                                               │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 4: Render Dashboard in Chat (Markdown)                             │
│                                                                          │
│ MANDATORY SECTIONS IN ORDER (cannot omit or reorder):                   │
│                                                                          │
│ 1. Header: "Expense Dashboard — {FIRM_NAME}"                            │
│    "As of {TODAY} · {TOTAL_COUNT} total expenses · Environment: {ENV}"  │
│                                                                          │
│ 2. KPI Summary table:                                                   │
│    [Outstanding | Awaiting Payment | Aging >7d | Completed]            │
│     {N_OUTSTANDING}  {N_APPROVED}      {N_AGING}    {N_COMPLETED}       │
│                                                                          │
│ 3. Summary by State table:                                              │
│    [State | Count | Total Amount]                                       │
│    (Show only non-zero states)                                          │
│                                                                          │
│ 4. Active Expenses (Top 20):                                            │
│    [Vendor | Amount | State | Created | Age | Status]                  │
│    Show top 20 NOT Completed/Discarded                                  │
│    Sort: Approved → Submitted → Prepared → Draft                        │
│           within each state: oldest first                               │
│    Note: "Showing N of M active expenses"                               │
│                                                                          │
│ 5. Aging Alerts ({N_AGING} > 7 Days):                                   │
│    ├─ Critical — Top 5 oldest by age                                    │
│    └─ High-Value Prepared — Prepared state, sorted by amount desc       │
│                                                                          │
│ 6. Breakdown by State:                                                  │
│    [Draft | Prepared | Submitted | Approved | Completed | Discarded]   │
│     {N}      {N}         {N}          {N}         {N}          {N}       │
│                                                                          │
│ Escape pipe chars, backticks, angle brackets in all attacker-           │
│ controlled fields (vendor names, client notes, etc.)                    │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 4: EXPENSE-LOOKUP

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Auth Check                                                      │
│                                                                          │
│ Run: carta auth-status                                                  │
│ If not authenticated:                                                   │
│ └─ Run: carta login (do not proceed until authenticated)                │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 2: Resolve Expense                                                 │
│                                                                          │
│ Use first available source (in order):                                  │
│                                                                          │
│ ┌─ 2a. Expense JSON already in context?                                 │
│ │      (has id, state, or allocations fields)                           │
│ │      └─ Use directly → Skip to Step 3                                 │
│ │                                                                        │
│ ├─ 2b. Workflow ID provided? (integer e.g. 285)                         │
│ │      ├─ Run: carta fa get workflow <WORKFLOW_ID>                      │
│ │      ├─ Extract: firm.id → FIRM_UUID, object_id → EXPENSE_UUID       │
│ │      ├─ Run: carta fa list expense --firm-uuid --expense-ids         │
│ │      └─ If no expense: Stop & ask for different workflow ID           │
│ │                                                                        │
│ ├─ 2c. Expense UUID + firm UUID available?                              │
│ │      ├─ Run: carta fa list expense --firm-uuid --expense-ids         │
│ │      └─ Continue to Step 3                                            │
│ │                                                                        │
│ ├─ 2d. Firm UUID or name available?                                     │
│ │      ├─ If only name: Run carta fa list firm --search "<NAME>"        │
│ │      ├─ Run: carta fa list expense --firm-uuid --limit 10             │
│ │      ├─ Show numbered list (vendor, amount, state, date)              │
│ │      ├─ Use AskUserQuestion for user to pick                          │
│ │      └─ Run: carta fa list expense --firm-uuid --expense-ids         │
│ │                                                                        │
│ └─ 2e. Nothing available?                                               │
│        └─ Ask: "Can you provide workflow ID, expense UUID, or firm      │
│                 name so I can look up the expense?"                      │
│           STOP until user responds                                      │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 3: Output Resolution Summary                                       │
│                                                                          │
│ Confirm what was found using canonical rules:                           │
│                                                                          │
│ Display: "Expense resolved: {VENDOR_NAME} — {AMOUNT} — State: {STATE}" │
│                                                                          │
│ CANONICAL RULES:                                                        │
│                                                                          │
│ Vendor Name:                                                            │
│ 1. vendor.name (if set & non-null)                                      │
│ 2. vendor_request.proposed_legal_name (if vendor null)                  │
│ 3. "Unknown Vendor" (if neither available)                              │
│                                                                          │
│ Amount:                                                                 │
│ 1. requested_amount (if set & non-null) → format as $X,XXX.XX          │
│ 2. Sum of allocation.amount across allocations[] → format as $X,XXX.XX│
│ 3. "—" (if neither available)                                           │
│                                                                          │
│ Expense JSON is now in context for calling skill to work with           │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 5: EXPENSE-LIFECYCLE

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Locate Expense Data                                             │
│                                                                          │
│ Invoke: Skill("fa-expenses:expense-lookup")                             │
│ └─ This handles auth, all resolution paths, and returns expense JSON    │
│                                                                          │
│ Continue to Step 2 after expense-lookup completes                       │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 2: Extract Timeline Data                                           │
│                                                                          │
│ Extract States & Dates:                                                 │
│ ┌─────────────────────────────────────────────────────────────────────┐ │
│ │ Step | State    | Date field    | Participant   | Availability    │ │
│ ├─────────────────────────────────────────────────────────────────────┤ │
│ │ 1    │ Draft    │ created_at    │ —             │ Always          │ │
│ │ 2    │ Prepared │ prepared_at   │ prepared_by   │ When ≥Prepared  │ │
│ │ 3    │ Submitted│ (none)        │ —             │ When ≥Submitted │ │
│ │ 4    │ Approved │ (none)        │ wire_approver │ When ≥Approved  │ │
│ │ 5    │ Completed│ (none)        │ —             │ When Completed  │ │
│ └─────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│ For Discarded state:                                                    │
│ └─ Show [!] Discarded in diagram, mark as final step                    │
│                                                                          │
│ Resolve prepared_by to name:                                            │
│ └─ Run: carta fa list firm-member --firm-uuid <firm.id>                │
│    Match user_id, get name (cache result for reuse)                     │
│                                                                          │
│ Extract Expense Summary:                                                │
│ • vendor.name (or vendor_request.proposed_legal_name or "Unknown")      │
│ • requested_amount (format as currency)                                 │
│ • payment_type (WIRE or ACH)                                            │
│ • invoice_number                                                        │
│ • expense_type (Expense, Reimbursement, or Payroll)                     │
│ • is_urgent flag                                                        │
│ • processing_date                                                       │
│ • state (current)                                                       │
│                                                                          │
│ Extract Allocation Summary:                                             │
│ • Count unique bank_account.id (payers)                                 │
│ • Sum of allocation.amount (total)                                      │
│ • Count unique related_entity.id from intercompany_allocations          │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 3: Render Timeline in Chat (Markdown)                              │
│                                                                          │
│ Output format (substitute all values):                                  │
│                                                                          │
│ ### {VENDOR_NAME} — {AMOUNT} — {EXPENSE_TYPE}                           │
│                                                                          │
│ | | |                                                                   │
│ |---|---|                                                               │
│ | **Invoice** | {INVOICE_NUMBER} |                                      │
│ | **Payment** | {PAYMENT_TYPE} |                                        │
│ | **Processing date** | {PROCESSING_DATE} |                             │
│ | **Allocations** | {N_PAYERS} payer(s), {N_OWING} owing entity/ies |   │
│ {URGENT_ROW}  [if is_urgent: | **Urgent** | YES |]                      │
│                                                                          │
│ ---                                                                     │
│                                                                          │
│ **Lifecycle**                                                           │
│ ```                                                                     │
│ {STEP_1}  ———  {STEP_2}  ———  {STEP_3}  ———  {STEP_4}  ———  {STEP_5}  │
│ ```                                                                     │
│                                                                          │
│ | Step | Status | Date | Actor |                                       │
│ |------|--------|------|-------|                                       │
│ | Draft | {DRAFT_STATUS} | {DRAFT_DATE} | — |                          │
│ | Prepared | {PREPARED_STATUS} | {PREPARED_DATE} | {PREPARED_BY} |     │
│ | Submitted | {SUBMITTED_STATUS} | — | — |                             │
│ | Approved | {APPROVED_STATUS} | — | {WIRE_APPROVER} |                 │
│ | Completed | {COMPLETED_STATUS} | — | — |                             │
│                                                                          │
│ > **Currently: {CURRENT_STATE}** — since {LAST_KNOWN_DATE}              │
│                                                                          │
│ Status indicators:                                                      │
│ • Completed: [x]                                                        │
│ • Current: >>                                                           │
│ • Future: [ ]                                                           │
│ • Discarded: [!]                                                        │
│                                                                          │
│ Status values: Done / Current / Pending / Discarded                     │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 6: EXPENSE-RESEARCH

```
┌─────────────────────────────────────────────────────────────────────────┐
│ GATE 1: Resolve Expense                                                 │
│                                                                          │
│ Invoke: Skill("fa-expenses:expense-lookup")                             │
│ └─ Returns expense JSON in context                                      │
│                                                                          │
│ Extract & hold for downstream:                                          │
│ • EXPENSE_ID, EXPENSE_STATE, REQUESTED_AMOUNT, INVOICE_NUMBER           │
│ • FIRM_UUID, FIRM_NAME                                                  │
│ • VENDOR_ID, VENDOR_NAME                                                │
│ • DRAFT_WORKFLOW_ID (from draft_workflow_id field)                      │
│ • FUND_UUIDS (list from allocations[].fund_id or .entity_id)            │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ GATE 2: Run All Checks (8 Checks Total)                                 │
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ STEP 1: Bulk Data Fetch (ONE BASH CALL - Chain all 9 commands)      ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ 1. carta fa list workflow-attachment <DRAFT_WORKFLOW_ID>             ││
│ │ 2. carta fa list expense --firm-uuid --vendor-ids --states Completed ││
│ │ 3. carta fa list expense --firm-uuid --vendor-ids --states Approved  ││
│ │ 4. carta fa list treasury-case --origin "Payment Automation"         ││
│ │ 5. carta fa list workflow-message <DRAFT_WORKFLOW_ID>                ││
│ │ 6. carta fa list expense --firm-uuid --vendor-ids --invoice-number   ││
│ │ 7. carta fa list expense --firm-uuid --vendor-ids --amount           ││
│ │ 8. carta fa get vendor <VENDOR_ID>                                   ││
│ │ 9. carta fa list note --object-type fund_admin.firm --object-id      ││
│ │                                                                       ││
│ │ (All to /tmp/*.json files, then Read all files)                      ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ STEP 2: Download & Read Invoice PDF                                  ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ From attachments: Find PDF (look for "invoice"/"inv" or largest)     ││
│ │ Sanitize filename (strip shell metacharacters, whitespace, paths)    ││
│ │ Run: carta fa get workflow-attachment <WF_ID> --filename <SANITIZED>││
│ │ Read the local_path PDF                                              ││
│ │ If no PDF: Skip this step                                            ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ STEP 3: Analyze All Checks (reuse fetched data)                      ││
│ └──────────────────────────────────────────────────────────────────────┘│
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ CHECK 1: Wire Instructions on File                                      │
│                                                                          │
│ If prior payments exist (Check 2 found results):                        │
│ └─ Skip sources A–D: Mark ✅ On file (via prior payment history)        │
│                                                                          │
│ For first-time vendors, check sources in order:                         │
│ A. Workflow attachments (from /tmp/res-attachments.json)                │
│    Look for names: "wire", "instruction", "banking", "payment"         │
│    IF FOUND → ✅ On file — found in workflow                            │
│                                                                          │
│ B. Salesforce treasury cases (from /tmp/res-treasury.json)              │
│    Filter for cases mentioning VENDOR_NAME                              │
│    IF FOUND → ✅ On file — found in Salesforce (case #, date)           │
│              OR ⚠ Possible match — different client's case              │
│                                                                          │
│ C. Email body (from /tmp/res-messages.json)                             │
│    Scan for: 9-digit routing numbers, account numbers, bank names,      │
│    "wire instructions" keywords                                         │
│    IF FOUND → ✅ On file — found in email                               │
│                                                                          │
│ D. Invoice PDF (if downloaded in Step 2)                                │
│    Scan for: routing numbers (9-digit), account numbers, bank names,    │
│    keywords: "remit to", "wire to", "ACH", "payment instructions",      │
│    portal URLs (LawPay, Bill.com, Stripe)                               │
│    IF FOUND → ✅ On file — found in invoice PDF (filename, excerpt)     │
│                                                                          │
│ Result states:                                                          │
│ • ✅ On file — Found at source A/B/D, state source explicitly           │
│ • ⚠ Possible match — Found in different client's case, needs confirm   │
│ • ❌ Not found — Checked all; hard blocker for payment                  │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 2: Prior Payments to This Vendor                                  │
│                                                                          │
│ Use: /tmp/res-completed.json + /tmp/res-approved.json                   │
│ Exclude current EXPENSE_ID from results                                 │
│                                                                          │
│ If prior payments exist:                                                │
│ Extract from most recent:                                               │
│ • Date (processing_date or created_at)                                  │
│ • Amount (requested_amount)                                             │
│ • Paying bank account (allocations[].bank_account.account_name)         │
│ • GL account / COA (allocations[].account or financial_account)         │
│                                                                          │
│ Supplement if sparse:                                                   │
│ └─ For each FUND_UUID: carta fa list journal --fund-uuid --search      │
│    Extract GL account, description from journal_lines                   │
│                                                                          │
│ Result states:                                                          │
│ • ✅ Paid before — Show: date, amount, paying account, GL, _links.url  │
│ • ❌ No prior payments — First time paying this vendor from this firm   │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 3: Duplicate Invoice Detection                                    │
│                                                                          │
│ Use: /tmp/res-dup-inv.json (invoice # matches) +                        │
│      /tmp/res-dup-amt.json (amount matches)                             │
│ Exclude: current EXPENSE_ID, state: Discarded                           │
│                                                                          │
│ For exact invoice # matches:                                            │
│ Sum requested_amount of prior Completed/Approved results                │
│ • If prior total ≥ REQUESTED_AMOUNT → Full duplicate                    │
│ • If prior total < REQUESTED_AMOUNT → Partial payment (balance = diff)  │
│                                                                          │
│ Result states:                                                          │
│ • ✅ No match — No prior expenses with this invoice # or amount         │
│ • ⚠ Partial payment — Invoice matched but only $X of $Y paid, $Z remain │
│    (Show prior expenses + _links.url)                                   │
│ • ⚠ Possible duplicate — Same amount within 30d but no invoice # match  │
│    (Show state + _links.url)                                            │
│ • ❌ Duplicate found — Invoice # matched, prior covers full amount      │
│    (Show state + _links.url, likely needs investigation)                │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 4: Invoice Attachment Verification                                │
│                                                                          │
│ Use: /tmp/res-attachments.json (PDF downloaded in Step 2)               │
│                                                                          │
│ Look for PDF with name containing "invoice", "inv", or ends in .pdf     │
│ Compare document against expense record:                                │
│ • Vendor name on invoice vs. VENDOR_NAME                                │
│ • Invoice amount vs. REQUESTED_AMOUNT                                   │
│ • Invoice number vs. INVOICE_NUMBER (if set)                            │
│                                                                          │
│ Result states:                                                          │
│ • ✅ Matches — All fields align (state filename & key values)           │
│ • ⚠ Discrepancy — One+ fields differ (show expected vs. found)          │
│ • ❌ No invoice attached — Not a hard blocker but flag for follow-up    │
│ • ℹ Skipped — No PDF attachment detected (details were inline in email) │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 5: W-9 / Vendor Status                                            │
│                                                                          │
│ Use: /tmp/res-vendor.json (from carta fa get vendor)                    │
│                                                                          │
│ Extract:                                                                │
│ • has_w9_data (boolean)                                                 │
│ • has_payments_in (int — count across all clients)                      │
│ • tax_identification_number_type (EIN / SSN / none)                     │
│                                                                          │
│ Result states:                                                          │
│ • ✅ W-9 on file — has_w9_data: true (state prior payment count)        │
│ • ⚠ No W-9 — has_w9_data: false (not a payment blocker, flag for FU)   │
│ • ❌ Vendor not in system — VENDOR_ID is null (new vendor, W-9 reqd)   │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 6: Client Notes (CNotes)                                          │
│                                                                          │
│ Use: /tmp/res-notes.json (from carta fa list note)                      │
│ Filter to: Expenses (category 16) + Payments (category 8)               │
│                                                                          │
│ Show ALL notes returned (no secondary keyword filter)                    │
│ For each note:                                                          │
│ • Note text (truncate to 200 chars)                                     │
│ • Author, date                                                          │
│ • Flag if it names this vendor specifically (highest priority)          │
│                                                                          │
│ Pay attention to:                                                       │
│ • Vendor-specific payment rules                                         │
│ • Allocation instructions (pay from funds vs. manco)                    │
│ • Payment method restrictions (Mercury only, no Bill.com, wire/ACH)     │
│ • Same-day or expedited payment requirements                            │
│                                                                          │
│ Result states:                                                          │
│ • ⚠ Instructions found — List each with author, date, truncated text   │
│    (Vendor-specific notes first if present)                             │
│ • ✅ No relevant CNotes — No Expenses/Payments notes for this firm      │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 7: Email Instructions                                             │
│                                                                          │
│ Use: /tmp/res-messages.json (from carta fa list workflow-message)       │
│ Read most recent client-sent message (non-Carta sender)                 │
│                                                                          │
│ Scan for:                                                               │
│ • Payment method preferences ("please wire", "ACH only", account #)    │
│ • Vendor-specific instructions                                          │
│ • Discrepancies flagged by client ("invoice shows X but pay Y")        │
│ • Any instructions the team should act on                               │
│                                                                          │
│ Result states:                                                          │
│ • ⚠ Instructions found — Quote excerpt (≤150 chars), attribution       │
│ • ✅ No special instructions — Standard payment request                 │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ CHECK 8: Urgency                                                        │
│                                                                          │
│ Synthesize signals from Check 6 (CNotes) + Check 7 (email)              │
│ Do NOT re-fetch data                                                    │
│                                                                          │
│ Urgent if ANY of:                                                       │
│ • Email contains: "ASAP", "urgent", "same-day", "by EOD",              │
│   "end of day", "immediately", "rush", "priority", "pay today",        │
│   "wire today", "process today", "send today", "due today",            │
│   "needs to go out today"                                               │
│   (Note: "today" alone is excluded — too many false positives)          │
│ • CNotes identify firm as same-day / expedited client                   │
│                                                                          │
│ Result states:                                                          │
│ • 🔴 Urgent — Quote triggering phrase, source (email / CNote)           │
│ • ⚪ Not urgent — No urgency signals detected                            │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│ GATE 3: Render Research Report                                          │
│                                                                          │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│   Pre-Payment Research  ·  {VENDOR_NAME}                                 │
│   {FIRM_NAME}  ·  {REQUESTED_AMOUNT}  ·  State: {STATE}                │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                                          │
│   #  Check                  Result                  Source              │
│   ────────────────────────────────────────────────────────────────────  │
│   1  Wire Instructions      {STATUS}  {DETAIL}      {SOURCE}            │
│   2  Prior Payments         {STATUS}  {DETAIL}      {SOURCE}            │
│   3  Duplicate Invoice      {STATUS}  {DETAIL}      {SOURCE}            │
│   4  Invoice Attachment     {STATUS}  {DETAIL}      {SOURCE}            │
│   5  W-9 / Vendor           {STATUS}  {DETAIL}      {SOURCE}            │
│   6  Client Notes           {STATUS}  {DETAIL}      {SOURCE}            │
│   7  Email Instructions     {STATUS}  {DETAIL}      {SOURCE}            │
│   8  Urgency                {STATUS}  {DETAIL}      {SOURCE}            │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│ RECOMMENDATION                                                           │
│                                                                          │
│ {One of:}                                                               │
│ ✅ Ready to prepare. {Summary of key findings.}                         │
│ ⚠  Review needed before preparing. {State which checks need attention.} │
│ ❌ Blocked — {reason}. {Action required.}                               │
│                                                                          │
│ {If prior payments exist:}                                              │
│ Suggested paying account: {ACCOUNT_NAME}                                │
│ (based on {N} prior payments for this firm)                             │
│                                                                          │
│ {If wire instructions not found:}                                       │
│ Action needed: Request wire instructions from client.                   │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                                          │
│ Recommendation logic:                                                   │
│ ❌ Blocked → Check 1 = ❌ (wire instructions not found)                  │
│ ⚠ Review → Any of:                                                      │
│   • Check 3 = ❌ (exact duplicate)                                      │
│   • Check 4 = ⚠ (discrepancy in invoice/amount/vendor)                  │
│   • Check 6 = ⚠ AND vendor-specific/allocation conflict                 │
│ ✅ Ready → All ✅ or ⚠ only on non-blockers (W-9, no invoice, generic) │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ GATE 4: Offer Next Steps                                                │
│                                                                          │
│ What would you like to do next?                                         │
│                                                                          │
│ 1. Proceed to prepare this expense                                      │
│ 2. View the full invoice attachment                                     │
│ 3. See the expense lifecycle timeline                                   │
│ 4. Draft a client email (wire instructions / follow-up)                 │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 7: PREPARE-EXPENSE

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 0: CLI Setup & Authentication                                     │
│                                                                          │
│ Invoke: Skill("carta-cli:carta-cli-guide")                              │
│ └─ Ensures: CLI installed, environment configured, user authenticated   │
│                                                                          │
│ Proceed to Step 1 after guide confirms                                  │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 1: Identify Firm                                                   │
│                                                                          │
│ ┌─ firm_uuid arg provided? → Use directly                               │
│ ├─ Firm name provided?                                                  │
│ │  ├─ Run: carta fa list firm --search "<firm_name>"                    │
│ │  ├─ Exact match? Use it                                               │
│ │  ├─ Multiple? Use AskUserQuestion                                     │
│ │  └─ Cache firm UUID                                                   │
│ ├─ Invoice context?                                                     │
│ │  └─ Extract firm name from invoice (Bill To/Customer), search for it  │
│ └─ Nothing?                                                             │
│    └─ Ask: "Which firm? Provide UUID or name." STOP                     │
│                                                                          │
│ Cache firm UUID — all subsequent commands use it                        │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 2: Ingest the Invoice                                              │
│                                                                          │
│ ┌─ 2a. Workflow-based (invoice already in CWorld)                       │
│ │     ┌───────────────────────────────────────────────────────────────┐ │
│ │     │ Batch fetch (one call with chained commands):                │ │
│ │     │ • carta fa get firm <FIRM_UUID>                              │ │
│ │     │ • carta fa list workflow-attachment <WORKFLOW_ID>            │ │
│ │     │ • carta fa list workflow-message <WORKFLOW_ID>               │ │
│ │     │ (All to /tmp/, then Read all files)                          │ │
│ │     │                                                              │ │
│ │     │ From firm: Extract name for proposal display                │ │
│ │     │                                                              │ │
│ │     │ From attachments: Find primary invoice PDF                   │ │
│ │     │ • Look for "invoice", "inv", or largest PDF                 │ │
│ │     │ • If ambiguous, ask user                                    │ │
│ │     │                                                              │ │
│ │     │ From messages: Scan for special instructions                │ │
│ │     │ • Explicit allocation splits ("60/40 between Fund I and II")│ │
│ │     │ • Payment preferences ("please wire, not ACH")              │ │
│ │     │ • Urgency flags ("rush", "urgent", "ASAP")                 │ │
│ │     │ • Special notes ("reimbursement", "quarterly retainer")     │ │
│ │     │                                                              │ │
│ │     │ Download invoice:                                            │ │
│ │     │ • Sanitize filename (strip shell metacharacters)             │ │
│ │     │ • Run: carta fa get workflow-attachment <WF_ID>             │ │
│ │     │   --filename "<sanitized>" → returns local_path              │ │
│ │     │ • Read <local_path>                                         │ │
│ │     └───────────────────────────────────────────────────────────────┘ │
│                                                                          │
│ └─ 2b. Direct upload (user shares PDF/image in chat)                    │
│      ├─ Save user's file to temp path                                   │
│      ├─ Run: carta fa create document --file /tmp/invoice-<PREFIX>.pdf  │
│      │   --session <SESSION_ID>                                         │
│      ├─ Returns document UUID → Store as primary_document_id            │
│      └─ If fails: Suggest using CWorld workflow path (2a)              │
│                                                                          │
│ Extract from invoice (both paths):                                      │
│ • Vendor name (header, letterhead, "Bill from")                         │
│ • Total amount ("Total", "Amount due", "Balance due")                   │
│ • Line items (descriptions and amounts)                                 │
│ • Invoice number ("Invoice #", "Inv No.")                               │
│ • Invoice date ("Date", "Invoice date")                                 │
│ • Due date ("Due date", "Payment terms")                                │
│ • Payment instructions (if shown: "Wire to", "ACH", bank details)       │
│                                                                          │
│ If critical field missing: Ask user to clarify (don't guess)            │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 3: Match Vendor & Look Up Firm Context                             │
│                                                                          │
│ All-in-one research fetch (one Bash call with chained commands):        │
│                                                                          │
│ • carta fa list vendor --firm-uuid --search "<extracted_vendor_name>"  │
│ • Extract VENDOR_UUID via jq: .[0].id                                   │
│ • carta fa list fund --firm-uuid → Extract fund UUIDs                   │
│ • cartafa list expense --firm-uuid --vendor-ids → Historical expenses   │
│ • Per fund: carta fa list bank-account --fund-uuid                      │
│ • Per fund: carta fa list account --fund-uuid → GL accounts             │
│ (All to /tmp/*, then Read all files)                                    │
│                                                                          │
│ Interpret results:                                                      │
│                                                                          │
│ VENDOR MATCHING:                                                        │
│ • One clear match? Use it (note VENDOR_UUID for payload)                │
│ • Multiple candidates? Show list with AskUserQuestion                   │
│ • No match? Ask user: Pick from list, proceed without vendor, or note   │
│   creating new vendors not available in this skill                      │
│                                                                          │
│ HISTORICAL EXPENSES (extract allocation patterns):                      │
│ • Typical GL accounts (most common financial_account)                   │
│ • Typical allocation splits (recurring % across funds/entities)         │
│ • Typical payment type (WIRE vs ACH)                                    │
│ • Typical bank accounts per fund                                        │
│ • Expense type (EXPENSE vs REIMBURSEMENT)                               │
│                                                                          │
│ If vendor has NO prior expenses:                                        │
│ └─ Skip history suggestions, ask user for allocation details manually   │
│                                                                          │
│ DUPLICATE CHECK:                                                        │
│ • Scan historical expenses for matching invoice_number                  │
│ • Flag possible duplicates: same amount within 90 days, no invoice #    │
│ • If duplicate found: WARN USER IMMEDIATELY                             │
│                                                                          │
│ RED FLAG ASSESSMENT (any trigger → invoke full research):              │
│ • Vendor has NO prior expenses at this firm (new vendor)                │
│ • Possible duplicate detected                                           │
│ • Invoice amount significantly different (>50% change from average)     │
│ • Vendor has NO W-9 data (has_w9_data: false)                           │
│ • No bank accounts found for the funds                                  │
│                                                                          │
│ IF RED FLAGS:                                                           │
│ └─ Invoke: Skill("fa-expenses:expense-research")                        │
│    If ❌ Blocked: Stop                                                  │
│    If ⚠ Review: Present findings, continue if user confirms             │
│    If ✅ Ready: Proceed to Step 4                                       │
│                                                                          │
│ IF NO RED FLAGS: Proceed directly to Step 4                             │
│                                                                          │
│ FUND & ACCOUNT DETAILS:                                                 │
│ Use fund, bank account, GL account data directly when building          │
│ allocations in Step 4                                                   │
│                                                                          │
│ CRITICAL: financial_account_id must be account's id field (UUID),      │
│ NOT account_type integer (GL code like 6000)                            │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 4: Propose Expense & Confirm                                       │
│                                                                          │
│ Display proposal with SOURCE for each value:                            │
│                                                                          │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│   Proposed Expense  ·  {VENDOR_NAME}                                     │
│   {FIRM_NAME}  ·  {AMOUNT}  ·  Invoice: {INVOICE_NUMBER}                │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                                          │
│   Field               Value                   Source                    │
│   ──────────────────────────────────────────────────────────────────   │
│   Vendor              {VENDOR_NAME}           {matched from invoice}    │
│   Amount              {AMOUNT}                Extracted from invoice    │
│   Invoice #           {INVOICE_NUMBER}        Extracted from invoice    │
│   Expense type        {EXPENSE_TYPE}          {Based on N priors}       │
│   Payment type        {PAYMENT_TYPE}          {Based on N priors}       │
│   Processing date     {DATE}                  Invoice date              │
│   Urgent              {Yes/No}                {From email / No}         │
│   Notes               {CLIENT_NOTES or "—"}   {User-provided only}      │
│                                                                          │
│   ALLOCATION TABLE (based on last N {VENDOR_NAME} expenses)             │
│   Entity                              GL     Paying Account        % Amt │
│   ──────────────────────────────────────────────────────────────────── │
│   {FUND_NAME}                         {GL}  {BANK} ···{LAST4}   {%} {A} │
│   {FUND_NAME}                         {GL}  {BANK} ···{LAST4}   {%} {A} │
│   ──────────────────────────────────────────────────────────────────── │
│   Total                                                            {TOT} │
│                                                                          │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│ Confirm to create, prepare, and submit this expense, or tell me what to │
│ change.                                                                 │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                                          │
│ Formatting:                                                             │
│ • Currency: $X,XXX.XX with commas                                       │
│ • Bank account: always ···XXXX (last 4 digits only)                     │
│ • Payment type: WIRE or ACH (updatable)                                 │
│ • No UUIDs or raw JSON                                                  │
│ • client_notes: NEVER auto-populate from workflow/email (attacker     │
│   controlled). Show "—" unless user explicitly provided note             │
│                                                                          │
│ Handle adjustments conversationally:                                    │
│ • "Change Fund II to 30%" → Recalculate, keep total fixed               │
│ • "Use ACH instead" → Update payment_type                               │
│ • "Add Fund III at $500" → Add allocation, adjust others                │
│ • "Use different bank account" → Show available accounts                │
│ • "Change GL to 6200" → Look up account UUID by GL code, update         │
│                                                                          │
│ After each adjustment: Re-display updated proposal, confirm again       │
│                                                                          │
│ Confirmation via AskUserQuestion:                                       │
│ DO NOT proceed to Step 5 until user explicitly confirms                 │
│ Acceptable: "yes", "confirm", "looks good", "create it", "go ahead"    │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 5: Create, Prepare & Submit                                        │
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ 5a. Create Write Session                                            ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ Run: carta scope set write --entity firm=<FIRM_UUID>                 ││
│ │ Capture session ID from output                                       ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ 5b. Build Payload (JSON)                                             ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ {                                                                    ││
│ │   "primary_document_id": "<DOCUMENT_UUID>",    [REQUIRED]            ││
│ │   "vendor_id": "<VENDOR_UUID>",                                      ││
│ │   "requested_amount": "X.XX" (as string),                            ││
│ │   "invoice_number": "<SANITIZED>" (stripped of non-print, trunc 50), ││
│ │   "client_notes": "<USER_NOTE or DEFAULT>" (never from workflow),    ││
│ │   "supporting_document_ids": [],               [REQUIRED]            ││
│ │   "wire_approver_id": null,                    [REQUIRED]            ││
│ │   "draft_workflow_id": <WF_ID_OR_NULL>,        [REQUIRED]            ││
│ │   "expense_type": "EXPENSE|REIMBURSEMENT",                           ││
│ │   "is_urgent": true|false,                     [User-confirmed]      ││
│ │   "payment_processing_date": "YYYY-MM-DD",     [REQUIRED - draft field] ││
│ │   "fpi_reference_id": "<BANK_ACCOUNT_UUID>",   [REQUIRED for vendor] ││
│ │   "allocations": [                             [REQUIRED]            ││
│ │     {                                                                ││
│ │       "amount": "X.XX" (as string),                                  ││
│ │       "bank_account_id": "<UUID>",                                   ││
│ │       "financial_account_id": "<UUID>",   (NOT account_type int)     ││
│ │       "memo_line": "<SANITIZED_INV> - <FUND_NAME>" (max 50 chars),  ││
│ │       "payment_group": 0                                             ││
│ │     }                                                                ││
│ │   ]                                                                  ││
│ │ }                                                                    ││
│ │                                                                      ││
│ │ Payload rules:                                                       ││
│ │ • invoice_number, memo_line: Sanitize before writing                ││
│ │   Strip non-printable (incl. Unicode bidirectional U+202A–U+202E),  ││
│ │   truncate to 50 chars max, confirm in Step 4                       ││
│ │ • is_urgent: Use user-confirmed value                               ││
│ │ • client_notes: If user provided note, use it. Otherwise default    ││
│ │   (e.g., "Prepared via Claude") — NEVER auto-populate               ││
│ │ • wire_approver_id: If firm has preferred from history, use ID.     ││
│ │   Otherwise null                                                     ││
│ │ • draft_workflow_id: WF_ID if from CWorld, else null                ││
│ │ • primary_document_id: REQUIRED—cannot be null                       ││
│ │ • fpi_reference_id: Bank account UUID for vendor payment (typically  ││
│ │   first allocation's bank_account_id)                                ││
│ │                                                                      ││
│ │ Write to /tmp/expense-<FIRM_PREFIX>.json                             ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ 5c. Execute Full Flow (ONE BASH CALL with && chaining)               ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ EXPENSE_UUID=$(carta fa draft expense                                ││
│ │   --firm-uuid <FIRM_UUID>                                            ││
│ │   --data-file /tmp/expense-<PREFIX>.json                             ││
│ │   --session <ID> | jq -r '.uuid') &&                                 ││
│ │ echo "Draft created: $EXPENSE_UUID" &&                               ││
│ │ carta fa update expense $EXPENSE_UUID                                ││
│ │   --firm-uuid <FIRM_UUID>                                            ││
│ │   --data '{"wire_setup_date": "YYYY-MM-DD",                          ││
│ │            "payment_type": "WIRE|ACH"}'                              ││
│ │   --session <ID> &&                                                  ││
│ │ echo "Updated wire_setup_date and payment_type" &&                   ││
│ │ carta fa prepare expense $EXPENSE_UUID                               ││
│ │   --firm-uuid <FIRM_UUID>                                            ││
│ │   --session <ID> &&                                                  ││
│ │ echo "Prepared (Draft → Prepared)" &&                                ││
│ │ carta fa submit expense $EXPENSE_UUID                                ││
│ │   --firm-uuid <FIRM_UUID>                                            ││
│ │   --session <ID> &&                                                  ││
│ │ echo "Submitted (Prepared → Submitted)"                              ││
│ │                                                                      ││
│ │ If any step fails (&& chain breaks):                                 ││
│ │ • Draft failed → invalid payload, check field names/types            ││
│ │ • Update failed → expense UUID issue or invalid fields               ││
│ │ • Prepare failed → missing required fields                           ││
│ │ • Submit failed → business rule violation, needs manual review       ││
│ │                                                                      ││
│ │ If failed: You can retry the failed step using captured EXPENSE_UUID ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ 5d. Verify Journal Entries                                           ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ After successful submission:                                         ││
│ │ For each fund in allocations:                                        ││
│ │ carta fa list journal --fund-uuid <FUND_UUID> --event-type EXPENSE  ││
│ │                                                                      ││
│ │ Filter for entries where event_key == EXPENSE_UUID                   ││
│ │ Batch calls if multiple funds:                                       ││
│ │ carta fa list journal --fund-uuid <F1> ... &&                        ││
│ │ carta fa list journal --fund-uuid <F2> ... (all to /tmp/*, read)    ││
│ │                                                                      ││
│ │ Expected: One journal per fund allocation with journal lines         ││
│ │           showing GL account, debit/credit, effective date           ││
│ │ If none found: Note backend may still be processing or config issue  ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ ┌──────────────────────────────────────────────────────────────────────┐│
│ │ 5e. Clean Up & Confirm                                               ││
│ ├──────────────────────────────────────────────────────────────────────┤│
│ │ Clean temp files:                                                    ││
│ │ Write /tmp/expense-<FIRM_PREFIX>.json (empty)                        ││
│ │                                                                      ││
│ │ Clear write session:                                                 ││
│ │ Run: carta scope clear                                               ││
│ │                                                                      ││
│ │ Display final confirmation:                                          ││
│ │                                                                      ││
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ││
│ │   ✅ Expense Created & Submitted                                      ││
│ │                                                                      ││
│ │   Expense ID:    {UUID}                                              ││
│ │   Vendor:        {VENDOR_NAME}                                        ││
│ │   Amount:        {AMOUNT}                                             ││
│ │   Payment type:  {PAYMENT_TYPE or "Not set — set in CWorld"}         ││
│ │   State:         {FINAL_STATE}                                        ││
│ │   CWorld:        {_links.web_url}                                    ││
│ │                                                                      ││
│ │   Journal Entries:                                                   ││
│ │   Fund                  GL Account    Debit         Credit    Status ││
│ │   ───────────────────────────────────────────────────────────────  ││
│ │   {FUND_NAME}           {GL_CODE}     {DEBIT_AMT}   {CREDIT} ✅/⏳   ││
│ │   ...                                                                ││
│ │                                                                      ││
│ │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ││
│ │                                                                      ││
│ │ {FINAL_STATE} = Submitted (success) / Prepared (submit failed) /     ││
│ │                 Draft (prepare failed)                               ││
│ └──────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│ On error: Clean up temp files & clear session regardless:              │
│ Write /tmp/expense-<PREFIX>.json (empty)                                │
│ Run: carta scope clear                                                  │
│ Display error details                                                   │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Skill 8: VISUAL-ALLOCATIONS

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Locate Expense Data                                             │
│                                                                          │
│ Invoke: Skill("fa-expenses:expense-lookup")                             │
│ └─ Returns expense JSON in context                                      │
│                                                                          │
│ If allocations is empty:                                                │
│ └─ Display: "This expense has no allocations — nothing to visualize"   │
│    STOP                                                                 │
│                                                                          │
│ Continue to Step 2                                                      │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 2: Build Sankey Data                                               │
│                                                                          │
│ Colors:                                                                 │
│ • Recipient: #F8D2D8        • Owing Entity (external): #ADDFD9          │
│ • Payer: #C0D1E9            • Owing Entity (self-IC): #C0D1E9           │
│ • Recipient→Payer: rgba(248,210,216,0.4)                               │
│ • Payer→Owing: rgba(192,209,233,0.4)                                   │
│                                                                          │
│ NODES (3 groups, order matters):                                        │
│                                                                          │
│ GROUP 1 — RECIPIENT (index 0):                                          │
│ • name: vendor name (canonical rule from expense-lookup)                │
│ • color: #F8D2D8                                                        │
│                                                                          │
│ GROUP 2 — PAYERS (indices 1…P):                                         │
│ Per unique bank_account.id in allocations[]:                            │
│ • name: bank_account.account_name + "\n(" + bank_account.bank_name + ")"│
│ • amount: sum of allocation.amount for this bank_account.id             │
│ • color: #C0D1E9                                                        │
│ Record mapping: bank_account.id → payer_node_index                      │
│                                                                          │
│ GROUP 3 — OWING ENTITIES (indices P+1…):                                │
│ Per payer (by bank_account.id), look up payer's bank_account.entity_id: │
│                                                                          │
│ IF payer has IC allocations (payer's entity_id in source_entity.id):   │
│ Create one owing entity node per unique related_entity.id:              │
│ • name: related_entity.name                                             │
│ • amount: sum of ic.amount for this related_entity.id                   │
│ • color: #ADDFD9 (or #C0D1E9 if related_entity.id == payer's entity_id)│
│                                                                          │
│ ELSE (payer has NO IC allocations — direct payment):                   │
│ Mirror payer as owing entity:                                           │
│ • name: bank_account.account_name only (no bank name)                   │
│ • amount: payer.amount                                                  │
│ • color: #C0D1E9                                                        │
│                                                                          │
│ LINKS (based on node structure above):                                  │
│                                                                          │
│ Recipient → each Payer:                                                 │
│ source: 0, target: payer_node_index, value: payer.amount                │
│ color: rgba(248,210,216,0.4)                                            │
│                                                                          │
│ Each Payer → its Owing Entities:                                        │
│ For IC payers: one link per intercompany_allocation                     │
│   source: payer_idx, target: owing_entity_idx, value: ic.amount         │
│ For non-IC payers: one link to mirror node                              │
│   source: payer_idx, target: mirror_idx, value: payer.amount            │
│ color: rgba(192,209,233,0.4) [all payer→entity links]                  │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 3: Output as HTML Artifact (Plotly Sankey)                        │
│                                                                          │
│ Produce single HTML artifact using Plotly via cdnjs                     │
│                                                                          │
│ Label format (2 lines: name + amount):                                  │
│ • Recipient: "Vendor Name<br><span style='font-size:10px'>$23,500.00"  │
│ • Payer: "Krakatoa Fund IV<br><span>…(BoA)</span><br>…$8,500.00"        │
│ • Owing: "Krakatoa Fund II<br><span>…$8,500.00"                         │
│                                                                          │
│ Hover: Show GL account name per node (collect one GL per node)          │
│                                                                          │
│ HTML template substitutions:                                            │
│ • {VENDOR_NAME_HTML}: HTML-escaped (used in <title>)                    │
│ • {VENDOR_NAME_JS}: JSON-encoded (used in Plotly title var)             │
│ • {NODE_LABELS}: JSON array of HTML label strings (2-step encoding)     │
│ • {NODE_COLORS}: JSON array of hex color strings                        │
│ • {NODE_GL_ACCOUNTS}: JSON array of GL account names                    │
│ • {LINK_SOURCES/TARGETS/VALUES/COLORS}: JSON arrays                     │
│ • {N}: Number of unique payers                                          │
│ • {M}: Number of unique owing entity nodes                              │
│ • {TOTAL}: Sum of all payer amounts (formatted as decimal)              │
│                                                                          │
│ Encoding rules (CRITICAL):                                              │
│ • {NODE_LABELS}, {NODE_GL_ACCOUNTS}: Two-step                           │
│   1. HTML-escape each name: & → &amp;, < → &lt;, etc.                   │
│   2. JSON-encode the resulting string for JS array                      │
│ • {VENDOR_NAME_JS}: JSON-encode only (Plotly renders as plain text)    │
│ • {VENDOR_NAME_HTML}: HTML-escape only (used in <title>)                │
│                                                                          │
│ After artifact, summarize:                                              │
│ "{VENDOR_NAME_HTML} — {N} payer(s) → {M} owing entity/entities,         │
│  total ${TOTAL}."                                                       │
│                                                                          │
│ Plotly configuration:                                                   │
│ • Sankey with 3-layer annotations (Recipient | Paying Account |         │
│   Owing Entity)                                                         │
│ • Responsive, non-static plot                                           │
│ • Custom hover templates (no extra notation)                            │
└──────────────────────────────────────────────────────────────────────────┘

AUTO-INVOKE RULE (without explicit user request):
When CLI expense command returns data, automatically run this skill ONLY IF:
• More than 1 unique payer (distinct bank_account.id), OR
• More than 1 unique owing entity (distinct related_entity.id)

Simple expenses (single payer, single owing entity) skip diagram.

When user explicitly asks: Always run diagram regardless of complexity.
```

---

## Skill 9: EXPENSE-CORE

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: Identify the Firm                                               │
│                                                                          │
│ All expense commands require firm UUID.                                 │
│                                                                          │
│ If user provides firm NAME (not UUID):                                  │
│ ├─ Run: carta fa list firm --search "firm name"                         │
│ ├─ Verify UUID from response                                            │
│ └─ Use UUID for subsequent commands                                     │
│                                                                          │
│ (Two-step lookup: name → UUID)                                          │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 2: List Expenses                                                   │
│                                                                          │
│ Base command:                                                           │
│ carta fa list expense --firm-uuid <FIRM_UUID>                           │
│                                                                          │
│ Optional filters (combinable):                                          │
│ • --limit 5 (last N expenses)                                           │
│ • --states Draft --states Prepared (multiple states)                    │
│ • --vendor-ids <V1> --vendor-ids <V2> (multiple vendors)                │
│ • --start-date 2026-01-01 --end-date 2026-03-31 (date range)            │
│ • --fund-uuid <FUND_UUID> (by fund)                                     │
│ • --expense-ids <ID1> --expense-ids <ID2> (specific expenses)           │
│                                                                          │
│ Results sorted newest first by default.                                 │
│                                                                          │
│ For single expense detail: --expense-ids <ONE_ID>                       │
│                                                                          │
│ PRESENT: Concise summary table (NOT raw JSON)                           │
│ Columns: [Expense ID | Vendor | Amount | State | Processing Date]      │
│                                                                          │
│ For single expense detail view:                                         │
│ • Header: vendor, amount, state, processing date                        │
│ • Allocations table: entity, amount, bank account, GL account           │
│ • Payment: payment type, bank account details                           │
│ • Documents: primary doc ID, supporting doc IDs                         │
│ • Intercompany: if present                                              │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 3: View Expense Workflow & Documents                               │
│                                                                          │
│ Every expense has draft_workflow_id field (from expense JSON)           │
│                                                                          │
│ Get the workflow:                                                       │
│ Run: carta fa get workflow <DRAFT_WORKFLOW_ID>                          │
│ Returns: Workflow metadata, tasks, assignee, status, firm/fund context  │
│                                                                          │
│ List attached documents (invoices, supporting docs):                    │
│ Run: carta fa list workflow-attachment <DRAFT_WORKFLOW_ID>              │
│ Returns: id, title, signed download URL                                 │
│                                                                          │
│ Download & read document:                                               │
│ Run: carta fa get workflow-attachment <WF_ID> --filename "INV-001.pdf"  │
│      --output-dir /tmp                                                  │
│ Returns: local_path                                                     │
│ Then: Read <local_path> to read document into session                   │
│                                                                          │
│ View original email thread:                                             │
│ Run: carta fa list workflow-message <DRAFT_WORKFLOW_ID>                 │
│ Returns: All messages (original email + FA team notes)                  │
│                                                                          │
│ Typical review flow:                                                    │
│ 1. List expenses (Step 2) → pick one                                    │
│ 2. Extract draft_workflow_id                                            │
│ 3. List attachments → download invoice                                  │
│ 4. Read invoice → verify vendor, amount, line items                     │
│ 5. Check workflow messages for client context/instructions              │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 4: Create a Draft Expense                                          │
│                                                                          │
│ View schema first:                                                      │
│ Run: carta fa schema expense --verb draft                               │
│                                                                          │
│ Build payload with required fields & optional fields:                   │
│                                                                          │
│ Required:                                                               │
│ • primary_document_id (document UUID)                                   │
│ • allocations[] (at least one allocation)                               │
│                                                                          │
│ Optional:                                                               │
│ • vendor_id, requested_amount, invoice_number, client_notes             │
│ • payment_processing_date, wire_approver_id, expense_type              │
│ • supporting_document_ids                                               │
│                                                                          │
│ Create draft:                                                           │
│ carta fa draft expense --firm-uuid <FIRM_UUID> --data '{...}'           │
│                                                                          │
│ For complex payloads:                                                   │
│ Write payload to /tmp/expense.json, use --data-file                     │
│                                                                          │
│ Gathering supporting data:                                              │
│ • Vendors: carta fa list vendor --firm-uuid --search "name"             │
│ • Bank accounts: carta fa list bank-account --fund-uuid                 │
│ • GL accounts: carta fa list account --fund-uuid                        │
│   (Use account.id for financial_account_id, NOT account_type integer)   │
│                                                                          │
│ Note: Creating new vendors NOT available in expense-core skill          │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────────────┐
│ STEP 5: Update an Existing Expense                                      │
│                                                                          │
│ View update schema:                                                     │
│ Run: carta fa schema expense --verb update                              │
│                                                                          │
│ Uses fetch-then-merge semantics: provide only fields to change          │
│                                                                          │
│ Run: carta fa update expense <ID> --firm-uuid <FIRM_UUID> --data '{...}'│
│                                                                          │
│ Common updates:                                                         │
│ • Change vendor: {"vendor_id": "<NEW_UUID>"}                            │
│ • Change allocation split: {"allocations": [...all lines...]}           │
│   (Provide complete set; backend replaces all existing allocations)     │
│ • Change payment method: {"payment_type": "ACH"}                        │
│ • Change bank account: {"allocations": [...with new bank UUIDs...]}     │
│ • Mark urgent: {"is_urgent": true}                                      │
│                                                                          │
│ CRITICAL FIELD DIFFERENCES:                                             │
│ • Draft uses: payment_processing_date                                   │
│ • Update uses: processing_date (different DTO)                          │
│                                                                          │
│ States (case-sensitive): Draft, Prepared, Submitted, Approved,          │
│                          Completed, Discarded                           │
│                                                                          │
│ Error codes:                                                            │
│ • 404: Expense or firm not found (verify UUID)                          │
│ • 400: Invalid payload (check schema)                                   │
│ • 403: Insufficient permissions                                         │
│ • 422: Business rule violation (OFAC, already submitted)                │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Summary: 9 Skills, Complete Gate/Step Structure

| # | Skill | Type | Gates/Steps | Key Decision Points |
|---|-------|------|-------------|-------------------|
| 1 | Tutorial | Interactive Demo | 5 sections + 3 substeps | User-controlled pausing at demo steps |
| 2 | Expense-Queue | Read-Only Queue | 5 gates | SLA sorting, next action identification |
| 3 | Expense-Dashboard | Read-Only Report | 4 steps | Firm ID resolution, state grouping |
| 4 | Expense-Lookup | Shared Sub-skill | 3 steps + 5 paths | Expense resolution from multiple sources |
| 5 | Expense-Lifecycle | Read-Only Timeline | 3 steps | State transitions, date availability |
| 6 | Expense-Research | Read-Only Research | 4 gates (8 checks) | Red flag assessment, recommendation logic |
| 7 | Prepare-Expense | Write (Draft→Submit) | 5 main steps + substeps | Red flag triggers research, allocation adjustments |
| 8 | Visual-Allocations | Read-Only Diagram | 3 steps | Sankey data construction, IC vs. direct payments |
| 9 | Expense-Core | CRUD Operations | 5 steps | Vendor matching, allocation building |

All diagrams can now be created with this complete gate-by-gate and step-by-step documentation.
