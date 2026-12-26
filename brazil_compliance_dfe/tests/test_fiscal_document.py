import frappe
from frappe.boot import get_module_sidebars

from brazil_compliance_dfe.dashboards import get_sales_invoice_dashboard
from brazil_compliance_dfe.tests.utils import NFE_KEY, NFSE_KEY, SOFTWARE, WORKS, FiscalTestCase


class TestFiscalDocument(FiscalTestCase):
	def test_copies_the_sales_invoice(self):
		doc = self.new_document(self.new_invoice((SOFTWARE, 600), (None, 50), (SOFTWARE, 400))).reload()
		self.assertEqual((doc.status, doc.environment, doc.document_type), ("Draft", "Test", "NFS-e"))
		self.assertEqual(
			(doc.company_legal_name, doc.company_tax_id), (f"{self.company} LTDA", "11.222.333/0001-81")
		)
		self.assertEqual((doc.party_type, doc.party), ("Customer", self.customer.name))
		self.assertEqual(doc.party_name, "Fiscal Test Customer LTDA")
		# The item without a service does not belong to an NFS-e.
		self.assertEqual([row.amount for row in doc.items], [600, 400])
		self.assertEqual((doc.items[0].description, doc.items[0].qty), ("Software license", 2))
		self.assertEqual(doc.total, 1000)
		(iss,) = doc.taxes
		self.assertEqual((iss.tax, iss.base, iss.rate, iss.amount, iss.withheld), ("ISS", 1000, 2, 20, 1))
		self.assertFalse(doc.events)

	def test_content_follows_the_records_until_the_document_is_sent(self):
		doc = self.new_document()
		rows = [row.name for row in doc.items + doc.taxes]
		self.customer.db_set("br_legal_name", "New Name LTDA")
		doc.save()
		self.assertEqual(doc.party_name, "New Name LTDA")
		self.assertEqual([row.name for row in doc.items + doc.taxes], rows)

		doc.set_status("Pending")
		self.customer.db_set("br_legal_name", "Later Name LTDA")
		doc.set_status("Authorized", access_key=NFSE_KEY)
		self.assertEqual(doc.reload().party_name, "New Name LTDA")

	def test_refused_invoices(self):
		for values in ({"docstatus": 0}, {"is_return": 1}, {"is_opening": "Yes"}):
			with self.subTest(values):
				self.assertRefused("must be submitted", self.new_document, self.new_invoice(**values))
		for items in ([(None, 10)], [(SOFTWARE, 10), (WORKS, 10)]):
			with self.subTest(items):
				self.assertRefused(
					"exactly one national tax code", self.new_document, self.new_invoice(*items)
				)
		self.assertRefused("Only an issued NFS-e", self.new_document, document_type="NF-e")

	def test_company_outside_brazil(self):
		company = self.new_company("Foreign Test Issuer", country="Portugal")
		self.assertRefused("not a company in Brazil", self.new_document, self.new_invoice(company=company))

	def test_status_flow_records_events(self):
		doc = self.new_document()
		doc.set_status("Pending")
		doc.set_status("Rejected", code="E0014", message="Invalid service")
		doc.set_status("Pending")
		doc.set_status("Authorized", access_key=NFSE_KEY, authorized_at="2026-12-26 10:00:00")
		doc.set_status("Cancelled")
		doc.reload()
		self.assertEqual(
			[row.event for row in doc.events], ["Queued", "Rejected", "Queued", "Authorized", "Cancelled"]
		)
		self.assertEqual((doc.events[1].code, doc.events[1].message), ("E0014", "Invalid service"))
		self.assertEqual(doc.events[0].user, "Administrator")
		self.assertEqual((doc.access_key, str(doc.authorized_at)), (NFSE_KEY, "2026-12-26 10:00:00"))

	def test_invalid_transitions(self):
		doc = self.new_document()
		for status in ("Authorized", "Rejected", "Cancelled", "Draft"):
			with self.subTest(status):
				self.assertRefused("cannot change to", doc.set_status, status)
		doc.set_status("Pending")
		self.assertRefused("cannot change to", doc.set_status, "Pending")

	def test_simultaneous_submissions(self):
		doc = self.new_document()
		first, second = (frappe.get_doc(doc.doctype, doc.name) for _ in range(2))
		first.set_status("Pending")
		with self.assertRaises(frappe.TimestampMismatchError):
			second.set_status("Pending")

	def test_status_is_not_changed_by_hand(self):
		doc = self.new_document()

		def change(**values):
			copy = frappe.get_doc(doc.doctype, doc.name)
			copy.update(values)
			copy.save()

		for values in (
			{"status": "Authorized"},
			{"access_key": NFSE_KEY},
			{"events": [{"event": "Sent", "event_time": "2026-12-26"}]},
		):
			with self.subTest(values):
				self.assertRefused("not changed by hand", change, **values)
		self.assertRefused("not changed by hand", self.new_document, self.new_invoice(), status="Authorized")
		self.assertRefused(
			"comes with the authorization", self.new_document, self.new_invoice(), access_key=NFSE_KEY
		)

	def test_sent_document_is_frozen(self):
		doc = self.new_document()
		doc.set_status("Pending")
		for table, field in (
			(None, "environment"),
			(None, "party_name"),
			("items", "amount"),
			("taxes", "rate"),
		):
			with self.subTest(field=field, table=table):
				copy = frappe.get_doc(doc.doctype, doc.name)
				(copy.get(table)[0] if table else copy).set(
					field, "Production" if field == "environment" else 1
				)
				self.assertRefused("cannot be changed", copy.save)
		copy = frappe.get_doc(doc.doctype, doc.name)
		copy.items = []
		self.assertRefused("cannot be changed", copy.save)
		# As the form saves it: every value as text.
		frappe.get_doc(frappe.parse_json(frappe.as_json(doc.reload()))).save()

	def test_only_drafts_are_deleted(self):
		self.new_document().delete()
		doc = self.new_document()
		doc.set_status("Pending")
		doc.set_status("Rejected")
		self.assertRefused("cannot be deleted", doc.delete)

	def test_one_document_for_each_invoice_and_environment(self):
		invoice = self.new_invoice()
		doc = self.new_document(invoice)
		self.assertRefused("already has the document", self.new_document, invoice)
		self.new_document(invoice, environment="Production")
		doc.set_status("Pending")
		doc.set_status("Authorized", access_key=NFSE_KEY)
		self.assertRefused("already has the document", self.new_document, invoice)
		doc.set_status("Cancelled")
		self.new_document(invoice)

	def test_authorization_requires_a_valid_key(self):
		doc = self.new_document()
		doc.set_status("Pending")
		for key, message in ((None, "Enter the access key"), (NFE_KEY, "is not an access key")):
			with self.subTest(key):
				copy = frappe.get_doc(doc.doctype, doc.name)
				self.assertRefused(message, copy.set_status, "Authorized", access_key=key)

	def test_received_document(self):
		doc = self.new_received(access_key=f" {NFSE_KEY[:25]} {NFSE_KEY[25:]}").insert().reload()
		self.assertEqual((doc.status, doc.access_key, doc.party_type), ("Authorized", NFSE_KEY, "Supplier"))
		self.assertEqual((doc.party_name, doc.total), ("Supplier LTDA", 500))
		self.assertRefused("Enter the access key", self.new_received(access_key=None).insert)
		self.new_received(document_type="NF-e", access_key=NFE_KEY).insert()

	def test_same_key_in_two_companies(self):
		self.new_received().insert()
		self.new_received(company=self.new_company("Brazil Test Receiver")).insert()
		self.assertRefused("already in the document", self.new_received().insert)
		self.assertTrue(frappe.db.has_index("tabBR Fiscal Document", "unique_company_access_key"))

	def test_empty_document_is_not_sent(self):
		doc = frappe.get_doc({"doctype": "BR Fiscal Document", "company": self.company}).insert()
		self.assertRefused("Add the items", doc.set_status, "Pending")

	def test_taxes_have_room_for_ibs_and_cbs(self):
		taxes = [
			{"tax": tax, "cst": "000", "tax_classification": "000001", "base": 500, "rate": rate}
			for tax, rate in (("IBS Estadual", 0.1), ("IBS Municipal", 0), ("CBS", 0.9))
		]
		doc = self.new_received(taxes=taxes).insert().reload()
		self.assertEqual([row.rate for row in doc.taxes], [0.1, 0, 0.9])

	def test_invoice_is_copied_only_for_who_can_read_it(self):
		doc = self.new_document()
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "fiscal@example.com",
				"first_name": "Fiscal",
				"send_welcome_email": 0,
				"roles": [{"role": "Accounts User"}],
			}
		).insert()
		frappe.set_user(user.name)
		doc = frappe.get_doc(doc.doctype, doc.name)
		doc.save()
		frappe.set_user("Administrator")
		other = self.new_company("Other Test Issuer")
		frappe.get_doc(
			{
				"doctype": "User Permission",
				"user": user.name,
				"allow": "Company",
				"for_value": other,
				"apply_to_all_doctypes": 0,
				"applicable_for": "Sales Invoice",
			}
		).insert()
		frappe.set_user(user.name)
		with self.assertRaises(frappe.PermissionError):
			frappe.get_doc(doc.doctype, doc.name).save()

	def test_documents_are_in_the_menu_of_brazil_compliance(self):
		sidebars = get_module_sidebars()
		self.assertIn("Brazil", sidebars)
		self.assertNotIn("Brazil DFe", sidebars)

	def test_connections_of_the_sales_invoice(self):
		data = get_sales_invoice_dashboard({"transactions": []})
		self.assertEqual(data["transactions"][0]["items"], ["BR Fiscal Document"])
		groups = frappe.get_meta("Sales Invoice").get_dashboard_data().transactions
		self.assertIn(["BR Fiscal Document"], [group["items"] for group in groups])
