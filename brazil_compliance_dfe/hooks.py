app_name = "brazil_compliance_dfe"
app_title = "Brazil Compliance DF-e"
app_publisher = "ASSESSORIA TECNOLOGIA E GESTÃO"
app_description = "Brazilian electronic fiscal documents for ERPNext"
app_email = "contato@assessoriatech.com"
app_license = "apache-2.0"

# By its app name, brazil_compliance: Frappe would read "owner/brazil-compliance" as an app called "brazil-compliance".
required_apps = ["frappe/erpnext", "brazil_compliance"]

# frappe_provisioning is a Python dependency (pyproject.toml), not a required app.
after_install = "brazil_compliance_dfe.provisioning.apply"
after_migrate = "brazil_compliance_dfe.provisioning.apply"

provisioning_manifests = ["manifests"]

override_doctype_dashboards = {
	"Sales Invoice": "brazil_compliance_dfe.dashboards.get_sales_invoice_dashboard"
}
