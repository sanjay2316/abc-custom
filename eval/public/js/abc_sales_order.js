// Phase 2 buttons on submitted customer Sales Orders. No Phase 1 scripts modified.
frappe.ui.form.on("Sales Order", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !frm.perm[0]?.write ||
            ["Closed", "On Hold", "Completed", "Cancelled"].includes(frm.doc.status)) return;
        // The server independently checks the company, source quotation and permissions.
        if (!frm.doc.items?.some(row => row.prevdoc_docname && row.quotation_item)) return;
        const group = __("ABC Production");
        const call = (method, args = {}) => {
            if (frm.is_dirty()) {
                frappe.msgprint(__("Save your changes first."));
                return;
            }
            frappe.call({
                method: "eval.portal.sales_order." + method,
                type: "POST",
                args: {sales_order: frm.doc.name, ...args},
                freeze: true,
                freeze_message: __("Preparing document..."),
                callback(r) {
                    const result = r.message;
                    if (!result) return;
                    if (result.internal_shortages?.length) {
                        const rows = result.internal_shortages.map(x =>
                            frappe.utils.escape_html(x.item_code) + ": " + Number(x.qty).toFixed(3));
                        frappe.msgprint(__("Internal materials still to receive:") + "<br>" + rows.join("<br>"));
                    }
                    if (result.name && result.doctype) {
                        frappe.set_route("Form", result.doctype, result.name);
                    } else if (result.message) {
                        frappe.msgprint(result.message);
                    }
                }
            });
        };
        // Only display buttons for ABC portal orders; no external-company buttons.
        frappe.call({
            method: "eval.portal.sales_order.is_portal_order",
            args: {sales_order: frm.doc.name},
            callback(r) {
                if (!r.message || frm.doc.docstatus !== 1) return;
                frm.add_custom_button(__("Request Display"), () => call("request_parts", {division: "ABCD"}), group);
                frm.add_custom_button(__("Request Components"), () => call("request_parts", {division: "ABCC"}), group);
                frm.add_custom_button(__("Display Sales Order"), () => call("make_internal_order", {division: "ABCD"}), group);
                frm.add_custom_button(__("Components Sales Order"), () => call("make_internal_order", {division: "ABCC"}), group);
                frm.add_custom_button(__("Create Laptop BOM"), () => call("create_laptop_bom"), group);
                frm.add_custom_button(__("Request Shortage"), () => call("request_shortage"), group);
                frm.add_custom_button(__("Create Assembly Work Order"), () => call("create_work_order"), group);
            }
        });
    }
});
