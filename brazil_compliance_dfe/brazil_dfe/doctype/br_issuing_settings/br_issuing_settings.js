frappe.ui.form.on("BR Issuing Settings", {
	refresh(frm) {
		// `hide_toolbar` also hides the menu, which has the actions to delete and duplicate.
		if (!frm.is_new()) frm.page.show_menu();
	},
});
