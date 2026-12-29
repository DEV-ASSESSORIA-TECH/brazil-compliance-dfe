import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance_dfe import hooks


class TestMenu(IntegrationTestCase):
	def test_every_screen_is_in_the_brazil_menu(self):
		listed = {item["link_to"] for section in hooks.brazil_menu_items for item in section["items"]}
		screens = frappe.get_all("DocType", {"module": "Brazil DFe", "istable": 0}, pluck="name")
		self.assertEqual(listed, set(screens))

	def test_no_screen_has_the_sidebar_and_the_comments(self):
		filters = {"module": "Brazil DFe", "istable": 0, "hide_toolbar": 0}
		self.assertEqual(frappe.get_all("DocType", filters, pluck="name"), [])
