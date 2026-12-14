import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt
from frappe.model.mapper import get_mapped_doc
from frappe.utils import today

class LaptopRequirement(Document):

    def validate(self):
        self.validate_customer()
        self.validate_company()
        self.validate_quantity()
        self.validate_budget()
        self.validate_requirement()
        self.validate_review_status()
        self.validate_recommended_item()

    def validate_customer(self):

        if not frappe.db.exists(
            "Customer",
            {
                "name": self.customer,
                "disabled": 0,
                "is_internal_customer": 0
            }
        ):
            frappe.throw(_("Select a valid external customer"))

    def validate_company(self):

        company = frappe.db.get_value(
            "Company",
            {"abbr": "ABC"},
            "name"
        )

        if not company or self.company != company:
            frappe.throw(_("Company must be ABC Electronics"))

    def validate_quantity(self):

        if not self.quantity or self.quantity <= 0:
            frappe.throw(_("Quantity must be greater than zero"))

    def validate_budget(self):

        if flt(self.budget_per_laptop) < 0:
            frappe.throw(_("Budget cannot be negative"))

    def validate_requirement(self):

        if self.requirement_type == "Self Configuration":

            self.validate_specifications()

        elif self.requirement_type == "Custom Requirement":

            if not (self.description or "").strip():
                frappe.throw(
                    _("Please provide your business requirements")
                )

            if self.specifications:
                self.validate_specifications()
            else:
                self.matched_item = None

        else:
            frappe.throw(_("Invalid Requirement Type"))

    def validate_specifications(self):

        if not self.specifications:
            frappe.throw(_("Please select laptop specifications"))

        selected = {}

        for row in self.specifications:

            if row.attribute in selected:
                frappe.throw(
                    _("Duplicate attribute: {0}").format(
                        row.attribute
                    )
                )

            selected[row.attribute] = row.attribute_value

        template = frappe.conf.get("abc_laptop_template")

        if not template:
            frappe.throw(_("Laptop template is not configured"))

        template_doc = frappe.get_doc("Item", template)

        required_attributes = {
            row.attribute
            for row in template_doc.attributes
        }

        if set(selected.keys()) != required_attributes:
            frappe.throw(
                _("Please provide all required laptop attributes")
            )

        items = frappe.get_all(
            "Item",
            filters={
                "variant_of": template,
                "disabled": 0,
                "is_sales_item": 1
            },
            pluck="name"
        )

        allowed_values = {}
        variants = []

        for item in items:

            item_doc = frappe.get_doc("Item", item)

            specifications = {}

            for row in item_doc.attributes:

                specifications[row.attribute] = row.attribute_value

                allowed_values.setdefault(
                    row.attribute, set()
                ).add(row.attribute_value)

            variants.append({
                "item_code": item,
                "specifications": specifications
            })

        # Validate individual attribute values

        for attribute, value in selected.items():

            if value not in allowed_values.get(attribute, set()):

                frappe.throw(
                    _("Invalid value for {0}: {1}").format(
                        attribute, value
                    )
                )

        # Find exact matching laptop variant

        self.matched_item = None

        for variant in variants:

            if variant["specifications"] == selected:

                self.matched_item = variant["item_code"]

                break

    def validate_review_status(self):

        # New requirements must start with Pending Review

        if self.is_new():

            if self.status != "Pending Review":
                frappe.throw(
                    _("New requirements must have Pending Review status")
                )

            return

        previous = self.get_doc_before_save()

        if not previous:
            frappe.throw(
                _("Previous document state is unavailable")
            )

        old_status = previous.status
        new_status = self.status

        # No status change

        if old_status == new_status:
            return

        # Check authorized roles

        allowed_roles = {
            "System Manager",
            "Sales Manager",
            "Sales User"
        }

        if not allowed_roles.intersection(frappe.get_roles()):

            frappe.throw(
                _("You are not authorized to change the status"),
                frappe.PermissionError
            )

        # Allowed status transitions

        transitions = {
            "Pending Review": ["Under Review"],
            "Under Review": ["Approved", "Rejected"],
            "Approved": [],
            "Rejected": [],
            "Quoted": []
        }

        if new_status not in transitions.get(old_status, []):

            frappe.throw(
                _("Cannot change status from {0} to {1}").format(
                    old_status,
                    new_status
                )
            )

        # Rejection requires a reason

        if new_status == "Rejected":

            if not (self.review_remarks or "").strip():

                frappe.throw(
                    _("Please enter a rejection reason")
                )

    def validate_recommended_item(self):

        previous = self.get_doc_before_save()

        old_item = (
            previous.recommended_item
            if previous else None
        )

        # Skip if the recommended item has not changed

        if (old_item or "") == (self.recommended_item or ""):
            return

        # Check authorized roles

        allowed_roles = {
            "System Manager",
            "Sales Manager",
            "Sales User"
        }

        if not allowed_roles.intersection(frappe.get_roles()):

            frappe.throw(
                _("You are not authorized to recommend laptops"),
                frappe.PermissionError
            )

        # Validate requirement status

        allowed_statuses = [
            "Under Review",
            "Approved"
        ]

        if (
            not previous
            or previous.status not in allowed_statuses
            or self.status not in allowed_statuses
        ):

            frappe.throw(
                _("Laptop assignment is not allowed in this status")
            )

        # Prevent assignment after quotation creation

        if previous.quotation or self.quotation:

            frappe.throw(
                _("Cannot change recommendation after quotation creation")
            )

        # Validate recommended item

        if not self.recommended_item:

            frappe.throw(
                _("Please select a recommended laptop")
            )

        template = frappe.conf.get("abc_laptop_template")

        if not template:

            frappe.throw(
                _("Laptop template is not configured")
            )

        if not frappe.db.exists(
            "Item",
            {
                "name": self.recommended_item,
                "variant_of": template,
                "disabled": 0,
                "is_sales_item": 1
            }
        ):

            frappe.throw(
                _("Please select a valid ABC laptop variant")
            )


# API 1 - Review Requirement

@frappe.whitelist(methods=["POST"])
def review_requirement(name, action, remarks=None):

    allowed_roles = {
        "System Manager",
        "Sales Manager",
        "Sales User"
    }

    if not allowed_roles.intersection(frappe.get_roles()):

        frappe.throw(
            _("You are not authorized to review requirements"),
            frappe.PermissionError
        )

    actions = {
        "start_review": "Under Review",
        "approve": "Approved",
        "reject": "Rejected"
    }

    if action not in actions:
        frappe.throw(_("Invalid review action"))

    doc = frappe.get_doc(
        "Laptop Requirement",
        name
    )

    doc.check_permission("write")

    doc.status = actions[action]

    if remarks is not None:

        if not isinstance(remarks, str):
            frappe.throw(_("Invalid review remarks"))

        doc.review_remarks = remarks.strip()

    doc.save()

    return {
        "name": doc.name,
        "status": doc.status,
        "message": _("Requirement status updated successfully")
    }


# API 2 - Assign Laptop Item

@frappe.whitelist(methods=["POST"])
def assign_laptop_item(name, item_code):

    allowed_roles = {
        "System Manager",
        "Sales Manager",
        "Sales User"
    }

    if not allowed_roles.intersection(frappe.get_roles()):

        frappe.throw(
            _("You are not authorized to assign laptops"),
            frappe.PermissionError
        )

    # Fetch Laptop Requirement

    doc = frappe.get_doc(
        "Laptop Requirement",
        name
    )

    doc.check_permission("write")

    # Validate status

    if doc.status not in ["Under Review", "Approved"]:

        frappe.throw(
            _("Laptop assignment is not allowed in this status")
        )

    if doc.quotation:

        frappe.throw(
            _("Quotation already exists for this requirement")
        )

    if not isinstance(item_code, str) or not item_code.strip():

        frappe.throw(
            _("Please select a laptop")
        )

    # Assign recommended item

    doc.recommended_item = item_code.strip()

    # Save and trigger controller validations

    doc.save()

    return {
        "name": doc.name,
        "recommended_item": doc.recommended_item,
        "status": doc.status,
        "message": _("Laptop assigned successfully")
    }
@frappe.whitelist(methods=["POST"])
def make_quotation(source_name):

    allowed_roles = {
        "System Manager",
        "Sales Manager",
        "Sales User"
    }

    if not allowed_roles.intersection(frappe.get_roles()):

        frappe.throw(
            _("You are not authorized to create quotations"),
            frappe.PermissionError
        )

    # 1. Get Laptop Requirement

    source = frappe.get_doc(
        "Laptop Requirement",
        source_name
    )

    source.check_permission("read")
    source.check_permission("write")

    source.validate_customer()
    source.validate_company()
    source.validate_quantity()

    # 2. Validate requirement status

    if source.status != "Approved":

        frappe.throw(
            _("Only approved requirements can create quotations")
        )

    # 3. Check existing quotation

    if source.quotation:

        frappe.throw(
            _("Quotation already exists: {0}").format(
                source.quotation
            )
        )

    existing_quotation = frappe.db.get_value(
        "Quotation",
        {
            "custom_laptop_requirement": source.name,
            "docstatus": ["<", 2]
        },
        "name"
    )

    if existing_quotation:

        frappe.throw(
            _("Quotation already exists: {0}").format(
                existing_quotation
            )
        )

    # 4. Get recommended or matched item

    item_code = (
        source.recommended_item
        or source.matched_item
    )

    if not item_code:

        frappe.throw(
            _("Please assign a laptop before creating quotation")
        )

    # 5. Validate Item

    template = frappe.conf.get("abc_laptop_template")

    if not template:

        frappe.throw(
            _("Laptop template is not configured")
        )

    if not frappe.db.exists(
        "Item",
        {
            "name": item_code,
            "variant_of": template,
            "disabled": 0,
            "is_sales_item": 1
        }
    ):

        frappe.throw(
            _("Please select a valid ABC laptop variant")
        )

    # 6. Post-processing method

    def set_missing_values(source, target):

        target.quotation_to = "Customer"

        target.order_type = "Sales"

        target.transaction_date = today()

        target.status = "Draft"

        target.append("items", {
            "item_code": item_code,
            "qty": source.quantity
        })

        target.run_method("set_missing_values")

        target.run_method(
            "calculate_taxes_and_totals"
        )

    # 7. Document mapping

    doc = get_mapped_doc(
        "Laptop Requirement",
        source_name,
        {
            "Laptop Requirement": {

                "doctype": "Quotation",

                "field_map": {
                    "name": "custom_laptop_requirement",
                    "customer": "party_name",
                    "company": "company"
                },

                "field_no_map": [
                    "status"
                ],

                "validation": {
                    "status": ["=", "Approved"]
                }
            }
        },

        postprocess=set_missing_values,

        ignore_child_tables=True
    )

    # 8. Return mapped document

    return doc