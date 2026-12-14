"""Phase 2 only: approved quotation, internal buying, assembly and procurement."""
from collections import defaultdict
from importlib import import_module
from math import ceil

import frappe
from frappe import _
from frappe.utils import flt, getdate, today

ROLES = {"System Manager", "Sales Manager", "Sales User", "Purchase Manager", "Purchase User", "Manufacturing Manager", "Manufacturing User", "Stock Manager"}
PARTS = ("ABCD", "ABCC")
ROOT_FIELD = "custom_abc_sales_order"


def company(abbr="ABC"):
    name = frappe.db.get_value("Company", {"abbr": abbr}, "name")
    if not name:
        frappe.throw(_("Company abbreviation {0} is not configured").format(abbr))
    return name


def quotation_references(doc):
    """Use both native Quotation references; do not trust a single client field."""
    names = set()
    for row in doc.items:
        direct = row.get("prevdoc_docname")
        detail = row.get("quotation_item")
        parent = None
        if detail:
            parent = frappe.db.get_value("Quotation Item", detail, "parent")
            if not parent or (direct and direct != parent):
                frappe.throw(_("Invalid Quotation Item reference"))
        if direct or parent:
            names.add(direct or parent)
    return names


def validate_sales_order(doc, method=None):
    """Normal sales orders stay unchanged. Portal orders need actual acceptance."""
    if doc.company != frappe.db.get_value("Company", {"abbr": "ABC"}, "name"):
        return
    refs = quotation_references(doc)
    previous = doc.get_doc_before_save()
    if previous:
        old = quotation_references(previous)
        if old != refs and any(frappe.db.get_value("Quotation", q, "custom_laptop_requirement") for q in old):
            frappe.throw(_("Cannot remove or change the source portal Quotation"))
    for name in sorted(refs):
        q = frappe.get_doc("Quotation", name, for_update=True)
        if not q.get("custom_laptop_requirement"):
            continue
        if q.docstatus != 1 or q.get("custom_customer_approval_status") != "Accepted":
            frappe.throw(_("Quotation {0} must be submitted and accepted by the customer").format(name))
        if q.company != doc.company or q.quotation_to != "Customer" or q.party_name != doc.customer:
            frappe.throw(_("Sales Order company/customer does not match Quotation"))
        if q.valid_till and getdate(q.valid_till) < getdate(today()):
            # Do not invalidate an already submitted order merely because time passed.
            if not previous or previous.docstatus != 1:
                frappe.throw(_("Quotation {0} has expired").format(name))
        if q.status in ("Lost", "Expired", "Cancelled") and (not previous or previous.docstatus != 1):
            frappe.throw(_("Quotation is no longer available for ordering"))
        if len(refs) != 1 or len(q.items) != 1 or len(doc.items) != 1:
            frappe.throw(_("Use a separate Sales Order for this laptop Quotation"))
        row, quoted = doc.items[0], q.items[0]
        if row.get("quotation_item") != quoted.name or row.get("prevdoc_docname") != q.name:
            frappe.throw(_("Create the Sales Order using the standard Quotation mapping"))
        if row.item_code != quoted.item_code or row.uom != quoted.uom or flt(row.qty) != flt(quoted.qty):
            frappe.throw(_("Ordered laptop, UOM and quantity must match the accepted Quotation"))
        if flt(row.rate, 6) != flt(quoted.rate, 6) or doc.currency != q.currency:
            frappe.throw(_("Rate and currency must match the accepted Quotation"))
        if flt(doc.grand_total, 2) != flt(q.grand_total, 2):
            frappe.throw(_("Grand total must match the accepted Quotation"))
        requirement = frappe.get_doc("Laptop Requirement", q.custom_laptop_requirement)
        if requirement.status != "Quoted" or requirement.quotation != q.name:
            frappe.throw(_("Quotation is not the active quotation for this requirement"))
        soi = frappe.qb.DocType("Sales Order Item")
        so = frappe.qb.DocType("Sales Order")
        duplicates = (frappe.qb.from_(soi).join(so).on(so.name == soi.parent)
            .select(so.name).where((soi.prevdoc_docname == q.name) & (so.docstatus < 2) & (so.name != (doc.name or "")))
            .for_update().run())
        if duplicates:
            frappe.throw(_("A Sales Order already exists for this Quotation: {0}").format(duplicates[0][0]))


def protect_response(doc, method=None):
    """Block manual changes after submission; portal endpoint is sole writer."""
    if not doc.get("custom_laptop_requirement"):
        return
    old = doc.get_doc_before_save()
    fields = ("custom_customer_approval_status", "custom_customer_responded_by", "custom_customer_responded_on", "custom_customer_rejection_reason", "custom_laptop_requirement")
    if not old or any((doc.get(f) or "") != (old.get(f) or "") for f in fields):
        frappe.throw(_("Customer response and requirement reference cannot be edited"))


def _staff():
    if not ROLES.intersection(frappe.get_roles()):
        frappe.throw(_("Internal ABC staff access required"), frappe.PermissionError)


def _root(name, lock=True):
    _staff()
    doc = frappe.get_doc("Sales Order", name, for_update=lock)
    doc.check_permission("write" if lock else "read")
    if doc.company != company() or doc.docstatus != 1 or doc.status in ("Closed", "On Hold", "Completed", "Cancelled"):
        frappe.throw(_("Use an active submitted ABC customer Sales Order"))
    if len(doc.items) != 1 or not frappe.conf.get("abc_laptop_template"):
        frappe.throw(_("A single configured laptop item is required"))
    row = doc.items[0]
    if not frappe.db.exists("Item", {"name": row.item_code, "variant_of": frappe.conf.abc_laptop_template, "disabled": 0}):
        frappe.throw(_("This order is not for an ABC laptop variant"))
    refs = quotation_references(doc)
    if len(refs) != 1:
        frappe.throw(_("Use a Sales Order mapped from an accepted portal Quotation"))
    q = frappe.get_doc("Quotation", next(iter(refs)))
    if q.docstatus != 1 or q.get("custom_customer_approval_status") != "Accepted" or not q.get("custom_laptop_requirement"):
        frappe.throw(_("An accepted portal Quotation is required"))
    return doc


def _one(doctype, filters, label):
    names = frappe.get_all(doctype, filters=filters, pluck="name", limit_page_length=2)
    if len(names) != 1:
        frappe.throw(_("Expected exactly one {0}; found {1}. Verify master data.").format(label, len(names)))
    return names[0]


def _source_bom(so):
    return frappe.get_doc("BOM", _one("BOM", {"item": so.items[0].item_code, "company": so.company, "docstatus": 1, "is_active": 1, "is_default": 1}, "active default ABC laptop BOM"))


def _warehouse(so, kind, bom=None):
    config = frappe.conf.get("abc_" + kind + "_warehouse")
    candidates = [config]
    if not config:
        if kind == "stores":
            candidates += [bom.get("default_source_warehouse") if bom else None]
            names = frappe.get_all("Warehouse", filters={"company": so.company, "is_group": 0, "disabled": 0}, fields=["name", "warehouse_name"])
            candidates += [r.name for r in names if r.warehouse_name.strip().lower() in ("stores", "raw materials")]
        elif kind == "finished":
            candidates += [so.items[0].warehouse, frappe.db.get_value("Company", so.company, "default_fg_warehouse")]
        elif kind == "wip":
            candidates += [frappe.db.get_value("Company", so.company, "default_wip_warehouse")]
    for wh in candidates:
        if wh and frappe.db.exists("Warehouse", {"name": wh, "company": so.company, "is_group": 0, "disabled": 0}):
            return wh
    frappe.throw(_("Set site config abc_{0}_warehouse to a valid ABC warehouse").format(kind))


def _materials(so, bom):
    """Direct stock-UOM quantities only; never explode a supplier company's BOM."""
    owners = {abbr: company(abbr) for abbr in PARTS}
    result = defaultdict(float)
    if flt(bom.quantity) <= 0:
        frappe.throw(_("Invalid BOM quantity"))
    factor = flt(so.items[0].stock_qty or so.items[0].qty) / flt(bom.quantity)
    for row in bom.items:
        item = frappe.get_cached_doc("Item", row.item_code)
        if not item.is_stock_item or item.disabled:
            frappe.throw(_("BOM includes a non-stock or disabled material: {0}").format(item.name))
        matches = [abbr for abbr, co in owners.items() if frappe.db.exists("BOM", {"item": item.name, "company": co, "docstatus": 1, "is_active": 1})]
        if len(matches) > 1:
            frappe.throw(_("Ambiguous manufacturing company for {0}").format(item.name))
        owner = matches[0] if matches else "External"
        if owner == "External" and frappe.db.exists("BOM", {"item": item.name, "company": so.company, "docstatus": 1, "is_active": 1}):
            frappe.throw(_("Local manufactured subassembly requires separate planning: {0}").format(item.name))
        qty = flt(row.stock_qty or flt(row.qty) * flt(row.conversion_factor or 1)) * factor
        if qty <= 0:
            frappe.throw(_("Invalid BOM material quantity"))
        result[(owner, item.name, item.stock_uom)] += qty
    return [frappe._dict(owner=k[0], item_code=k[1], uom=k[2], qty=v) for k, v in result.items()]


def _supplier(abbr):
    return _one("Supplier", {"is_internal_supplier": 1, "represents_company": company(abbr), "disabled": 0}, "internal supplier for " + abbr)


def _active(doctype, so, extra=None):
    return frappe.get_all(doctype, filters={ROOT_FIELD: so.name, "docstatus": ["<", 2], **(extra or {})}, fields=["name", "docstatus"], order_by="creation asc")


def _existing(doctype, records):
    if len(records) > 1:
        frappe.throw(_("Multiple active {0} records found; resolve duplicates first").format(doctype))
    if records:
        doc = frappe.get_doc(doctype, records[0].name)
        doc.check_permission("read")
        return {"doctype": doctype, "name": doc.name, "existing": True}


def _result(doc):
    return {"doctype": doc.doctype, "name": doc.name, "existing": False}


@frappe.whitelist(methods=["POST"])
def request_parts(sales_order, division):
    if division not in PARTS:
        frappe.throw(_("Invalid division"))
    so = _root(sales_order)
    supplier = _supplier(division)
    existing = _existing("Purchase Order", _active("Purchase Order", so, {"supplier": supplier}))
    if existing:
        return existing
    bom = _source_bom(so)
    materials = [r for r in _materials(so, bom) if r.owner == division]
    if not materials:
        frappe.throw(_("No BOM components assigned to {0}").format(division))
    po = frappe.new_doc("Purchase Order")
    po.update({"company": so.company, "supplier": supplier, "transaction_date": today(), "schedule_date": max(getdate(today()), getdate(so.delivery_date or today())), ROOT_FIELD: so.name, "is_subcontracted": 0})
    wh = _warehouse(so, "stores", bom)
    for r in materials:
        po.append("items", {"item_code": r.item_code, "qty": r.qty, "uom": r.uom, "stock_uom": r.uom, "conversion_factor": 1, "warehouse": wh, "schedule_date": po.schedule_date})
    po.run_method("set_missing_values")
    po.run_method("calculate_taxes_and_totals")
    po.insert()
    return _result(po)


def intercompany_mapper():
    for module in ("erpnext.buying.doctype.purchase_order.mapper", "erpnext.buying.doctype.purchase_order.purchase_order"):
        try:
            fn = getattr(import_module(module), "make_inter_company_sales_order", None)
        except ModuleNotFoundError as exc:
            if exc.name != module:
                raise
            continue
        if fn:
            return fn
    frappe.throw(_("Native intercompany mapper unavailable. Check installed ERPNext version."))


@frappe.whitelist(methods=["POST"])
def make_internal_order(sales_order, division):
    if division not in PARTS:
        frappe.throw(_("Invalid division"))
    so = _root(sales_order)
    records = _active("Purchase Order", so, {"supplier": _supplier(division)})
    if len(records) != 1 or records[0].docstatus != 1:
        frappe.throw(_("Save and submit the internal Purchase Order first"))
    po = frappe.get_doc("Purchase Order", records[0].name, for_update=True)
    po.check_permission("read")
    existing = frappe.get_all("Sales Order", filters={"inter_company_order_reference": po.name, "docstatus": ["<", 2]}, fields=["name", "docstatus"])
    found = _existing("Sales Order", existing)
    if found:
        return found
    target = intercompany_mapper()(po.name)
    if isinstance(target, dict):
        target = frappe.get_doc(target)
    if target.company != company(division):
        frappe.throw(_("Internal Sales Order mapped to wrong company"))
    target.insert()
    return _result(target)


def _verify_internal_orders(so, bom):
    materials = _materials(so, bom)
    for abbr in PARTS:
        expected = {r.item_code: r.qty for r in materials if r.owner == abbr}
        if not expected:
            continue
        pos = _active("Purchase Order", so, {"supplier": _supplier(abbr)})
        if len(pos) != 1 or pos[0].docstatus != 1:
            frappe.throw(_("Submit the {0} Purchase Order first").format(abbr))
        po = frappe.get_doc("Purchase Order", pos[0].name)
        actual = defaultdict(float)
        for row in po.items:
            actual[row.item_code] += flt(row.stock_qty or flt(row.qty) * flt(row.conversion_factor or 1))
        if set(actual) != set(expected) or any(abs(actual[k] - expected[k]) > 0.000001 for k in expected):
            frappe.throw(_("Internal Purchase Order quantities do not match the laptop BOM"))
        internal = frappe.get_all("Sales Order", filters={"inter_company_order_reference": po.name, "company": company(abbr), "docstatus": 1}, fields=["name"])
        if len(internal) != 1:
            frappe.throw(_("Submit the corresponding {0} internal Sales Order first").format(abbr))
        incoming = frappe.get_doc("Sales Order", internal[0].name)
        actual_sales = defaultdict(float)
        for row in incoming.items:
            actual_sales[row.item_code] += flt(row.stock_qty or flt(row.qty) * flt(row.conversion_factor or 1))
        if set(actual_sales) != set(expected) or any(abs(actual_sales[k] - expected[k]) > 0.000001 for k in expected):
            frappe.throw(_("Internal Sales Order quantities do not match the laptop BOM"))


@frappe.whitelist(methods=["POST"])
def create_laptop_bom(sales_order):
    so = _root(sales_order)
    existing = _existing("BOM", _active("BOM", so))
    if existing:
        return existing
    master = _source_bom(so)
    _verify_internal_orders(so, master)
    bom = frappe.copy_doc(master)
    bom.is_default = 0
    bom.is_active = 1
    bom.set(ROOT_FIELD, so.name)
    wh = _warehouse(so, "stores", master)
    if bom.meta.has_field("default_source_warehouse"):
        bom.default_source_warehouse = wh
    for row in bom.items:
        row.bom_no = None
        row.do_not_explode = 1
        if row.meta.has_field("source_warehouse"):
            row.source_warehouse = wh
    bom.insert()
    return _result(bom)


def _order_bom(so):
    return frappe.get_doc("BOM", _one("BOM", {ROOT_FIELD: so.name, "company": so.company, "item": so.items[0].item_code, "docstatus": 1, "is_active": 1}, "submitted order-specific laptop BOM"))


def _balance(item, warehouse, field="actual_qty"):
    return flt(frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse}, field))


@frappe.whitelist(methods=["POST"])
def request_shortage(sales_order):
    so = _root(sales_order)
    existing = _existing("Material Request", _active("Material Request", so))
    if existing:
        return existing
    bom = _order_bom(so)
    _verify_internal_orders(so, bom)
    wh = _warehouse(so, "stores", bom)
    missing = []
    internal_shortage = []
    for r in _materials(so, bom):
        if r.owner != "External":
            deficit = max(0, r.qty - _balance(r.item_code, wh))
            if deficit > 0.000001:
                internal_shortage.append({"item_code": r.item_code, "qty": deficit})
            continue
        # Projected availability is a planning estimate, not physical allocation.
        deficit = max(0, r.qty - max(0, _balance(r.item_code, wh, "projected_qty")))
        if frappe.db.get_value("UOM", r.uom, "must_be_whole_number"):
            deficit = ceil(deficit - 0.000000001)
        if deficit > 0.000001:
            missing.append((r, deficit))
    if not missing:
        return {"message": _("No external projected shortages found"), "internal_shortages": internal_shortage}
    mr = frappe.new_doc("Material Request")
    mr.update({"company": so.company, "transaction_date": today(), "schedule_date": max(getdate(today()), getdate(so.delivery_date or today())), "material_request_type": "Purchase", ROOT_FIELD: so.name})
    for r, qty in missing:
        mr.append("items", {"item_code": r.item_code, "qty": qty, "uom": r.uom, "stock_uom": r.uom, "conversion_factor": 1, "warehouse": wh, "schedule_date": mr.schedule_date, "sales_order": so.name})
    mr.run_method("set_missing_values")
    mr.insert()
    return {**_result(mr), "internal_shortages": internal_shortage}


def _check_materials(so, bom):
    wh = _warehouse(so, "stores", bom)
    shortages = [f"{r.item_code}: {r.qty - _balance(r.item_code, wh):.3f}" for r in _materials(so, bom) if r.qty - _balance(r.item_code, wh) > 0.000001]
    if shortages:
        frappe.throw(_("Full material quantity is not available in {0}. Shortages: {1}").format(wh, ", ".join(shortages)))
    return wh


@frappe.whitelist(methods=["POST"])
def create_work_order(sales_order):
    so = _root(sales_order)
    existing = frappe.get_all("Work Order", filters={"sales_order": so.name, "docstatus": ["<", 2]}, fields=["name", "docstatus"])
    found = _existing("Work Order", existing)
    if found:
        return found
    bom = _order_bom(so)
    _verify_internal_orders(so, bom)
    wh = _check_materials(so, bom)
    wo = frappe.new_doc("Work Order")
    wo.update({"company": so.company, "production_item": so.items[0].item_code, "bom_no": bom.name, "qty": so.items[0].stock_qty or so.items[0].qty, "sales_order": so.name, "sales_order_item": so.items[0].name, "use_multi_level_bom": 0, "source_warehouse": wh, "wip_warehouse": _warehouse(so, "wip", bom), "fg_warehouse": _warehouse(so, "finished", bom)})
    if callable(getattr(wo, "set_work_order_operations", None)):
        wo.set_work_order_operations()
    if callable(getattr(wo, "set_required_items", None)):
        wo.set_required_items()
    wo.insert()
    return _result(wo)


def validate_work_order(doc, method=None):
    """Gate portal-linked final assembly on submitted order BOM and stock at submit."""
    if not doc.sales_order or doc.company != frappe.db.get_value("Company", {"abbr": "ABC"}, "name"):
        return
    so = frappe.get_doc("Sales Order", doc.sales_order)
    if not any(frappe.db.get_value("Quotation", q, "custom_laptop_requirement") for q in quotation_references(so)):
        return
    bom = _order_bom(so)
    if doc.bom_no != bom.name or doc.use_multi_level_bom or doc.production_item != bom.item:
        frappe.throw(_("Use the order-specific single-level laptop BOM"))
    if flt(doc.qty) != flt(so.items[0].stock_qty or so.items[0].qty):
        frappe.throw(_("This workflow requires one full-quantity assembly Work Order"))
    _verify_internal_orders(so, bom)
    _check_materials(so, bom)


@frappe.whitelist(methods=["GET", "POST"])
def is_portal_order(sales_order):
    if not ROLES.intersection(frappe.get_roles()):
        return False
    so = frappe.get_doc("Sales Order", sales_order)
    so.check_permission("read")
    if so.company != frappe.db.get_value("Company", {"abbr": "ABC"}, "name") or so.docstatus != 1:
        return False
    return any(frappe.db.get_value("Quotation", q, "custom_laptop_requirement") for q in quotation_references(so))
