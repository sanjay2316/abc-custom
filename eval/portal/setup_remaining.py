"""Run with bench execute; creates only Phase 2 custom reference fields."""
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def run():
    if frappe.session.user != "Administrator":
        frappe.throw("Run setup as Administrator")
    definitions = {}
    for dt, after in (("Purchase Order", "supplier"), ("BOM", "item"), ("Material Request", "material_request_type")):
        definitions[dt] = [{"fieldname": "custom_abc_sales_order", "label": "ABC Customer Sales Order", "fieldtype": "Link", "options": "Sales Order", "insert_after": after, "read_only": 1, "no_copy": 1, "print_hide": 1}]
    for dt in definitions:
        if not frappe.get_meta(dt).has_field(definitions[dt][0]["insert_after"]):
            frappe.throw(f"Missing expected field in {dt}")
        existing = frappe.get_meta(dt).get_field("custom_abc_sales_order")
        if existing and (existing.fieldtype != "Link" or existing.options != "Sales Order"):
            frappe.throw(f"Conflicting custom_abc_sales_order field in {dt}")
    # Preserve any already configured compatible field.
    missing = {dt: fields for dt, fields in definitions.items() if not frappe.get_meta(dt).has_field("custom_abc_sales_order")}
    if missing:
        create_custom_fields(missing)
    frappe.db.commit()
    for dt in definitions:
        frappe.clear_cache(doctype=dt)
    print("Phase 2 references installed. Existing custom fields preserved.")
    return inspect()


def inspect():
    from eval.portal.sales_order import intercompany_mapper
    issues = []
    companies = {}
    for abbr in ("ABC", "ABCD", "ABCC"):
        names = frappe.get_all("Company", filters={"abbr": abbr}, pluck="name")
        if len(names) != 1:
            issues.append(f"Expected one company with abbreviation {abbr}: {names}")
        else:
            companies[abbr] = names[0]
    required = {
        "Quotation": ["custom_laptop_requirement", "custom_customer_approval_status", "custom_customer_responded_by", "custom_customer_responded_on", "custom_customer_rejection_reason"],
        "Laptop Requirement": ["quotation", "recommended_item", "matched_item"],
        "Sales Order Item": ["prevdoc_docname", "quotation_item", "stock_qty"],
        "Sales Order": ["inter_company_order_reference"],
        "BOM Item": ["do_not_explode", "stock_qty"],
        "Work Order": ["sales_order", "sales_order_item", "use_multi_level_bom", "produced_qty"],
        "Job Card": ["work_order", "for_quantity", "total_completed_qty"],
        "Delivery Note Item": ["against_sales_order", "serial_and_batch_bundle", "serial_no"],
        "Serial and Batch Bundle": ["voucher_type", "voucher_no", "voucher_detail_no", "item_code"],
        "Serial and Batch Entry": ["serial_no"],
        "Purchase Order": ["custom_abc_sales_order"],
        "BOM": ["custom_abc_sales_order"],
        "Material Request": ["custom_abc_sales_order"],
    }
    for dt, fields in required.items():
        if not frappe.db.exists("DocType", dt):
            issues.append(f"Missing DocType {dt}")
            continue
        for field in fields:
            if not frappe.get_meta(dt).has_field(field):
                issues.append(f"Missing field {dt}.{field}")
    template = frappe.conf.get("abc_laptop_template")
    if not template or not frappe.db.exists("Item", template):
        issues.append("Set abc_laptop_template to the existing laptop template")
    warehouses = []
    if "ABC" in companies:
        warehouses = frappe.get_all("Warehouse", filters={"company": companies["ABC"], "is_group": 0, "disabled": 0}, fields=["name", "warehouse_name"])
        for key in ("stores", "wip", "finished"):
            value = frappe.conf.get(f"abc_{key}_warehouse")
            if value and value not in {w.name for w in warehouses}:
                issues.append(f"abc_{key}_warehouse is not an enabled ABC leaf warehouse")
        variants = frappe.get_all("Item", filters={"variant_of": template, "disabled": 0, "is_sales_item": 1}, pluck="name") if template else []
        for item in variants:
            if not frappe.db.exists("BOM", {"company": companies["ABC"], "item": item, "docstatus": 1, "is_default": 1, "is_active": 1}):
                issues.append(f"Missing submitted default ABC BOM for {item}")
        if not variants:
            issues.append("No active sellable laptop variants found")
    for abbr in ("ABCD", "ABCC"):
        if abbr in companies:
            suppliers = frappe.get_all("Supplier", filters={"represents_company": companies[abbr], "is_internal_supplier": 1, "disabled": 0}, pluck="name")
            if len(suppliers) != 1:
                issues.append(f"Expected one active internal Supplier for {abbr}: {suppliers}")
    try:
        mapper = intercompany_mapper()
        print("Native intercompany mapper:", mapper.__module__, mapper.__name__)
    except Exception as exc:
        issues.append(str(exc))
    print("Companies:", companies)
    print("ABC warehouses:", warehouses)
    print("Setup issues:", issues or "None detected")
    return {"companies": companies, "warehouses": warehouses, "issues": issues}
