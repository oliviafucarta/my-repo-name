---
name: triage-investment-journals
description: >
  Map issuers, asset classes, and assets to triage investment journal lines, and
  optionally reclassify event types, for a given fund.
  Trigger phrases: "create issuers and assets for [fund name]",
  "map assets to journal lines for [fund name]",
  "map issuers to journal lines for [fund name]",
  "link issuers to journal lines for [fund name]",
  "link assets to journal lines for [fund name]".
model: sonnet
allowed-tools:
  - Bash(carta auth-status*)
  - Bash(carta update*)
  - Bash(carta fa list fund*)
  - Bash(carta fa get fund*)
  - Bash(carta fa list triage-journal*)
  - Bash(carta fa create triage-investment-entity*)
  - Bash(carta fa queue bulk-update-triage-journal*)
  - Bash(carta fa update journal*)
  - Bash(carta fa get bulk-update-triage-journal-status*)
  - Bash(carta scope*)
  - Bash(mkdir*)
  - Bash(bash*)
  - Bash(python3*)
  - Bash(find ~/.claude/plugins*)
  - Read
  - Write
  - Agent
---

# Triage Investment Journals

## Trigger Phrases
- "create issuers and assets for [fund name]"
- "map assets to journal lines for [fund name]"
- "map issuers to journal lines for [fund name]"
- "link issuers to journal lines for [fund name]"
- "link assets to journal lines for [fund name]"

---

## Out of Scope

This skill addresses four validation issues: `investment_missing_issuer`, `investment_missing_asset`, `investment_missing_asset_class`, and `missing_event_type`. The following validation issues are **not yet covered**:

- **Missing share counts** — journal lines flagged for missing share/unit data are not resolved by this skill
- **Missing linked bank transactions** — current-year journals that require a linked bank transaction are not handled here
- **Ambiguous line descriptions** — when a line description lacks sufficient context to identify the issuer or instrument (e.g., `"Investment income"`, `"Gain on disposal"`), the skill surfaces these as unmapped in the coverage report but cannot resolve them. Doing so requires cross-referencing other sources — the fund's SOI, cap table records, historical investment documents — which is a distinct workflow not yet built

The latter two gaps are known limitations to be developed as follow-on skills in collaboration with the onboarding team.

---

## Shared Patterns

### Error Handling After CLI Write Operations

After any CLI command that writes data (`create triage-investment-entity`, `queue bulk-update-triage-journal`, `update journal`, etc.), the response may include errors. These are likely due to agent mistakes (wrong UUIDs, invalid types, bad data formatting).

When errors are returned:
1. **Dispatch a sub-agent to analyze the errors** from the response and attempt to identify the root cause and resolution for each. Ensure the sub-agent has Bash access if it needs to read local files.
2. **For errors the agent can self-resolve**: present a table with the error, root cause, and proposed fix to the user. Do not re-send the CLI command without the user's consent.
3. **For errors the agent cannot self-resolve**: stop and ask the user for feedback.
4. Once the user confirms the fixes, re-run the CLI command with corrected data.

If the user is waiting for a sub-agent or a long-running operation, don't leave them wondering. Tell them a joke or random fact (work appropriate), explain what's happening, or see if there's other work that can be done in parallel.

### Iteration Pattern

Many steps in this workflow require user review and feedback. When a step says *"This step follows the Iteration Pattern"*, apply this:

- Present your recommendations/output to the user for review
- Expect corrections — the user will add, remove, or modify entries
- After each round of feedback, update the relevant artifacts and re-present
- **Only proceed to the next phase when the user explicitly confirms**

---

## Phase 0: Context Gathering

1. Search for the fund: `carta fa list fund --search "<fund name from prompt>"`
2. If multiple results, show them and ask which one
3. Get the fund: `carta fa get fund <fund-uuid>`
4. Extract `fund-uuid` and `firm_id` from the response
5. Set write scope for the session: `carta scope set write`

If the user didn't include a fund name, ask.

**Output of Phase 0:** `fund-uuid` and `firm-id`

---

## Phase 1: Collect Data

**Create a working directory:**
```bash
mkdir -p /tmp/triage_investment_journals_<fund_name>_<YYYY-MM-DD>
```
Use the fund name (lowercase, spaces → underscores) and current date. All data for this job gets saved here.

**Run `fetch_all_journals.sh` from the skill's scripts directory:**

```bash
SKILL_DIR="$(dirname "$(find ~/.claude/plugins -path '*/triage-investment-journals/SKILL.md' -print -quit 2>/dev/null)")"
bash "$SKILL_DIR/scripts/fetch_all_journals.sh" <fund-uuid> <working-dir>
```

**All analysis in Phase 2+ should read from local files** — don't re-fetch from the server. If the data needs to be refreshed (e.g., sandbox reset), re-run Phase 1.

---

## Phase 2: Analyze Journal Descriptions for Issuers and Instruments

### Understanding the validation object

Each journal includes a `validation` object. Use `issues_by_line` to identify which lines need attention — the keys are line gluuids, the values list what's missing:

```json
{"issues_by_line": {"<line_gluuid>": [{"label": "Missing issuer", "severity": "error"}, {"label": "Missing asset", "severity": "error"}]}}
```

Each label means exactly what it says — a line can have one or both issues independently. Only lines appearing in `issues_by_line` need mapping. Use `issue_summary` for counts and `has_blocking_issues` to know if the journal can be posted.

### Description format patterns

| Pattern | Example | How to Extract |
|---|---|---|
| Named-prefix | `"Acme Corp, Inc. - Venture Fund I - Txn 42"` | Issuer is first segment before ` - ` |
| Numeric-prefix | `"123456 - Globex Inc. Series B Purchase"` | Strip transaction ID, then extract issuer + instrument |
| Embedded issuer | `"Q4 Valuation - Initech note write up"` | Issuer is in the middle/end, not at start |
| Intermediary prefix | `"Passport Investment Co - Umbrella Corp"` | First segment is a vehicle, actual issuer is deeper |

### Step 2a: Build and present the issuer alias map

The alias map is the most critical artifact in this workflow. Every iteration problem in later phases traces back to a missing or incorrect alias. Invest heavily here.

Extract every name variant across all journal line descriptions and map them to a canonical issuer name. Use proper capitalization — imported data may have inconsistent casing and is not authoritative.

Present as a table: **Name Variation(s) Found | Recommended Canonical Issuer Name | Reasoning**.

Flag any **multi-issuer descriptions** (e.g., "Brita & Snackle - realized gain on disposal") — ask the user how to handle these.

Save confirmed map to `<working-dir>/alias_map.json` as `{"description_variant": "canonical_issuer_name", ...}`.

When the user corrects issuer names, apply corrections to both the alias map AND the creation payload — these must stay in sync.

**This step follows the Iteration Pattern.**

### Step 2b: Determine asset classes per issuer

For multi-asset issuers, the description tells you the instrument:
- `"warrant"` → WARRANTS
- `"convertible"`, `"note conversion"`, `"note purchase"` → CONVERTIBLE_DEBT
- `"Series X Preferred Stock Purchase"` → PREFERRED_EQUITY (match specific series name)
- `"common stock"`, `"ipo"`, `"closing price"` → COMMON_EQUITY

If the description doesn't name a specific instrument, create the issuer without assets (`asset_classes: []`). Don't guess.

**Include journal gluuid and line gluuids in all recommendation tables from the start.** This avoids reverse-mapping descriptions back to lines when building the update payload in Phase 5.

Present as a table: **Journal gluuid | Line gluuid | Issuer Name | Asset Class | Asset Class Type | Reasoning from description**.

**This step follows the Iteration Pattern.**

---

## Phase 3: Create Issuers, Asset Classes, and Assets

Use `carta fa create triage-investment-entity --firm-uuid <firm-id> --data-file <path>`.

- **Batch in groups of 10** to avoid HTTP timeouts. 60+ issuers in one request will time out.
- **Get-or-create**: safe to re-run. Existing entities are returned as-is.

Schema:
```json
{
  "issuers": [
    {
      "issuer_name": "<string>",
      "asset_classes": [
        {
          "type": "<PREFERRED_EQUITY|COMMON_EQUITY|CONVERTIBLE_DEBT|SAFE|FUND_INVESTMENT|WARRANTS|OPTIONS|ALTERNATIVE_ASSETS/OTHER|CRYPTO|OTHER|TOKEN|NFT|CONVERTIBLE_TOKEN_INSTRUMENT|CASH_EQUIVALENTS|DEBT>",
          "asset_class": "<string>",
          "asset_name": "<string>"
        }
      ]
    }
  ]
}
```

`issuer_name` is required. `asset_classes` is optional — each entry needs `type` and `asset_class`, with optional `asset_name` override.

**Run `batch_creation_payload.py` from the skill's scripts directory.** Pass the full absolute path to the input file — relative paths cause the script to write batches to `/` instead of the working directory.

```bash
python3 "$SKILL_DIR/scripts/batch_creation_payload.py" <absolute-path-to-input-json>
# optionally: python3 "$SKILL_DIR/scripts/batch_creation_payload.py" <path> 5  # custom batch size
```

Send each batch:
```bash
carta fa create triage-investment-entity --firm-uuid <firm-id> --data-file <working-dir>/batch_1.json
carta fa create triage-investment-entity --firm-uuid <firm-id> --data-file <working-dir>/batch_2.json
...
```

**After each batch response, save immediately to `<working-dir>/creation_response_batch_N.json` and check for errors per the Error Handling pattern.** Do not proceed without consolidating all responses.

**Consolidate all responses into `<working-dir>/created_assets_lookup.json`:**
```json
{"Issuer Name": [["ASSET_CLASS_TYPE", "asset_class_name", "asset_id"], ...]}
```

The response returns `issuer_name`, `asset_class.type`, `asset_class.name`, and `asset.id`. The composite key `issuer_name` + `asset_class.name` selects the right `asset.id` for a journal line. An issuer can have multiple assets of the same type (e.g., two PREFERRED_EQUITY assets: "Series A Preferred" and "Series B Preferred"), so `type` alone is not sufficient.

**After consolidating, compare sent names vs returned names for both issuers and asset classes.** The endpoint deduplicates against existing global entities. If a returned name differs from what we sent (e.g., we sent `"fal - Features & Labels, Inc."` but got back `"FAL - Features & Labels, Inc."`), the endpoint matched an existing entity. When this happens:
1. Present the mismatches to the user
2. Update `alias_map.json` to map to the **returned** issuer names
3. Use the returned names as keys in `created_assets_lookup.json`

This ensures the alias map and asset lookup stay in sync with what actually exists in the system.

---

## Phase 4: Event Type Reclassification

`OTHER_INVESTMENT` journals from GL imports need reclassification. `OTHER_INVESTMENT` is NOT a valid update value — the endpoint rejects it.

### Step 4a: Reclassify journals where the event type is clear from context

Reclassification guide (likely incomplete — refine based on feedback from onboarding analysts):

| New Type | Use When |
|---|---|
| `INVESTMENT_SALE` | Disposals, exits, write-offs, realized gains from sales, escrow proceeds |
| `OTHER_REALIZATION` | Investment receivable collections, retramed distribution wires, bounced check re-receipts |
| `VALUATION` | Unrealized adjustments, mark-to-market, quarterly valuation updates |
| `EXPENSE` | Warrant cost accruals, payable invoices for investment-related fees |
| `CAPITAL_CALL` | Capital call receipts (when cap call entries dominate the journal) |

For the full list of valid event types, see `EVENT_TYPE_CHOICES` in the codebase.

Present as a table: **Journal gluuid | Current event_type | Proposed event_type | Journal description | Reasoning**.

### Step 4b: Present remaining unclassified journals

Any `OTHER_INVESTMENT` journals where you cannot confidently determine the event type — present as a separate table with: journal gluuid, journal description, line descriptions, and why you couldn't classify it. Do not auto-assign `OTHER` — let the user decide.

Save confirmed reclassifications to `<working-dir>/event_type_overrides.json` as `{"journal_gluuid": "NEW_EVENT_TYPE", ...}`.

**This step follows the Iteration Pattern.**

---

## Phase 5: Build the Journal Update Payload

**Run `build_journal_updates.py` from the skill's scripts directory:**

```bash
python3 "$SKILL_DIR/scripts/build_journal_updates.py" <working-dir>
```

Key rules for the build script:
- Only includes `event_type` when actively changing it — passing through `OTHER_INVESTMENT` causes rejections.
- Sorts alias map keys longest-first for matching — otherwise "Abel" matches before "Abel Systems, Inc."

### Step 5a: Iterate on coverage

Run the script and present the **coverage report** to the user: total journals, mapped lines, unmapped lines with reasons.

After feedback, update the relevant files (`alias_map.json`, `created_assets_lookup.json`, `event_type_overrides.json`), re-run `build_journal_updates.py`, and re-present.

**This step follows the Iteration Pattern.**

### Step 5b: Present the final payload for confirmation

Present the update payload as a readable table: **Journal gluuid | Journal description | Event_type change (if any) | Line gluuid | Issuer resolved | Asset class | Asset name | Asset_id | Description text**.

If too large for inline, offer a summary and let the user drill into specific issuers/journals. Offer to open the file path for direct review.

**This step follows the Iteration Pattern.**

---

## Phase 6: Persist Journal Updates

**If >10 journals in the payload**, use the bulk command. Otherwise, use individual updates.

**Bulk (>10 journals):**
```bash
carta fa queue bulk-update-triage-journal <fund-uuid> --data-file <working-dir>/triage_journal_updates.json
```

Polls for progress every 6s by default, printing batch-level updates. Press Ctrl+C to stop polling — the workflow continues server-side. Pass `--no-wait` for the workflow ID immediately.

If polling times out: `carta fa get bulk-update-triage-journal-status <fund-uuid> --workflow-id <workflow-id>`

**Individual (≤10 journals):**
```bash
carta fa update journal <fund-uuid> --data '<journal-json>'
```

The bulk response includes `valid_journal_count` and `rejected_journals` (with `journal_gluuid`, `journal_errors`, `line_errors`). **Check for errors per the Error Handling pattern.** Save the response to `<working-dir>/update_response.json`.

---

## Phase 7: Complete Triage & Next Steps

**Only proceed to this phase if:**
- All journal updates from Phase 6 have been persisted successfully
- The bulk update response (or individual update responses) show zero errors
- No `rejected_journals` are present in the update response
- All journals now have valid issuer and asset mappings

### Completion Confirmation

If the above conditions are met, present:

---

**✅ Success!** All investment journals for **[fund name]** have been successfully triaged and mapped. No investment journals with missing issuer, asset, or asset class information remain.

**Ready for accounting information review?**

---

Use `AskUserQuestion` with these options:

```
question: "What would you like to do next?"
header: "Next Steps"
multiSelect: false
options:
  1. "Continue to accounting review" ← recommended
  2. "Do something else"
```

If the user selects "Continue to accounting review", proceed to **Accounting Statement Selection** below.

If the user selects "Do something else", ask them to clarify what they need and offer assistance.

### Accounting Statement Selection

Present the user with the following using `AskUserQuestion`:

```
question: "Which accounting statement would you like to create?"
header: "Statement Selection"
multiSelect: false
options:
  1. "Balance sheet [GL start year]–[GL end year]" ← recommended
  2. "Statement of Investments (SOI) [GL start year]–[GL end year]"
```

**Routing based on selection:**
- **Balance Sheet**: Invoke `Skill("fa-onboarding:balance-sheet-review")` with fund-uuid
- **SOI**: Invoke `Skill("fa-onboarding:soi-review")` with fund-uuid

**Data to populate:**
- `[GL start year]` and `[GL end year]`: Extract from the journal dates in the data collected during Phase 1. Use min/max dates across all fetched journals.
