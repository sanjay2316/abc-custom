
import frappe
from frappe.model.mapper import get_mapped_doc
from erpnext.buying.doctype.purchase_order.purchase_order import (
    make_purchase_receipt,
)


@frappe.whitelist()
def make_po_processing(source_name, target_doc=None):
    doc = get_mapped_doc(
        "Purchase Order",
        source_name,
        {
            "Purchase Order": {
                "doctype": "PO Processing",
                "field_map": {
                    "name": "purchase_order",
                    "supplier": "supplier",
                    "company": "company",
                    "transaction_date": "transaction_date",
                }
            },
            "Purchase Order Item": {
                "doctype": "PO Processing Item",
                "field_map": {
                    "name": "purchase_order_item",
                    "item_code": "item_code",
                    "item_name": "item_name",
                    "description": "description",
                    "qty": "qty",
                    "received_qty": "recived_qty",
                    "uom": "uom",
                    "rate": "rate",
                    "amount": "amount",
                }
            }
        },
        target_doc
    )
    return doc

@frappe.whitelist()
def purchase_receipt(id):
    processing = frappe.get_doc("PO Processing", id)
    if processing.docstatus != 1:
        frappe.throw("PO Processing must be submitted first.")
    if not processing.purchase_order:
        frappe.throw("Purchase Order is missing.")
    receipt = make_purchase_receipt(processing.purchase_order)
    receipt.insert()
    return receipt.name

@frappe.whitelist()
def get_pop(barcode):
    poplist = frappe.db.get_list("PO Processing" , fields=['barcode','owner','name','creation'])
    print(poplist)
    for pop in poplist :
        if barcode == pop.barcode: 
            return pop
    return "Invalid Code"