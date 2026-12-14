import frappe
from eval.portal.customer import setup_context

no_cache = 1
sitemap = 0


def get_context(context):

    setup_context(
        context,
        "Configure Laptop",
        "configure"
    )

    attributes, variants = get_laptop_configurations()

    context.attributes = attributes
    context.variants = variants

    return context


def get_laptop_configurations():

    template = frappe.conf.get(
        "abc_laptop_template"
    )

    if not template:
        frappe.throw("Laptop template is not configured")

    items = frappe.get_all(
        "Item",
        filters={
            "variant_of": template,
            "disabled": 0,
            "is_sales_item": 1
        },
        fields=[
            "name",
            "item_code",
            "item_name"
        ],
        order_by="item_name asc"
    )

    attributes = {}
    variants = []

    for item in items:

        doc = frappe.get_doc("Item", item.name)

        specifications = {}

        for row in doc.attributes:

            attribute = row.attribute
            value = row.attribute_value

            if not value:
                continue

            specifications[attribute] = value

            if attribute not in attributes:
                attributes[attribute] = []

            if value not in attributes[attribute]:
                attributes[attribute].append(value)

        variants.append({
            "item_code": item.item_code,
            "item_name": item.item_name,
            "specifications": specifications
        })

    return attributes, variants