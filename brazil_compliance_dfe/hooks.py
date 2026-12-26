app_name = "brazil_compliance_dfe"
app_title = "Brazil Compliance DF-e"
app_publisher = "ASSESSORIA TECNOLOGIA E GESTÃO"
app_description = "Brazilian electronic fiscal documents for ERPNext"
app_email = "contato@assessoriatech.com"
app_license = "apache-2.0"

# Brazil Compliance by its app name, erpnext_brazil: Frappe would read "owner/erpnext-brazil" as an app called "erpnext-brazil".
required_apps = ["frappe/erpnext", "erpnext_brazil"]

# frappe_provisioning is a Python dependency (pyproject.toml), not a required app.
after_install = "brazil_compliance_dfe.provisioning.apply"
after_migrate = "brazil_compliance_dfe.provisioning.apply"

provisioning_manifests = ["manifests"]
