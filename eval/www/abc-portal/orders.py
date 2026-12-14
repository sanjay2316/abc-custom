from collections import defaultdict

import frappe
from frappe.utils import flt
from eval.portal.customer import setup_context
from eval.portal.sales_order import company

no_cache = 1
sitemap = 0


def get_context(context):
    setup_context(context, "My Orders", "orders")
    filters = {"customer": ["in", context.customer_ids], "company": company(), "docstatus": 1}
    orders = frappe.get_all("Sales Order", filters=filters, fields=["name", "customer", "transaction_date", "delivery_date", "status", "currency", "grand_total", "per_delivered"], order_by="creation desc", limit_page_length=50)
    names = [o.name for o in orders]
    items, work, cards = defaultdict(list), defaultdict(list), defaultdict(list)
    if names:
        for row in frappe.get_all("Sales Order Item", filters={"parent": ["in", names], "parenttype": "Sales Order", "parentfield": "items"}, fields=["parent", "name", "item_code", "item_name", "qty", "stock_qty", "uom", "delivered_qty"], order_by="idx asc"):
            items[row.parent].append(row)
        work_orders = frappe.get_all("Work Order", filters={"sales_order": ["in", names], "company": company(), "docstatus": 1}, fields=["name", "sales_order", "sales_order_item", "production_item", "qty", "produced_qty", "status"])
        for wo in work_orders:
            work[wo.sales_order].append(wo)
        if work_orders:
            for card in frappe.get_all("Job Card", filters={"work_order": ["in", [w.name for w in work_orders]], "docstatus": ["<", 2]}, fields=["work_order", "operation", "for_quantity", "total_completed_qty", "docstatus"]):
                cards[card.work_order].append(card)
    for order in orders:
        order["items"] = items[order.name]
        item_by_name = {r.name: r for r in order["items"]}
        # Count production only for the ordered line and product, not its subassemblies.
        applicable = [w for w in work[order.name] if w.sales_order_item in item_by_name and item_by_name[w.sales_order_item].item_code == w.production_item]
        order.ordered_qty = sum(flt(r.stock_qty or r.qty) for r in order["items"])
        produced_by_line = defaultdict(float)
        for w in applicable:
            produced_by_line[w.sales_order_item] += max(0, flt(w.produced_qty))
        order.produced_qty = sum(min(flt(r.stock_qty or r.qty), produced_by_line[r.name]) for r in order["items"])
        order.production_percent = round(min(100, 100 * order.produced_qty / order.ordered_qty), 1) if order.ordered_qty else 0
        # Operation effort estimate: group split cards per WO/operation and cap progress.
        # Missing cards are not treated as finished. This is separate from finished stock.
        order.operations = []
        expected, completed = 0.0, 0.0
        for w in applicable:
            grouped = defaultdict(lambda: [0.0, 0.0])
            for card in cards[w.name]:
                grouped[card.operation][0] += max(0, flt(card.for_quantity))
                grouped[card.operation][1] += max(0, flt(card.total_completed_qty))
            for op, (planned, done) in grouped.items():
                target = max(flt(w.qty), planned)
                done = min(done, target)
                expected += target
                completed += done
                order.operations.append({"operation": op, "planned": target, "completed": done})
        order.job_percent = round(100 * completed / expected, 1) if expected else 0
        order.has_job_cards = bool(expected)
        order.work_order_count = len(applicable)
        order.delivery_percent = round(max(0, min(100, flt(order.per_delivered))), 1)
    context.orders = orders
    context.total_orders = frappe.db.count("Sales Order", filters=filters)
    context.pending_orders = frappe.db.count("Sales Order", filters={**filters, "per_delivered": ["<", 100], "status": ["not in", ["Closed", "Completed"]]})
    return context
