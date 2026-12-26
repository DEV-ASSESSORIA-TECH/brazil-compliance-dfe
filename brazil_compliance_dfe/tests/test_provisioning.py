import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance_dfe import provisioning


class TestProvisioning(IntegrationTestCase):
	def test_required_apps_are_installed_first(self):
		installed = frappe.get_installed_apps()
		position = installed.index("brazil_compliance_dfe")
		for app in ("erpnext", "brazil_compliance"):
			self.assertLess(installed.index(app), position, app)

	def test_site_matches_the_manifests(self):
		result = provisioning.provisioner().plan()
		self.assertFalse(result.violations)
		self.assertFalse(result.writes)

	def test_apply_is_repeatable(self):
		provisioning.apply()
		provisioning.apply()
