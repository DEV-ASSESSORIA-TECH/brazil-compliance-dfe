frappe.ui.form.on("BR Fiscal Document", {
	refresh(frm) {
		// `hide_toolbar` also hides the menu, which has the actions to delete and duplicate.
		if (!frm.is_new()) frm.page.show_menu();
		if (frm.is_new()) {
			set_party_type(frm);
		} else if (!["Draft", "Rejected"].includes(frm.doc.status)) {
			// The server refuses changes in every other status.
			frm.disable_form();
		}
		add_provider_buttons(frm);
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

function add_provider_buttons(frm) {
	if (frm.is_new() || !frm.doc.__onload?.can_issue || !frm.has_perm("write")) return;

	const call = (method, args) =>
		frappe
			.call({
				method: `brazil_compliance_dfe.issuing.${method}`,
				args: { name: frm.doc.name, ...args },
				freeze: true,
			})
			.always(() => frm.reload_doc());
	const { status, provider } = frm.doc;

	if (["Draft", "Rejected"].includes(status)) {
		frm.add_custom_button(__("Send"), async () => {
			if (frm.is_dirty()) await frm.save();
			call("issue");
		});
	} else if (provider && status === "Pending") {
		if (frm.doc.__onload.can_query) {
			frm.add_custom_button(__("Query Situation"), () => call("query"));
		}
		// The server queries before sending again.
		frm.add_custom_button(__("Send Again"), () => call("issue"));
	} else if (provider && status === "Cancelled" && frm.doc.__onload.can_query) {
		// Only to bring an XML that could not be saved.
		frm.add_custom_button(__("Query Situation"), () => call("query"));
	} else if (provider && status === "Authorized") {
		frm.add_custom_button(__("Query Situation"), () => call("query"));
		frm.add_custom_button(__("Cancel Fiscal Document"), () =>
			frappe.prompt(
				{
					fieldname: "reason",
					fieldtype: "Small Text",
					label: __("Reason"),
					reqd: 1,
					description: __("From 15 to 255 characters. The Sales Invoice does not change."),
				},
				(values) => call("cancel", values),
				__("Cancel Fiscal Document"),
				__("Confirm")
			)
		);
	}
}
