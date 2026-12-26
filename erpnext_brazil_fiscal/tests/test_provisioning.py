import frappe
from frappe.tests import IntegrationTestCase

from erpnext_brazil_fiscal import provisioning


class TestProvisioning(IntegrationTestCase):
	def test_required_apps_are_installed_first(self):
		installed = frappe.get_installed_apps()
		position = installed.index("erpnext_brazil_fiscal")
		for app in ("erpnext", "erpnext_brazil"):
			self.assertLess(installed.index(app), position, app)

	def test_site_matches_the_manifests(self):
		result = provisioning.provisioner().plan()
		self.assertFalse(result.violations)
		self.assertFalse(result.writes)

	def test_apply_is_repeatable(self):
		provisioning.apply()
		provisioning.apply()
