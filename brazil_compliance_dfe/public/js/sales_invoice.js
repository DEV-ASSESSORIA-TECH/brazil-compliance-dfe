frappe.ui.form.on("Sales Invoice", {
	refresh(frm) {
		add_view_button(frm);
		const { docstatus, is_return, is_opening, items } = frm.doc;
		if (docstatus !== 1 || is_return || is_opening === "Yes") return;
		if (!(items || []).some((row) => row.br_national_service)) return;
		if (!frappe.model.can_create("BR Fiscal Document")) return;
		frm.add_custom_button(__("NFS-e Drafts"), () => create_documents(frm), __("Create"));
	},
});

async function add_view_button(frm) {
	if (frm.is_new() || !frappe.model.can_read("BR Fiscal Document")) return;
	const name = frm.doc.name;
	const filters = { sales_invoice: name };
	const count = await frappe.db.count("BR Fiscal Document", { filters });
	// The user can have opened another invoice meanwhile.
	if (!count || frm.doc.name !== name) return;
	frm.add_custom_button(
		__("Fiscal Documents"),
		() => frappe.set_route("List", "BR Fiscal Document", filters),
		__("View")
	);
}

async function create_documents(frm) {
	const { message: names } = await frappe.call({
		method: "brazil_compliance_dfe.brazil_dfe.doctype.br_fiscal_document.br_fiscal_document.create_documents",
		args: { sales_invoice: frm.doc.name },
		freeze: true,
	});
	if (names.length === 1) {
		frappe.set_route("Form", "BR Fiscal Document", names[0]);
		return;
	}
	frappe.show_alert(
		names.length
			? { message: __("{0} drafts created. Nothing was sent.", [names.length]), indicator: "green" }
			: { message: __("Every NFS-e of the invoice already has a document"), indicator: "blue" }
	);
	frappe.set_route("List", "BR Fiscal Document", { sales_invoice: frm.doc.name });
}
