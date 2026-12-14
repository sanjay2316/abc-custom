# ABC Group master foundation — Phase 2.1

This implementation is restricted to `/home/sanjayh/frappe16-bench`, site
`frappe.finaleval`, app `eval`. It is an explicit administrator-run setup, with no
installation, migration, scheduler or document-event hooks.

## Business architecture

| Target company | Abbreviation | Responsibility |
|---|---|---|
| A Better Computer | ABC | Customer sales, purchased intercompany assemblies, final laptop assembly |
| ABC Displays Pvt Ltd | ABCD | Display assembly manufacturing |
| ABC Components Pvt Ltd | ABCC | Motherboard, RAM kit and SSD assembly manufacturing |

The user explicitly chose to retain **A Better Computer / ABC** as the Electronics
company. No company was renamed, merged or replaced. Reference company links for
`ABC Electronics Pvt Ltd` are translated to this existing company. This mapping
also applies to cost center roots, addresses, item defaults and internal customers.
Existing nonempty company defaults are preserved; missing defaults are populated.

The companies have independent charts, cost centers and warehouses. Each has nine
cost centers (including root and Main) and six warehouses (including root). Stock
uses the existing Stock In Hand account for each company; WIP is separated by its
warehouse. No stock quantities, opening balances or accounting entries are added.

The configure-to-order design uses one laptop template with seven attributes and
three initial variants. Future configuration can select existing assemblies and
attributes. There is no portal or dynamic BOM generation in this implementation.

## Reference recovery and compatibility

Read [reference-reuse.md](reference-reuse.md) for provenance, exact deviations and
source-environment limitations. `eval/setup/reference_data.json` holds recovered
standard master fields and child rows only. It contains no transaction records,
users, passwords, site configuration, private files or encryption keys.

The selected reference design contains 38 purchased inputs, 13 manufactured
assemblies, one template and three variants. Reference RAM/SSD production means
in-house assembly, testing and packing of purchased modules. Display panels include
their controller/backlight. Motherboard PCBs represent populated platform boards
apart from the listed processor, capacitor and connector packs. This is not silicon
fabrication. The simplified reference BOMs are preserved instead of inventing chip
designs or extra unused materials to match the examples in the request.

All 38 purchased inputs occur in at least one retained BOM. Optional 8 GB RAM and
other assemblies support future configurations even where not used by the three
initial laptops. Demo hardware descriptions establish capacity and size consistency;
they do not establish a validated electrical/thermal/mechanical production design.
CPU socket, board generation, firmware, DDR generation, display connector, charger
wattage and thermal limits still require an engineering bill-of-materials review.

## Implementation and execution

The dependency order is:

1. Guard the target, verify the database/public/private backup hashes and archive integrity.
2. Holiday calendar, fiscal year, commercial terms, standard Company controllers.
3. Additional accounts, cost centers, departments, warehouse accounts, missing defaults.
4. Price lists, payment terms, party groups, suppliers, customers, addresses and contacts.
5. Quality parameters/templates, UOMs, brands, item groups, attributes, items and variants.
6. Workstation cost components, workstation types, workstations, operations and routings.
7. Item prices, then 13 subassembly and three final laptop BOMs; submit using BOM controllers.
8. Reference tax templates, role profiles and verification before one final commit.

Parties precede items because Item Default links include suppliers. Quality templates
precede items/BOMs because they are required links. Prices precede BOM submission so
ERPNext can calculate costs using Standard Buying. Workstations precede operations
because the reference operations link to them.

Run from the target bench:

```bash
cd /home/sanjayh/frappe16-bench
# Read-only: prints planned existing/missing masters, links, feature switches.
bench --site frappe.finaleval execute eval.setup.master_data.preflight
# Equivalent read-only entry point:
bench --site frappe.finaleval execute eval.setup.master_data.run --kwargs '{"dry_run": true}'
# Explicitly apply the foundation:
bench --site frappe.finaleval execute eval.setup.master_data.run
# Independently verify without creating records:
bench --site frappe.finaleval execute eval.setup.verification.run
```

Setup uses `Document.insert`, `save` and `submit`; no SQL writes or validation bypass
flags are used. New companies use the standard ERPNext Existing Company chart
controller to reuse the Phase 1 India chart's structure. Missing reference accounts
are added through Account documents. Existing records are
identified by name, while Item Prices use their commercial natural key. Conflicting
company ownership or price rates stop execution. Existing rows are skipped, not
overwritten. A failure rolls back the complete setup transaction. Successful runs
write append-only `run_N.json` evidence. Concurrent execution is not supported.

The backup receipt in `backup.json` refers to files in the target site's private
backup directory. Archive contents and the site configuration are not committed to
this repository. Keep the backup artifacts available: setup verifies them on each
execution. Before any future rollout after unrelated site changes, take a new backup
and deliberately review/update the receipt and preservation baseline.

## Manufacturing and pricing

`ABC-BUSINESS`: Core i5, 16 GB, 512 GB, 14-inch FHD, integrated graphics, 60 Wh,
365-day warranty. Reference selling price INR 49,000, excluding demonstration taxes.

`ABC-DEVELOPER`: Core i7, 32 GB, 1 TB, 15.6-inch FHD, integrated graphics, 60 Wh,
730-day warranty. Selling price INR 69,000. This is the reference equivalent of the
proposed Professional laptop; its original code and name are retained.

`ABC-PERFORMANCE`: Core i9, 64 GB, 2 TB, 15.6-inch QHD, dedicated GPU, 60 Wh,
1,095-day warranty. Selling price INR 115,000. These verified reference values take
precedence over the proposed 32 GB/1 TB/16-inch example.

Assembly, test and packing resources retain reference hourly costs of INR 600,
900 and 300 respectively, split into labour, electricity and overhead components.
Workstations use 09:00–13:00 and 14:00–18:00, the shared demonstration holiday list,
and company-specific WIP warehouses. Workstation has no direct company field in this
version; ownership is established through warehouse, description and name prefix.

Each final laptop BOM has `do_not_explode=1` and an empty `bom_no` for purchased
assemblies. `set_rate_of_sub_assembly_item_based_on_bom=0` keeps transfer purchase
prices separate from sister-company manufacturing costs. Verification also calls
ERPNext's exploded-material retrieval and checks that final assembly materials do
not contain sister-company raw materials. Item's default BOM is global in ERPNext;
future Work Order selection must still enforce the manufacturing company, particularly
when creating standalone requirements for shared subassemblies.

The three price lists remain **Standard Buying**, **Standard Selling** and
**Intercompany**. The last is both buying and selling, so both sides of internal
trades use the same transfer rates. There are 80 source prices: 38 raw-material buying
rates, 13 assembly buying rates, 13 assembly selling rates, 13 intercompany rates,
and three external laptop selling rates. Prices and costs are demo assumptions,
not current supplier quotations. Detailed item and BOM tables are in `catalogue.md`.

## Intercompany relationships

| Party | Represents | Allowed counterparty companies | Control account |
|---|---|---|---|
| ABC Displays - Internal (Supplier) | ABC Displays Pvt Ltd | A Better Computer | Intercompany Payables - ABC |
| ABC Components - Internal (Supplier) | ABC Components Pvt Ltd | A Better Computer | Intercompany Payables - ABC |
| ABC Electronics - Internal (Customer) | A Better Computer | ABC Displays Pvt Ltd; ABC Components Pvt Ltd | Intercompany Receivables - ABCD / ABCC |

Dedicated intercompany receivable/payable accounts are an additive correction to the
reference, which used general Debtors/Creditors accounts. Standard represented-company
and allowed-company child tables implement the relationship. Net 15 terms and the
Intercompany price list are retained. There is no transaction automation.

## Taxation, calendars and quality

India Compliance 16.11.0 is present in the target bench but is not installed on this
site. No app was installed. Source India Compliance custom fields, registrations,
HSN masters, statutory settings and tax automation are not transferred. Standard
input/output GST accounts and source tax categories/templates use supported core
DocTypes. The source's 24 tax templates remain **disabled and non-default**, pending
registration, place-of-supply, rates and statutory review. They must not be presented
as a completed GST compliance setup. No fictional GSTIN is supplied.

Payment templates include the original Advance, Net 15 and Net 30, plus additive
Net 45 and 30% advance / 70% due 30 days after invoice. The fiscal year is 1 April 2026
through 31 March 2027. The reference demonstration calendar is reused; it is not a
certification of all applicable state or employment holidays.

The original four quality templates are retained. Three specialized templates cover
motherboards, RAM and SSD. Numeric criteria include zero failed functional tests and
zero dead pixels for the display template; qualitative checks include condition,
identity, capacity, electrical function and finished-laptop boot testing. Numeric
limits are demo acceptance policies requiring product-owner approval before production.
Existing PO Processing fields, accepted/rejected handling and Print Formats are untouched.

## Permissions and Phase 1 preservation

See [permissions.md](permissions.md). Profiles are unassigned role bundles. No new user,
password, unrestricted user grant, or User Permission is created. Existing Phase 1
roles, user assignments, custom permissions and home-page configuration are preserved.

The preservation baseline records hashes of all tracked Phase 1 files, custom DocTypes,
scripts, formats, pages, role configuration and existing transactions. The verification
also checks the existing `RAM-001`, `Supplier-1` and nonempty existing company settings.
Only missing company/warehouse defaults and required ERPNext feature switches are set.
Stock Settings must enable serial/batch items; Manufacturing Settings must enable
operations/job cards. Neither change creates stock, accounting or production transactions.

## Evidence and remaining work

`results.md` contains actual counts and run outcomes. `run_1.json` and `run_2.json`
contain per-record actions and verification results. `baseline.json`,
`existing_settings.json`, settings snapshots and `target_metadata.json` provide the
target inspection evidence. `backup.json` identifies the verified backup.

The final count audit found 13 duplicate contacts from party-controller convenience
email fields. The importer now avoids that automatic creation. The user explicitly
approved merging the 13 audited duplicate records into the matching reference
contacts through Frappe's standard merge API. This one-time exception is separate
from setup and documented in `contact-merge-plan.json` and `contact-reconciliation.json`.
All four Phase 1 contacts are protected. Verification now checks contact business
identity as well as document names; `run_3.json` records the final repeat afterward.

The following are deliberately pending: real registrations and GST compliance setup;
engineering approval of component compatibility; real addresses and commercial terms;
production holiday review; named users and company/customer User Permissions; transaction
tests in Phase 2.2. No supplier-wise report, portal, new Print Format, subcontracting,
intercompany automation, procurement engine, warranty automation or dashboard is included.
