import json

import frappe
from frappe import _
from frappe.utils import today
from eval.portal.customer import get_customers


@frappe.whitelist(methods=["POST"])
def submit_laptop_requirement(
    specifications,
    quantity,
    customer=None
):

    # 1. Identify authorized customers

    customers = get_customers()

    customer_ids = [
        row.name for row in customers
    ]

    if not customer:

        if len(customer_ids) != 1:
            frappe.throw(_("Please select a Customer"))

        customer = customer_ids[0]

    if customer not in customer_ids:
        frappe.throw(
            _("Unauthorized Customer"),
            frappe.PermissionError
        )

    # 2. Validate quantity

    if not str(quantity).isdigit():
        frappe.throw(_("Quantity must be a whole number"))

    quantity = int(quantity)

    if quantity <= 0:
        frappe.throw(_("Quantity must be greater than zero"))

    # 3. Convert JSON into Python dictionary

    if isinstance(specifications, str):
        try:
            specifications = json.loads(specifications)
        except ValueError:
            frappe.throw(_("Invalid specification data"))

    if not isinstance(specifications, dict) or not specifications:
        frappe.throw(_("Invalid laptop specifications"))

    for attribute, value in specifications.items():

        if not isinstance(attribute, str) or not attribute.strip():
            frappe.throw(_("Invalid attribute"))

        if not isinstance(value, str) or not value.strip():
            frappe.throw(_("Invalid attribute value"))

    # 4. Get ABC Electronics company

    company = frappe.db.get_value(
        "Company",
        {"abbr": "ABC"},
        "name"
    )

    if not company:
        frappe.throw(_("ABC Electronics is not configured"))

    # 5. Create Laptop Requirement

    doc = frappe.new_doc("Laptop Requirement")

    doc.customer = customer
    doc.company = company
    doc.requirement_date = today()
    doc.requested_by = frappe.session.user

    doc.requirement_title = "Laptop Configuration Request"
    doc.requirement_type = "Self Configuration"
    doc.quantity = quantity
    doc.status = "Pending Review"

    # 6. Append specifications into child table

    for attribute, value in specifications.items():

        doc.append("specifications", {
            "attribute": attribute,
            "attribute_value": value
        })

    # 7. Insert document

    doc.insert(ignore_permissions=True)

    # 8. Return response to frontend

    return {
        "name": doc.name,
        "status": doc.status,
        "matched_item": doc.matched_item,
        "message": _("Laptop requirement submitted successfully")
    }
@frappe.whitelist(methods=["POST"])
def submit_custom_requirement(
    requirement_title,
    description,
    quantity,
    budget_per_laptop=None,
    customer=None
):

    from decimal import Decimal, InvalidOperation

    # 1. Customer authorization

    customers = get_customers()

    customer_ids = [
        row.name for row in customers
    ]

    if not customer:

        if len(customer_ids) != 1:
            frappe.throw(_("Please select a Customer"))

        customer = customer_ids[0]

    if customer not in customer_ids:
        frappe.throw(
            _("Unauthorized Customer"),
            frappe.PermissionError
        )

    # 2. Validate title and description

    if not isinstance(requirement_title, str):
        frappe.throw(_("Invalid requirement title"))

    if not isinstance(description, str):
        frappe.throw(_("Invalid description"))

    requirement_title = requirement_title.strip()
    description = description.strip()

    if not requirement_title:
        frappe.throw(_("Please enter a requirement title"))

    if len(requirement_title) > 140:
        frappe.throw(_("Requirement title is too long"))

    if not description:
        frappe.throw(_("Please describe your requirements"))

    if len(description) > 5000:
        frappe.throw(_("Description cannot exceed 5000 characters"))

    # 3. Validate quantity

    quantity = str(quantity).strip()

    if (
        not quantity.isascii()
        or not quantity.isdecimal()
        or len(quantity) > 10
    ):
        frappe.throw(_("Quantity must be a whole number"))

    quantity = int(quantity)

    if quantity <= 0 or quantity > 2147483647:
        frappe.throw(_("Invalid quantity"))

    # 4. Validate budget

    try:
        budget = Decimal(str(budget_per_laptop or 0))
    except InvalidOperation:
        frappe.throw(_("Invalid budget"))

    if not budget.is_finite() or budget < 0:
        frappe.throw(_("Enter a valid non-negative budget"))

    if budget > Decimal("999999999.99"):
        frappe.throw(_("Budget exceeds the allowed limit"))

    # 5. Get ABC Electronics company

    company = frappe.db.get_value(
        "Company",
        {"abbr": "ABC"},
        "name"
    )

    if not company:
        frappe.throw(_("ABC Electronics is not configured"))

    # 6. Create Laptop Requirement

    doc = frappe.new_doc("Laptop Requirement")

    doc.customer = customer
    doc.company = company
    doc.requested_by = frappe.session.user
    doc.requirement_date = today()

    doc.requirement_title = requirement_title
    doc.requirement_type = "Custom Requirement"
    doc.description = description
    doc.quantity = quantity
    doc.budget_per_laptop = float(budget)

    doc.status = "Pending Review"

    # 7. Insert document

    doc.insert(ignore_permissions=True)

    # 8. Return response

    return {
        "name": doc.name,
        "status": doc.status,
        "message": _("Custom requirement submitted successfully")
    }