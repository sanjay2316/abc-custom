frappe.ui.form.on("PO Processing", {
    refresh(frm) {
        if (frm.doc.docstatus === 1) {
            frm.add_custom_button("Create Purchase Receipt", () => {
                frappe.call({
                    method: "eval.api.purchase_receipt",
                    args: {
                        id: frm.doc.name
                    },
                    callback(r) {
                        if (r.message) {
                            frappe.set_route("Form", "Purchase Receipt", r.message);
                        }
                    }
                });
            });
        }
    },
    before_submit(frm) {
        frm.set_value("barcode", frm.doc.name);
    },
});
