frappe.ui.form.on("BR Fiscal Document", {
	refresh(frm) {
		if (frm.is_new()) {
			set_party_type(frm);
		} else if (!["Draft", "Rejected"].includes(frm.doc.status)) {
			// The server refuses changes in every other status.
			frm.disable_form();
		}
	},

	direction(frm) {
		// Clearing the invoice also clears the company, which is fetched from it.
		if (frm.doc.sales_invoice) frm.set_value("sales_invoice", null);
		frm.set_value("party", null);
		set_party_type(frm);
	},
});

// The server sets it too, but the party is chosen before the first save.
function set_party_type(frm) {
	frm.set_value("party_type", frm.doc.direction === "Received" ? "Supplier" : "Customer");
}
