frappe.ui.form.on("Laptop Requirement", {

    refresh(frm) {

        if (frm.is_new()) {
            return;
        }

        const allowed_roles = [
            "System Manager",
            "Sales Manager",
            "Sales User"
        ];

        const authorized = allowed_roles.some(
            role => frappe.user.has_role(role)
        );

        if (!authorized || !frm.perm[0]?.write) {
            return;
        }


        // 1. Start Review

        if (frm.doc.status === "Pending Review") {

            frm.add_custom_button(
                __("Start Review"),
                () => {
                    update_requirement_status(
                        frm,
                        "start_review"
                    );
                }
            );

        }


        // 2. Approve and Reject

        if (frm.doc.status === "Under Review") {

            frm.add_custom_button(
                __("Approve"),
                () => {

                    frappe.confirm(
                        __("Are you sure you want to approve this requirement?"),
                        () => {
                            update_requirement_status(
                                frm,
                                "approve"
                            );
                        }
                    );

                }
            );

            frm.add_custom_button(
                __("Reject"),
                () => {

                    frappe.prompt(
                        [
                            {
                                label: __("Rejection Reason"),
                                fieldname: "remarks",
                                fieldtype: "Small Text",
                                reqd: 1
                            }
                        ],
                        values => {
                            update_requirement_status(
                                frm,
                                "reject",
                                values.remarks
                            );
                        },
                        __("Reject Requirement"),
                        __("Reject")
                    );

                }
            );

        }


        // 3. Assign Laptop

        if (
            ["Under Review", "Approved"].includes(
                frm.doc.status
            ) &&
            !frm.doc.quotation
        ) {

            frm.add_custom_button(
                __("Assign Laptop"),
                () => {
                    show_laptop_dialog(frm);
                }
            );

        }
        // 4. Create Quotation
        if (
            frm.doc.status === "Approved" &&
            !frm.doc.quotation &&
            (frm.doc.recommended_item || frm.doc.matched_item) &&
            frappe.model.can_create("Quotation")
        ) {

            frm.add_custom_button(
                __("Create Quotation"),
                () => {

                    if (frm.is_dirty()) {

                        frappe.msgprint(
                            __("Please save your changes before proceeding.")
                        );

                        return;

                    }

                    frappe.model.open_mapped_doc({

                        method: "eval.eval.doctype.laptop_requirement.laptop_requirement.make_quotation",

                        frm: frm

                    });

                }
            );

        }
        // 5. View Existing Quotation

        if (frm.doc.quotation) {

            frm.add_custom_button(
                __("View Quotation"),
                () => {

                    frappe.set_route(
                        "Form",
                        "Quotation",
                        frm.doc.quotation
                    );

                }
            );

        }

    }

});


// Update Requirement Status

async function update_requirement_status(
    frm,
    action,
    remarks = null
) {

    if (frm.is_dirty()) {

        frappe.msgprint(
            __("Please save your changes before proceeding.")
        );

        return;

    }

    const response = await frappe.call({

        method: "eval.eval.doctype.laptop_requirement.laptop_requirement.review_requirement",

        type: "POST",

        args: {
            name: frm.doc.name,
            action: action,
            remarks: remarks
        },

        freeze: true,

        freeze_message: __("Updating Requirement...")

    });

    if (response.message) {

        frappe.show_alert({

            message: response.message.message,

            indicator: "green"

        });

        await frm.reload_doc();

    }

}


// Show Laptop Selection Dialog

function show_laptop_dialog(frm) {

    if (frm.is_dirty()) {

        frappe.msgprint(
            __("Please save your changes before proceeding.")
        );

        return;

    }

    frappe.prompt(
        [
            {
                label: __("Recommended Laptop"),
                fieldname: "item_code",
                fieldtype: "Link",
                options: "Item",
                reqd: 1,

                default:
                    frm.doc.recommended_item ||
                    frm.doc.matched_item ||
                    "",

                get_query() {

                    return {
                        filters: {
                            variant_of: "ABC-LAPTOP",
                            disabled: 0,
                            is_sales_item: 1
                        }
                    };

                }
            }
        ],

        values => {

            assign_laptop(frm, values.item_code);

        },

        __("Assign Laptop"),

        __("Assign")

    );

}


// Assign Laptop through Server API

async function assign_laptop(frm, item_code) {

    const response = await frappe.call({

        method: "eval.eval.doctype.laptop_requirement.laptop_requirement.assign_laptop_item",

        type: "POST",

        args: {
            name: frm.doc.name,
            item_code: item_code
        },

        freeze: true,

        freeze_message: __("Assigning Laptop...")

    });

    if (response.message) {

        frappe.show_alert({

            message: response.message.message,

            indicator: "green"

        });

        await frm.reload_doc();

    }

}