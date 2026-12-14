"""Non-committing smoke test for the sales side. Run on a development site only."""
import frappe
from frappe.utils import add_days, getdate, today


def run(customer_user="abc.cus@gmail.com", item_code="ABC-DEVELOPER"):
    from eval.portal.api import submit_custom_requirement
    from eval.eval.doctype.laptop_requirement.laptop_requirement import review_requirement, assign_laptop_item, make_quotation
    from eval.portal.quotation import respond_to_quotation
    from eval.portal.sales_order import validate_sales_order, quotation_references, _source_bom, _materials
    from erpnext.selling.doctype.quotation.quotation import make_sales_order
    original_user = frappe.session.user
    if original_user != "Administrator":
        frappe.throw("Run as Administrator on the development site")
    try:
        frappe.set_user(customer_user)
        req = submit_custom_requirement(requirement_title="ABC final smoke test", description="Temporary test; rollback expected", quantity=1, budget_per_laptop=75000)["name"]
        frappe.set_user("Administrator")
        review_requirement(req, "start_review")
        assign_laptop_item(req, item_code)
        review_requirement(req, "approve")
        q = make_quotation(req)
        q.valid_till = add_days(today(), 30)
        q.insert()
        q.submit()
        assert frappe.db.get_value("Laptop Requirement", req, "status") == "Quoted"
        print("PASS: Requirement -> submitted Quotation")
        so = make_sales_order(q.name)
        if isinstance(so, dict):
            so = frappe.get_doc(so)
        assert q.name in quotation_references(so)
        try:
            validate_sales_order(so)
        except frappe.ValidationError as exc:
            if "accepted" not in str(exc).lower():
                raise
            print("PASS: unaccepted Quotation cannot create Sales Order")
            frappe.clear_messages()
        else:
            raise AssertionError("Unaccepted Quotation was not blocked")
        frappe.set_user(customer_user)
        result = respond_to_quotation(q.name, "accept")
        assert result["approval_status"] == "Accepted"
        try:
            respond_to_quotation(q.name, "accept")
        except frappe.ValidationError as exc:
            if "already responded" not in str(exc).lower():
                raise
            print("PASS: repeat acceptance blocked")
            frappe.clear_messages()
        else:
            raise AssertionError("Duplicate response allowed")
        frappe.set_user("Administrator")
        so = make_sales_order(q.name)
        if isinstance(so, dict):
            so = frappe.get_doc(so)
        so.delivery_date = getdate(add_days(today(), 30))
        for row in so.items:
            row.delivery_date = so.delivery_date
        so.insert()
        print("PASS: Accepted Quotation -> saved Sales Order", so.name)
        so.submit()
        print("PASS: Sales Order submitted")
        bom = _source_bom(so)
        materials = _materials(so, bom)
        print("BOM:", bom.name)
        for row in materials:
            print(row.owner, row.item_code, row.qty, row.uom)
        assert any(r.owner == "ABCD" for r in materials), "No display materials identified"
        assert any(r.owner == "ABCC" for r in materials), "No component materials identified"
        print("PASS: Both internal company material groups identified")
        print("Sales-side smoke test passed. Manufacturing/stock/UI tests remain manual.")
    finally:
        frappe.db.rollback()
        frappe.set_user(original_user)
        print("Test transaction rolled back (no intentional commits).")
