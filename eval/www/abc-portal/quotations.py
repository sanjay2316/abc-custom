import frappe
from frappe import _
from frappe.utils import getdate, today
from eval.portal.customer import setup_context

no_cache = 1
sitemap = 0


def get_context(context):

    setup_context(
        context,
        "My Quotations",
        "quotations"
    )

    # 1. Get ABC company

    company = frappe.db.get_value(
        "Company",
        {"abbr": "ABC"},
        "name"
    )

    if not company:
        frappe.throw(_("ABC company is not configured"))

    # 2. Define filters

    filters = {
        "quotation_to": "Customer",
        "party_name": ["in", context.customer_ids],
        "company": company,
        "docstatus": 1
    }

    # 3. Fetch quotations

    quotations = frappe.get_all(
        "Quotation",
        filters=filters,
        fields=[
            "name",
            "party_name",
            "transaction_date",
            "valid_till",
            "status",
            "currency",
            "net_total",
            "total_taxes_and_charges",
            "grand_total",
            "custom_laptop_requirement",
            "custom_customer_approval_status",
            "custom_customer_responded_on",
            "custom_customer_rejection_reason"
        ],
        order_by="creation desc",
        limit_page_length=50
    )

    # 4. Get quotation names

    quotation_names = [
        quotation.name
        for quotation in quotations
    ]

    # 5. Fetch quotation items

    items_by_quotation = {}

    if quotation_names:

        items = frappe.get_all(
            "Quotation Item",
            filters={
                "parent": ["in", quotation_names],
                "parenttype": "Quotation",
                "parentfield": "items"
            },
            fields=[
                "parent",
                "item_code",
                "item_name",
                "qty",
                "uom",
                "rate",
                "amount"
            ],
            order_by="idx asc"
        )

        for item in items:

            items_by_quotation.setdefault(
                item.parent, []
            ).append(item)

    # 6. Process each quotation

    current_date = getdate(today())

    for quotation in quotations:

        quotation["items"] = items_by_quotation.get(
            quotation.name,
            []
        )

        quotation.approval_status = (
            quotation.custom_customer_approval_status
            or "Pending"
        )

        # Check quotation expiry

        quotation.is_expired = bool(
            quotation.valid_till
            and getdate(quotation.valid_till) < current_date
        )

        # Check whether customer can respond

        quotation.can_respond = bool(
            quotation.custom_laptop_requirement
            and quotation.status == "Open"
            and quotation.approval_status == "Pending"
            and not quotation.is_expired
        )

    # 7. Set context

    context.quotations = quotations

    context.total_quotations = frappe.db.count(
        "Quotation",
        filters=filters
    )

    context.open_quotations = frappe.db.count(
        "Quotation",
        filters={
            **filters,
            "status": "Open"
        }
    )

    context.ordered_quotations = frappe.db.count(
        "Quotation",
        filters={
            **filters,
            "status": "Ordered"
        }
    )

    context.expired_quotations = frappe.db.count(
        "Quotation",
        filters={
            **filters,
            "status": "Expired"
        }
    )

    return context