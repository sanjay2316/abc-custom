import frappe

from eval.portal.customer import get_customers

no_cache = 1
sitemap = 0


def get_context(context):

    get_customers()

    context.no_cache = 1

    frappe.local.flags.redirect_location = (
        "/abc-portal/ai-advisor"
    )

    raise frappe.Redirect
