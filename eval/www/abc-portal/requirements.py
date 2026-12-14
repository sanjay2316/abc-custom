import frappe
from eval.portal.customer import setup_context

no_cache = 1
sitemap = 0


def get_context(context):

    setup_context(
        context,
        "My Requirements",
        "requirements"
    )

    customers = context.customer_ids

    company = frappe.db.get_value(
        "Company",
        {"abbr": "ABC"},
        "name"
    )

    if not company:
        frappe.throw("ABC Electronics is not configured")

    filters = {
        "customer": ["in", customers],
        "company": company
    }

    # Fetch customer requirements

    context.requirements = frappe.get_all(
        "Laptop Requirement",
        filters=filters,
        fields=[
            "name",
            "customer",
            "requirement_title",
            "requirement_type",
            "requirement_date",
            "quantity",
            "status",
            "matched_item",
            "budget_per_laptop"
        ],
        order_by="creation desc",
        limit_page_length=50
    )

    # Total requirements

    context.total_requirements = frappe.db.count(
        "Laptop Requirement",
        filters=filters
    )

    # Pending requirements

    context.pending_requirements = frappe.db.count(
        "Laptop Requirement",
        filters={
            **filters,
            "status": ["in", [
                "Pending Review",
                "Under Review"
            ]]
        }
    )

    # Approved requirements

    context.approved_requirements = frappe.db.count(
        "Laptop Requirement",
        filters={
            **filters,
            "status": "Approved"
        }
    )

    # Quoted requirements

    context.quoted_requirements = frappe.db.count(
        "Laptop Requirement",
        filters={
            **filters,
            "status": "Quoted"
        }
    )

    return context