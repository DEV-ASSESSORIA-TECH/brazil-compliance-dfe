from frappe import _


def get_sales_invoice_dashboard(data):
	"""Show the fiscal documents of a Sales Invoice in its connections."""
	data["transactions"].append({"label": _("Fiscal Documents"), "items": ["BR Fiscal Document"]})
	return data
