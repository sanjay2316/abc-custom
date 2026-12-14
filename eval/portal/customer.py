import frappe
from frappe import _
from erpnext.controllers.website_list_for_contact import (
    get_parents_for_user,
)


def get_customers():

    user = frappe.session.user

    if user == "Guest":
        frappe.local.flags.redirect_location = (
            "/login?redirect-to=/abc-portal"
        )
        raise frappe.Redirect

    if "Customer" not in frappe.get_roles(user):
        frappe.throw(
            _("Customer access required"),
            frappe.PermissionError
        )

    customers = get_parents_for_user("Customer", user)

    if not customers:
        frappe.throw(
            _("No Customer linked to your account"),
            frappe.PermissionError
        )

    records = frappe.get_all(
        "Customer",
        filters={
            "name": ["in", customers],
            "disabled": 0,
            "is_internal_customer": 0
        },
        fields=["name", "customer_name"]
    )

    if not records:
        frappe.throw(
            _("No active Customer found"),
            frappe.PermissionError
        )

    return records


def setup_context(context, title, active_page):

    customers = get_customers()

    context.title = title
    context.active_page = active_page

    context.full_width = True
    context.show_sidebar = False
    context.no_cache = 1

    context.customer_ids = [
        row.name for row in customers
    ]

    context.customer_name = ", ".join(
        row.customer_name for row in customers
    )

    context.portal_user = frappe.session.user

    return context