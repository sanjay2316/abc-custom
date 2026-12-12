// Copyright (c) 2026, sanjay and contributors
// For license information, please see license.txt

frappe.ui.form.on("PO Processing", {
    before_save(frm) {
        frm.doc.barcode
    },
});
