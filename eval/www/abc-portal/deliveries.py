from collections import defaultdict

import frappe
from eval.portal.customer import setup_context
from eval.portal.sales_order import company

no_cache = 1
sitemap = 0


def get_context(context):
    setup_context(context, "My Deliveries", "deliveries")
    filters = {"customer": ["in", context.customer_ids], "company": company(), "docstatus": 1, "is_return": 0}
    deliveries = frappe.get_all("Delivery Note", filters=filters, fields=["name", "customer", "posting_date", "status"], order_by="creation desc", limit_page_length=50)
    names = [d.name for d in deliveries]
    items = defaultdict(list)
    if names:
        rows = frappe.get_all("Delivery Note Item", filters={"parent": ["in", names], "parenttype": "Delivery Note", "parentfield": "items"}, fields=["name", "parent", "item_code", "item_name", "qty", "uom", "against_sales_order", "serial_no", "serial_and_batch_bundle"], order_by="idx asc")
        bundle_names = list({r.serial_and_batch_bundle for r in rows if r.serial_and_batch_bundle})
        bundles, entries = {}, defaultdict(list)
        if bundle_names:
            bundles = {b.name: b for b in frappe.get_all("Serial and Batch Bundle", filters={"name": ["in", bundle_names], "voucher_type": "Delivery Note", "voucher_no": ["in", names], "docstatus": 1}, fields=["name", "voucher_no", "voucher_detail_no", "item_code"])}
            if bundles:
                for entry in frappe.get_all("Serial and Batch Entry", filters={"parent": ["in", list(bundles)], "parenttype": "Serial and Batch Bundle", "parentfield": "entries"}, fields=["parent", "serial_no"], order_by="idx asc"):
                    if entry.serial_no:
                        entries[entry.parent].append(entry.serial_no)
        for row in rows:
            bundle = bundles.get(row.serial_and_batch_bundle)
            if bundle and bundle.voucher_no == row.parent and bundle.voucher_detail_no == row.name and bundle.item_code == row.item_code:
                row.serial_numbers = list(dict.fromkeys(entries[bundle.name]))
            elif not row.serial_and_batch_bundle:
                row.serial_numbers = list(dict.fromkeys(s.strip() for s in (row.serial_no or "").splitlines() if s.strip()))
            else:
                # Never expose serials from a mismatched transaction bundle.
                row.serial_numbers = []
            # Do not expose internal order links if a row somehow has an unrelated source.
            if row.against_sales_order and not frappe.db.exists("Sales Order", {"name": row.against_sales_order, "company": company(), "customer": ["in", context.customer_ids], "docstatus": 1}):
                row.against_sales_order = None
            items[row.parent].append(row)
    for delivery in deliveries:
        delivery["items"] = items[delivery.name]
    context.deliveries = deliveries
    context.total_deliveries = frappe.db.count("Delivery Note", filters=filters)
    return context
