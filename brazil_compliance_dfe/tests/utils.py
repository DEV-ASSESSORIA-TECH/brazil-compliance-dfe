import frappe
from frappe.tests import IntegrationTestCase

SOFTWARE, WORKS = "010101", "070201"
NFSE_KEY = "355030821122233300018100000000000012612" + "12345678901"
NFE_KEY = "351226" + "11222333000181" + "550010000000011123456789"


class FiscalTestCase(IntegrationTestCase):
	"""A company, a customer and a service, with submitted invoices and their documents."""

	def setUp(self):
		# Records written without their controllers: only what the document reads, with no chart of accounts.
		self.company = self.new_company("Brazil Test Issuer")
		self.customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "Fiscal Test Customer",
				"customer_type": "Company",
				"br_legal_name": "Fiscal Test Customer LTDA",
			}
		).insert()
		# A site without the setup wizard has no units.
		if not frappe.db.exists("UOM", "Unit"):
			frappe.get_doc({"doctype": "UOM", "uom_name": "Unit"}).insert()
		self.item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "FISCAL-TEST",
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0})
				or frappe.get_doc({"doctype": "Item Group", "item_group_name": "Fiscal Test"}).insert().name,
				"stock_uom": "Unit",
				"is_stock_item": 0,
			}
		)
		self.item.db_insert()
		self.settings = self.new_settings()

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def new_company(self, name, country="Brazil"):
		company = frappe.get_doc(
			{
				"doctype": "Company",
				"name": name,
				"company_name": name,
				"country": country,
				"default_currency": "BRL",
				"br_legal_name": f"{name} LTDA",
				"tax_id": "11.222.333/0001-81",
			}
		)
		company.db_insert()
		return name

	def new_settings(self, company=None, **values):
		return frappe.get_doc(
			{"doctype": "BR Issuing Settings", "company": company or self.company, **values}
		).insert()

	def new_invoice(self, *items, **values):
		"""Submitted invoice with `(service, amount)` items."""
		invoice = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"name": frappe.generate_hash(length=10),
				"company": self.company,
				"customer": self.customer.name,
				"docstatus": 1,
				"is_opening": "No",
				"br_iss_withheld": 1,
				"br_iss_base": 1000,
				"br_iss_rate": 2,
				"br_iss_amount": 20,
				**values,
			}
		)
		for index, (service, amount) in enumerate(items or [(SOFTWARE, 1000)], start=1):
			invoice.append(
				"items",
				{
					"name": frappe.generate_hash(length=10),
					"idx": index,
					"item_code": self.item.name,
					"item_name": "License",
					"description": "<p>Software license</p>",
					"br_national_service": service,
					"qty": 2,
					"uom": "Unit",
					"base_net_rate": amount / 2,
					"base_net_amount": amount,
				},
			)
		invoice.db_insert()
		for row in invoice.items:
			row.parent = invoice.name
			row.db_insert()
		return invoice

	def new_divided_invoice(self):
		"""Submitted invoice with two NFS-e: the row of each one, as Brazil Compliance saves it."""
		invoice = self.new_invoice((SOFTWARE, 600), (WORKS, 300), (None, 50), (SOFTWARE, 400))
		for item, number in zip(invoice.items, (1, 2, 0, 1), strict=True):
			item.db_set("br_service_number", number)
		for number, (service, base, rate, withheld) in enumerate(
			((SOFTWARE, 1000, 2, 0), (WORKS, 300, 5, 1)), start=1
		):
			invoice.append(
				"br_services",
				{
					"idx": number,
					"national_service": service,
					"net_amount": base,
					"iss_base": base,
					"iss_rate": rate,
					"iss_amount": base * rate / 100,
					"iss_withheld": withheld,
				},
			).db_insert()
		return invoice

	def new_document(self, invoice=None, **values):
		return frappe.get_doc(
			{
				"doctype": "BR Fiscal Document",
				"company": self.company,
				"sales_invoice": (invoice or self.new_invoice()).name,
				**values,
			}
		).insert()

	def new_received(self, **values):
		return frappe.get_doc(
			{
				"doctype": "BR Fiscal Document",
				"direction": "Received",
				"company": self.company,
				"party_name": "Supplier LTDA",
				"party_tax_id": "11.444.777/0001-61",
				"access_key": NFSE_KEY,
				"items": [{"description": "Consulting", "amount": 500}],
				**values,
			}
		)

	def assertRefused(self, message, function, *args, **kwargs):
		"""`function` fails with `message`, and leaves nothing behind."""
		frappe.db.savepoint("refused")
		with self.assertRaisesRegex(frappe.ValidationError, message):
			function(*args, **kwargs)
		frappe.db.rollback(save_point="refused")
