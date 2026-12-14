# Future user and permission design

Profiles are templates only. No users, passwords, user-role assignments or User
Permissions are changed. Existing Purchase Master Manager behavior and its Phase 1
role-based POP Search home page are retained.

| Business role | Profile | Role bundle | Future scope |
|---|---|---|---|
| Group Owner | ABC Business Owner | Accounts, Sales, Purchase, Stock, Manufacturing and Quality Manager | Explicit access to all three group companies |
| Company Manager | ABC Company Manager | Purchase, Sales, Stock and Manufacturing Manager | One designated company; accounting approval separately assigned |
| Purchase Manager | ABC Purchase Manager | Purchase Manager | Assigned purchasing company |
| Purchase Master Manager | ABC Purchase Master Manager | Existing Purchase Master Manager | Preserve Phase 1 permissions; add company restriction when onboarding |
| Quality Inspector | ABC Quality Inspector | Quality Manager | Assigned inspection company; standard role is broader than inspector-only |
| Warehouse Manager | ABC Warehouse Manager | Stock Manager | Assigned company and permitted warehouses |
| Manufacturing Manager | ABC Manufacturing Manager | Manufacturing Manager | Assigned company and manufacturing resources |
| Sales Manager | ABC Sales Manager | Sales Manager | Assigned selling company |
| Accounts Manager | ABC Accounts Manager | Accounts Manager | Assigned accounting company; approvals defined separately |
| Customer Portal User | ABC Customer | Customer | Website user with one Customer permission; portal implementation deferred |

Reference operational profiles ABC Purchase User, ABC Sales User, ABC Accounts User,
ABC Manufacturing User and ABC Stock User are also retained. No System Manager
profile is created for routine business users. Quality Manager is the available
standard quality role; it is not described as a least-privilege inspector-only role.
A restricted inspector role and approval policy should be reviewed before assignment.

For each future internal user, assign standard User Permission records on Company
and, where needed, Warehouse. Do not infer isolation from profile names: roles grant
DocType actions; User Permissions constrain records. Test both list and direct-document
access and attempts to select another company's account, warehouse or BOM. Shared
Items, suppliers, customers, operations and routings require explicit handling because
they do not all have a direct company field. Workstation ownership here uses its WIP
warehouse; naming prefixes alone do not enforce access. Do not grant Ignore User
Permissions, broad document shares or a broad manager role without business need.

For customer users, use Website User, the Customer role and a Customer User Permission,
with an approved Contact link. Any future portal API must enforce that same customer
scope server-side; client-side filters and role profiles alone are insufficient.
No portal access implementation is included here.

Before Phase 2.2, validate the final named-user matrix in Role Permission Manager,
including purchase master changes, PO Processing access, quality inspection,
warehouse movements, BOM submission, Work Orders and financial approvals. Exercise
both allowed and denied company/customer cases in a separate transaction test phase.
