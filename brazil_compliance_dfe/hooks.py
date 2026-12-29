app_name = "brazil_compliance_dfe"
app_title = "Brazil Compliance DF-e"
app_publisher = "ASSESSORIA TECNOLOGIA E GESTÃO"
app_description = "Brazilian electronic fiscal documents for ERPNext"
app_email = "contato@assessoriatech.com"
app_license = "agpl-3.0"

# By its app name, brazil_compliance: Frappe would read "owner/brazil-compliance" as an app called "brazil-compliance".
required_apps = ["frappe/erpnext", "brazil_compliance"]

# frappe_provisioning is a Python dependency (pyproject.toml), not a required app.
after_install = "brazil_compliance_dfe.provisioning.apply"
after_migrate = "brazil_compliance_dfe.provisioning.apply"

provisioning_manifests = ["manifests"]

# The navigation is in the BR menu of Brazil Compliance: without this, the module gets a desk of its own.
code_only_modules = {"Brazil DFe": ["Brazil"]}
# Read by brazil_compliance. A new screen for the operator is added here.
brazil_menu_items = [
	{
		"label": "Fiscal Documents",
		"icon": "file-text",
		"items": [
			{"label": "BR Fiscal Document", "link_to": "BR Fiscal Document", "icon": "receipt-text"},
			{"label": "BR Issuing Settings", "link_to": "BR Issuing Settings", "icon": "settings"},
		],
	}
]

doc_events = {
	"File": {
		"before_validate": "brazil_compliance_dfe.files.validate_file",
		"on_trash": "brazil_compliance_dfe.files.on_trash_file",
	}
}

# Also recovers what a restart of the server or of Redis took out of the queue.
scheduler_events = {"cron": {"*/5 * * * *": ["brazil_compliance_dfe.issuing.enqueue_due"]}}

doctype_js = {"Sales Invoice": "public/js/sales_invoice.js"}

override_doctype_dashboards = {
	"Sales Invoice": "brazil_compliance_dfe.dashboards.get_sales_invoice_dashboard"
}
