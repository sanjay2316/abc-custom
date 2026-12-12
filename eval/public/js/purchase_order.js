frappe.ui.form.on("Purchase Order", {
    refresh(frm) {
        if (frm.doc.docstatus === 1) {
            frm.add_custom_button("Create PO Processer", () => {
                frappe.model.open_mapped_doc({
                    method: "eval.api.make_po_processing",
                    frm: frm
                });
                frm.email_doc();
            });
        }
    }
});
