import frappe
from frappe.utils import getdate, nowdate


def get_selling_price(item_code, uom):

    price_list = "Standard Selling"

    today = getdate(nowdate())

    prices = frappe.get_all(
        "Item Price",
        filters={
            "item_code": item_code,
            "price_list": price_list,
            "selling": 1,
            "currency": "INR",
            "uom": uom,
            "customer": ["is", "not set"]
        },
        fields=[
            "price_list_rate",
            "valid_from",
            "valid_upto"
        ],
        order_by="valid_from desc, name asc"
    )

    for price in prices:

        if price.valid_from:
            if getdate(price.valid_from) > today:
                continue

        if price.valid_upto:
            if getdate(price.valid_upto) < today:
                continue

        return float(price.price_list_rate)

    return None


def get_laptop_catalogue():

    template = frappe.conf.get(
        "abc_laptop_template",
        "ABC-LAPTOP"
    )

    items = frappe.get_all(
        "Item",
        filters={
            "variant_of": template,
            "disabled": 0,
            "is_sales_item": 1
        },
        fields=[
            "name",
            "item_name",
            "stock_uom"
        ],
        order_by="name asc"
    )

    catalogue = []

    for item in items:

        attributes = frappe.get_all(
            "Item Variant Attribute",
            filters={
                "parent": item.name,
                "parenttype": "Item",
                "parentfield": "attributes"
            },
            fields=[
                "attribute",
                "attribute_value"
            ],
            order_by="idx asc"
        )

        specifications = {}

        for attribute in attributes:

            specifications[attribute.attribute] = (
                attribute.attribute_value
            )

        catalogue.append({
            "item_code": item.name,
            "item_name": item.item_name,
            "uom": item.stock_uom,
            "unit_price": get_selling_price(
                item.name,
                item.stock_uom
            ),
            "currency": "INR",
            "specifications": specifications
        })

    return catalogue
