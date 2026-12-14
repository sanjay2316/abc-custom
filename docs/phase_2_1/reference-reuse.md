# Reference reuse report

## Inspected sources

- Reference bench: `/home/sanjayh/frappe16-bench-new`; site: `site1.local`.
- Reference source versions: Frappe and ERPNext tags `v16.33.0`.
- Installed reference apps read from the database: frappe, erpnext, india_compliance.
- Inspected custom app trees and available Git history: `apps/abc`, `apps/custom`,
  `apps/custom_abc`. Their available histories contain app scaffolding; no master
  setup implementation, master documentation or verification report was recovered.
- A file named `logs/abc_setup_bench.log` exists, but is a bench process log, not a
  reusable master setup script or verification report.
- Local filename searches in the reference bench and home directory did not locate
  the original setup scripts. The permitted fallback was therefore used: reconstruct
  definitions from read-only database inspection, instead of inventing replacement data.

Reference bench commands fail when importing its `abc` app because Python resolves
the standard-library `abc` module. This was not repaired or worked around by changing
the reference installation. Read-only PyMySQL sessions used `SET SESSION TRANSACTION
READ ONLY` and `START TRANSACTION READ ONLY`, then rolled back/closed. Reads were
restricted to selected master tables and their standard child tables. Schema field
definitions came from reference source JSON; target compatibility came from target
metadata and installed controller source.

The recovery utility is retained as `tools/recover_reference.py`. It requires a new
output path and refuses to overwrite existing recovery files. A second recovery after
target execution produced the identical SHA-256 digest; see `reference-integrity.json`.

No reference migration, reset, database restore/clone, write, app install/uninstall,
configuration copy, private-file transfer or user transfer was performed. The
reference site's installed-app list was read as metadata only. Credentials were used
only inside the local connection process and are absent from the recovered definitions.

## Reused business definitions

Original company abbreviations, 297 account definitions, 27 cost centers, 18 warehouses,
calendar, departments, party groups, item groups, UOMs, brands, seven business attributes,
55 items, 25 manufacturing operations/workstations, six routings, 16 BOM structures,
12 suppliers, six customers, 80 prices, three payment terms, contacts, addresses,
quality definitions and selected role profiles were recovered. Standard target
masters are reused where they already exist. Source Item Price database identifiers
are audit labels only; target prices are matched by their commercial natural key.

No original source setup code was available to reuse. The business definitions are
reused directly; new target execution code applies them through supported controllers.
The original snapshots are in `eval/setup/reference_data.json`; explicit adaptations
are centralized in `definitions.py` and `quality.py`.

## Explicit adaptations

| Difference | Target action and reason |
|---|---|
| ABC already belongs to A Better Computer | User chose to reuse this company; translate Electronics company links and retain all Phase 1 history |
| Reference v16.33; target Frappe 16.63.2 / ERPNext 16.62.0 | Check target metadata; omit removed `Item.production_capacity`; retain current supported fields |
| Named India chart absent from target chart files | Use Company controller's Existing Company option to reproduce the existing Phase 1 India chart; add recovered account definitions through Account |
| Reference has India Compliance; target does not | Transfer core master fields only; preserve disabled source tax templates; do not install apps |
| Serialised items and BOM operations are feature-gated | Enable the two standard Stock/Manufacturing Settings switches through Document APIs |
| Source intercompany parties use general control accounts | Add six company-specific intercompany control accounts; use them for the new internal parties |
| Reference has only three payment templates | Preserve them and add Net 45 plus 30% advance / 70% Net 30 |
| Reference quality templates are qualitative and generic | Preserve them; add numeric failure/dead-pixel checks, boot test, and three specialized assembly templates |
| Requested manager profiles exceed source user profiles | Add unassigned manager profiles using existing roles; omit the unused source System Manager profile |
| Proposed Professional/Performance specifications differ | Retain reference Developer and Performance names/specifications/prices |
| Shared item default BOM can point to sister-company BOM | Final laptop BOM rows explicitly do not explode; verify exploded-material retrieval |
| Source derived BOM tables and costing values | Recompute exploded rows and costs with target controllers; compare totals to source |
| Source supplier/contact names and addresses | Preserve fictional `.example` contacts and explicit demonstration address labeling |

See `results.md` and the per-run JSON evidence for actual created, reused and skipped
counts. Scope additions address explicit requirements without replacing the recovered
product design. No arbitrary extra products, prices or operations were generated.

## Errors encountered and resolved

1. Reference bench CLI fails with `No module named abc.hooks`; read-only database
   inspection avoids importing reference applications.
2. The recovery query initially used an incorrect cost-component DocType name. Source
   metadata showed `Workstation Operating Component`; the read-only query was corrected.
3. First setup attempt rejected serialised laptops because the target serial/batch
   feature switch was off. The entire transaction rolled back; all master counts
   matched baseline. A normal Stock Settings save now enables the required feature.
4. Second setup attempt rejected BOM operations because Enable Operations & Job Cards
   was off. The entire transaction rolled back; counts again matched baseline. A
   normal Manufacturing Settings save now enables the feature.
5. Verification identified differences between the generic Standard chart and the
   reference India chart (income account types and Revaluation Surplus classification).
   ERPNext's Existing Company chart creation now reproduces the Phase 1 India chart
   without modifying any existing accounts. This retains capital/equity accounts
   under the source India chart's Capital Account/Shareholders Funds hierarchy.
6. Stock Settings regenerates four standard Item naming property setters with identical
   behavioral fields and new timestamps. Verification explicitly permits only those
   timestamp changes and still checks the complete effective property definitions.
7. Company saves add a standard hidden-property setter for
   `Purchase Receipt.provisional_expense_account`, a field absent from the installed
   parent DocType. Verification checks that it is system-generated, hidden, and has
   no live field to affect. It does not change Phase 1 behavior.
8. Supplier/customer convenience email fields initially caused the core controllers
   to create 13 additional primary contacts before the explicit source contacts.
   All 13 share the party and email of one reference contact. They are listed in
   `contact-merge-plan.json`. New inserts now omit those convenience fields and create
   contacts explicitly. The user explicitly approved merging these 13 duplicates
   through the standard Frappe merge API while preserving all Phase 1 contacts.
   The one-time reconciliation is separate from the master setup; exact results
   and original demo contact documents are recorded in `contact-reconciliation.json`.

The bench command's exception fallback can additionally display
`'builtin_function_or_method' object has no attribute 'setup'` because the custom app
is named `eval`. This masks the primary exception at the end of the CLI output; the
first traceback remains the useful error. The app was not renamed or refactored.
