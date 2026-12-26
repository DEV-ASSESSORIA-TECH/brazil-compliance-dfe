frappe.listview_settings["BR Fiscal Document"] = {
	add_fields: ["needs_attention"],

	get_indicator(doc) {
		// A rejected document already has its own colour. The others are shown by status.
		if (doc.needs_attention && doc.status !== "Rejected") {
			return [__("Needs Attention"), "red", "needs_attention,=,1"];
		}
	},

	onload(listview) {
		if (!frappe.model.can_write("BR Fiscal Document")) return;
		listview.page.add_actions_menu_item(__("Send"), () => send(listview), false);
	},
};

function send(listview) {
	const names = listview.get_checked_items(true);
	frappe.confirm(__("Send {0} documents?", [names.length]), async () => {
		const { message } = await frappe.call({
			method: "brazil_compliance_dfe.issuing.issue_many",
			args: { names },
			freeze: true,
		});
		listview.clear_checked_items();
		listview.refresh();
		const errors = Object.entries(message.errors);
		const queued = __("Documents in the sending queue: {0}", [message.queued]);
		if (!errors.length) return frappe.show_alert({ message: queued, indicator: "blue" });
		const rows = errors.map(([name, error]) => {
			return `<li>${frappe.utils.escape_html(name)}: ${frappe.utils.escape_html(error)}</li>`;
		});
		frappe.msgprint({
			title: __("Some Documents Were Not Sent"),
			indicator: "orange",
			message: `<p>${queued}</p><ul>${rows.join("")}</ul>`,
		});
	});
}
