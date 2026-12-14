import frappe
from frappe import _
from frappe.utils import flt, getdate, now_datetime, today
from eval.portal.customer import get_customers


# 1. Validate Quotation

def validate_quotation(doc, method=None):

    requirement_name = doc.custom_laptop_requirement

    previous = doc.get_doc_before_save()

    # Prevent changing or removing existing reference

    if previous and (
        previous.custom_laptop_requirement != requirement_name
    ):
        frappe.throw(
            _("Laptop Requirement reference cannot be changed")
        )

    # Ignore normal ERPNext quotations

    if not requirement_name:
        return

    # Protect customer approval fields

    if (
        doc.custom_customer_approval_status not in (
            None, "", "Pending"
        )
        or doc.custom_customer_responded_by
        or doc.custom_customer_responded_on
        or doc.custom_customer_rejection_reason
    ):
        frappe.throw(
            _("Customer approval must come from the Customer Portal")
        )

    # Fetch and lock Laptop Requirement

    requirement = frappe.get_doc(
        "Laptop Requirement",
        requirement_name,
        for_update=True
    )

    requirement.check_permission("write")

    # Validate requirement status

    if requirement.status != "Approved":
        frappe.throw(
            _("Laptop Requirement must be Approved")
        )

    # Prevent duplicate quotations

    if (
        requirement.quotation
        and requirement.quotation != doc.name
    ):
        frappe.throw(
            _("Quotation already exists: {0}").format(
                requirement.quotation
            )
        )

    # Validate customer

    if (
        doc.quotation_to != "Customer"
        or doc.party_name != requirement.customer
    ):
        frappe.throw(
            _("Quotation Customer does not match Laptop Requirement")
        )

    # Validate company

    if doc.company != requirement.company:
        frappe.throw(
            _("Quotation Company does not match Laptop Requirement")
        )

    # Get approved laptop

    item_code = (
        requirement.recommended_item
        or requirement.matched_item
    )

    if not item_code:
        frappe.throw(
            _("No laptop assigned to this requirement")
        )

    # Validate active laptop variant

    template = frappe.conf.get("abc_laptop_template")

    if not template or not frappe.db.exists(
        "Item",
        {
            "name": item_code,
            "variant_of": template,
            "disabled": 0,
            "is_sales_item": 1
        }
    ):
        frappe.throw(_("Invalid ABC laptop variant"))

    # Validate quotation items

    if len(doc.items) != 1:
        frappe.throw(
            _("Quotation must contain one laptop item")
        )

    item = doc.items[0]

    if item.item_code != item_code:
        frappe.throw(
            _("Quotation Item does not match Laptop Requirement")
        )

    # Validate quantity

    if flt(item.qty) != flt(requirement.quantity):
        frappe.throw(
            _("Quotation Quantity does not match Laptop Requirement")
        )


# 2. Save Quotation Reference

def link_quotation(doc, method=None):

    if not doc.custom_laptop_requirement:
        return

    if doc.docstatus != 0:
        return

    frappe.db.set_value(
        "Laptop Requirement",
        doc.custom_laptop_requirement,
        "quotation",
        doc.name
    )


# 3. Submit Quotation

def submit_quotation(doc, method=None):

    if not doc.custom_laptop_requirement:
        return

    frappe.db.set_value(
        "Laptop Requirement",
        doc.custom_laptop_requirement,
        {
            "quotation": doc.name,
            "status": "Quoted"
        }
    )


# 4. Cancel or Delete Quotation

def unlink_quotation(doc, method=None):

    if not doc.custom_laptop_requirement:
        return

    requirement = frappe.get_doc(
        "Laptop Requirement",
        doc.custom_laptop_requirement,
        for_update=True
    )

    # Remove only this quotation's reference

    if requirement.quotation != doc.name:
        return

    frappe.db.set_value(
        "Laptop Requirement",
        requirement.name,
        {
            "quotation": None,
            "status": "Approved"
        }
    )


# 5. Customer Quotation Approval API

@frappe.whitelist(methods=["POST"])
def respond_to_quotation(
    quotation_name,
    action,
    reason=None
):

    # Identify authorized customers

    customers = get_customers()

    customer_ids = [
        row.name for row in customers
    ]

    # Validate action

    actions = {
        "accept": "Accepted",
        "reject": "Rejected"
    }

    if action not in actions:
        frappe.throw(_("Invalid quotation action"))

    # Get ABC company

    company = frappe.db.get_value(
        "Company",
        {"abbr": "ABC"},
        "name"
    )

    if not company:
        frappe.throw(_("ABC company is not configured"))

    # Validate quotation ownership

    filters = {
        "name": quotation_name,
        "quotation_to": "Customer",
        "party_name": ["in", customer_ids],
        "company": company,
        "docstatus": 1
    }

    if not frappe.db.exists("Quotation", filters):

        frappe.throw(
            _("Quotation is not accessible"),
            frappe.PermissionError
        )

    # Fetch and lock Quotation

    doc = frappe.get_doc(
        "Quotation",
        quotation_name,
        for_update=True
    )

    if (
        doc.party_name not in customer_ids
        or doc.company != company
        or doc.quotation_to != "Customer"
        or doc.docstatus != 1
    ):

        frappe.throw(
            _("Quotation is not accessible"),
            frappe.PermissionError
        )

    # Only allow Laptop Requirement quotations

    if not doc.custom_laptop_requirement:

        frappe.throw(
            _("This quotation does not support portal approval")
        )

    # Validate quotation status

    if doc.status != "Open":

        frappe.throw(
            _("Only open quotations can be accepted or rejected")
        )

    # Validate expiry date

    if (
        doc.valid_till
        and getdate(doc.valid_till) < getdate(today())
    ):

        frappe.throw(_("This quotation has expired"))

    # Prevent repeated decisions

    current_status = (
        doc.custom_customer_approval_status
        or "Pending"
    )

    if current_status != "Pending":

        frappe.throw(
            _("You have already responded to this quotation")
        )

    # Validate rejection reason

    rejection_reason = None

    if action == "reject":

        if not isinstance(reason, str) or not reason.strip():

            frappe.throw(
                _("Please enter a rejection reason")
            )

        rejection_reason = reason.strip()

        if len(rejection_reason) > 2000:

            frappe.throw(
                _("Rejection reason cannot exceed 2000 characters")
            )

    # Store customer decision

    approval_status = actions[action]

    frappe.db.set_value(
        "Quotation",
        doc.name,
        {
            "custom_customer_approval_status": approval_status,
            "custom_customer_responded_by": frappe.session.user,
            "custom_customer_responded_on": now_datetime(),
            "custom_customer_rejection_reason": rejection_reason
        }
    )

    # Return response

    return {
        "name": doc.name,
        "approval_status": approval_status,
        "message": _("Quotation {0} successfully").format(
            approval_status.lower()
        )
    }