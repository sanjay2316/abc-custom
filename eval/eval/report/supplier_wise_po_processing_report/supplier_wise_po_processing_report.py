import frappe
from frappe import _
from frappe.utils import getdate


def execute(filters=None):
    filters = frappe._dict(filters or {})

    columns = get_columns()
    data = get_data(filters)
    chart = get_graph(data)
    report_summary = get_summary(data)

    return columns, data, None, chart, report_summary


def get_columns():
    return [
        {
            "label": _("PO Processing"),
            "fieldname": "name",
            "fieldtype": "Link",
            "options": "PO Processing",
            "width": 200
        },
        {
            "label": _("Purchase Order"),
            "fieldname": "purchase_order",
            "fieldtype": "Link",
            "options": "Purchase Order",
            "width": 200
        },
        {
            "label": _("Supplier"),
            "fieldname": "supplier",
            "fieldtype": "Link",
            "options": "Supplier",
            "width": 200
        },
        {
            "label": _("Company"),
            "fieldname": "company",
            "fieldtype": "Link",
            "options": "Company",
            "width": 220
        },
        {
            "label": _("Transaction Date"),
            "fieldname": "transaction_date",
            "fieldtype": "Date",
            "width": 150
        },
        {
            "label": _("Created By"),
            "fieldname": "owner",
            "fieldtype": "Link",
            "options": "User",
            "width": 180
        },
        {
            "label": _("Created On"),
            "fieldname": "creation",
            "fieldtype": "Datetime",
            "width": 180
        }
    ]


def get_data(filters):
    conditions = [
        ["docstatus", "=", 1]
    ]

    if filters.get("company"):
        conditions.append(
            ["company", "=", filters.company]
        )

    if filters.get("supplier"):
        conditions.append(
            ["supplier", "=", filters.supplier]
        )

    if filters.get("from_date") and filters.get("to_date"):
        if getdate(filters.from_date) > getdate(filters.to_date):
            frappe.throw(
                _("From Date cannot be after To Date")
            )

    if filters.get("from_date"):
        conditions.append(
            ["transaction_date", ">=", filters.from_date]
        )

    if filters.get("to_date"):
        conditions.append(
            ["transaction_date", "<=", filters.to_date]
        )

    data = frappe.get_list(
        "PO Processing",
        filters=conditions,
        fields=[
            "name",
            "purchase_order",
            "supplier",
            "company",
            "transaction_date",
            "owner",
            "creation"
        ],
        order_by="supplier asc, transaction_date desc",
        limit_page_length=0
    )

    return data


def get_graph(data):
    if not data:
        return None

    supplier_count = {}

    for row in data:
        supplier = row.get("supplier") or _("Unknown Supplier")

        supplier_count[supplier] = (
            supplier_count.get(supplier, 0) + 1
        )

    return {
        "data": {
            "labels": list(supplier_count.keys()),
            "datasets": [
                {
                    "name": _("PO Processing Count"),
                    "values": list(supplier_count.values())
                }
            ]
        },
        "type": "bar",
        "colors": ["#2563eb"]
    }


def get_summary(data):
    suppliers = set()
    purchase_orders = set()
    companies = set()

    for row in data:
        if row.get("supplier"):
            suppliers.add(row.supplier)

        if row.get("purchase_order"):
            purchase_orders.add(row.purchase_order)

        if row.get("company"):
            companies.add(row.company)

    return [
        {
            "value": len(data),
            "label": _("Total PO Processing"),
            "datatype": "Int",
            "indicator": "Blue"
        },
        {
            "value": len(suppliers),
            "label": _("Total Suppliers"),
            "datatype": "Int",
            "indicator": "Green"
        },
        {
            "value": len(purchase_orders),
            "label": _("Total Purchase Orders"),
            "datatype": "Int",
            "indicator": "Orange"
        },
        {
            "value": len(companies),
            "label": _("Total Companies"),
            "datatype": "Int",
            "indicator": "Purple"
        }
    ]