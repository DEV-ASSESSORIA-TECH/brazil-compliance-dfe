app_name = "erpnext_brazil_fiscal"
app_title = "ERPNext Brazil Fiscal"
app_publisher = "ASSESSORIA TECNOLOGIA E GESTÃO"
app_description = "Brazilian electronic fiscal documents for ERPNext"
app_email = "contato@assessoriatech.com"
app_license = "apache-2.0"

# erpnext_brazil by its app name: Frappe would read "owner/erpnext-brazil" as an app called "erpnext-brazil".
required_apps = ["frappe/erpnext", "erpnext_brazil"]

# frappe_provisioning is a Python dependency (pyproject.toml), not a required app.
after_install = "erpnext_brazil_fiscal.provisioning.apply"
after_migrate = "erpnext_brazil_fiscal.provisioning.apply"

provisioning_manifests = ["manifests"]
