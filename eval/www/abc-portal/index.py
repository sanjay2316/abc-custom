import frappe
from eval.portal.customer import setup_context

no_cache = 1
sitemap = 0


def get_context(context):

    setup_context(
        context,
        "Customer Dashboard",
        "dashboard"
    )

    customers = context.customer_ids

    company = frappe.db.get_value(
        "Company",
        {"abbr": "ABC"},
        "name"
    )

    if not company:
        frappe.throw("ABC Electronics is not configured")

    # Total Quotations

    context.total_quotations = frappe.db.count(
        "Quotation",
        filters={
            "quotation_to": "Customer",
            "party_name": ["in", customers],
            "company": company,
            "docstatus": 1
        }
    )

    # Total Sales Orders

    context.total_orders = frappe.db.count(
        "Sales Order",
        filters={
            "customer": ["in", customers],
            "company": company,
            "docstatus": 1
        }
    )

    # Total Deliveries

    context.total_deliveries = frappe.db.count(
        "Delivery Note",
        filters={
            "customer": ["in", customers],
            "company": company,
            "docstatus": 1,
            "is_return": 0
        }
    )

    # Pending Delivery Orders

    context.pending_delivery = frappe.db.count(
        "Sales Order",
        filters={
            "customer": ["in", customers],
            "company": company,
            "docstatus": 1,
            "per_delivered": ["<", 100],
            "status": ["not in", ["Closed", "Completed"]],
            "skip_delivery_note": 0
        }
    )

    # Recent Sales Orders

    context.recent_orders = frappe.get_all(
        "Sales Order",
        filters={
            "customer": ["in", customers],
            "company": company,
            "docstatus": 1
        },
        fields=[
            "name",
            "transaction_date",
            "status",
            "grand_total",
            "currency",
            "per_delivered"
        ],
        order_by="transaction_date desc, creation desc",
        limit_page_length=5
    )

    return context