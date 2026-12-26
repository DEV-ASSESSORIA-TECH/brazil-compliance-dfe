from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from brazil_compliance_dfe import issuing
from brazil_compliance_dfe.brazil_dfe.doctype.br_fiscal_document.br_fiscal_document import (
	ACCESS_KEYS,
	BRFiscalDocument,
)
from brazil_compliance_dfe.brazil_dfe.doctype.br_issuing_settings.br_issuing_settings import (
	BRIssuingSettings,
)
from brazil_compliance_dfe.providers import PROVIDERS
from brazil_compliance_dfe.providers.base import AUTHORIZED, NOT_FOUND, Answer, NoAnswer
from brazil_compliance_dfe.providers.simulated import SimulatedProvider, get_access_key
from brazil_compliance_dfe.tests.utils import NFSE_KEY, FiscalTestCase

REASON = "Service was not provided"


def reserve_only(settings):
	settings.sequence = settings.get_sequence()


class TestSimulatedKey(UnitTestCase):
	def test_official_format_without_repetition(self):
		for document_type, pattern in ACCESS_KEYS.items():
			keys = set()
			for series, number in ((1, 1), (1, 2), (2, 1), (999, 999_999_999)):
				doc = frappe._dict(
					document_type=document_type,
					company_tax_id="12.ABC.345/01DE-35",
					series=series,
					number=number,
				)
				key = get_access_key(doc)
				self.assertRegex(key, f"^{pattern.pattern}$")
				keys.add(key)
			self.assertEqual(len(keys), 4)


class TestProviders(UnitTestCase):
	def test_every_provider_is_an_option(self):
		for doctype in ("BR Issuing Settings", "BR Fiscal Document"):
			options = frappe.get_meta(doctype).get_field("provider").options.split("\n")
			self.assertEqual({option for option in options if option}, set(PROVIDERS))


class TestNumbering(FiscalTestCase):
	def send(self, doc):
		doc.set_status("Pending")
		return doc.series, doc.number

	def test_number_comes_with_the_sending(self):
		first, second = self.new_document(), self.new_document()
		self.assertFalse(first.number)
		self.assertEqual(self.send(second), (1, 1))
		self.assertEqual(self.send(first), (1, 2))
		self.assertEqual(first.reload().provider, "Simulated")
		self.assertEqual(self.settings.reload().next_number, 3)

	def test_rejected_document_keeps_its_number(self):
		doc = self.new_document()
		self.send(doc)
		doc.set_status("Rejected")
		self.settings.reload().update({"series": 7, "next_number": 50})
		self.settings.save()
		self.assertEqual(self.send(doc), (1, 1))
		self.assertEqual(self.send(self.new_document()), (7, 50))

	def test_numbered_document_keeps_what_the_number_belongs_to(self):
		doc = self.new_document()
		self.send(doc)
		doc.set_status("Rejected")
		doc.environment = "Production"
		self.assertRefused("keeps its company, type and environment", doc.save)
		doc.reload()
		doc.sales_invoice = self.new_invoice(company=self.new_company("Other Test Issuer")).name
		self.assertRefused("keeps its company, type and environment", doc.save)

	def test_number_is_not_changed_by_hand(self):
		doc = self.new_document()
		for values in ({"number": 9}, {"series": 9}, {"provider": "Simulated"}, {"numbering_key": "x"}):
			with self.subTest(values):
				copy = frappe.get_doc(doc.doctype, doc.name)
				copy.update(values)
				self.assertRefused("not changed by hand", copy.save)
				self.assertRefused("comes with the sending", self.new_document, **values)

	def test_document_without_settings(self):
		doc = self.new_document(environment="Production")
		self.assertRefused("Create the", doc.set_status, "Pending")

	def test_used_number_is_refused(self):
		self.send(self.new_document())
		self.settings.reload().next_number = 1
		self.assertRefused("was already used. The next one is 2", self.settings.save)
		self.settings.reload().series = 2
		self.settings.save()
		self.send(self.new_document())
		self.settings.reload().update({"series": 1, "next_number": 1})
		self.assertRefused("was already used", self.settings.save)
		# Written to the database without the validation: the unique index is the last barrier.
		self.settings.db_set({"series": 1, "next_number": 1})
		self.settings.db_set("sequence", self.settings.get_sequence())
		doc = self.new_document()
		with self.assertRaises(frappe.UniqueValidationError):
			self.send(doc)

	def test_companies_with_the_same_cnpj_do_not_share_a_series(self):
		other = self.new_company("Same CNPJ Test Issuer")
		self.assertRefused("already uses the series 1", self.new_settings, other)
		self.new_settings(other, series=2)
		different = self.new_company("Different CNPJ Test Issuer")
		frappe.db.set_value("Company", different, "tax_id", "11.444.777/0001-61")
		self.new_settings(different)

	def test_series_is_reserved_in_the_database(self):
		other = self.new_company("Same CNPJ Test Issuer")
		# As if both had been validated before either was saved.
		with patch.object(BRIssuingSettings, "validate_shared_series", reserve_only):
			with self.assertRaises(frappe.UniqueValidationError):
				self.new_settings(other)

	def test_company_that_changed_its_cnpj(self):
		rejected, draft = self.new_document(), self.new_document()
		self.send(rejected)
		rejected.set_status("Rejected")
		self.addCleanup(frappe.clear_document_cache, "Company", self.company)
		frappe.db.set_value("Company", self.company, "tax_id", "11.444.777/0001-61")
		self.assertRefused("belongs to the CNPJ", self.send, rejected)
		self.assertRefused("changed. Check the series", self.send, draft)
		self.settings.reload().save()
		self.assertEqual(self.send(draft.reload()), (1, 2))

	def test_limits(self):
		company = self.new_company("Limits Test Issuer")
		frappe.db.set_value("Company", company, "tax_id", "11.444.777/0001-61")
		for values, message in (
			({"series": 90000}, "goes from 0 to 89999"),
			({"document_type": "NF-e", "series": 1000}, "goes from 0 to 999"),
			({"next_number": 0}, "goes from 1 to"),
			({"next_number": 10**15}, "goes from 1 to"),
		):
			with self.subTest(values):
				self.assertRefused(message, self.new_settings, company, **values)
		settings = self.new_settings(company, next_number=10**15 - 1)
		doc = self.new_document(self.new_invoice(company=company))
		self.assertEqual(self.send(doc), (1, 10**15 - 1))
		self.assertEqual(settings.reload().next_number, 10**15)
		self.assertRefused(
			"reached its last number", self.send, self.new_document(self.new_invoice(company=company))
		)

	def test_simulated_provider_is_only_for_tests(self):
		self.assertRefused("does not work in the environment", self.new_settings, environment="Production")

	def test_company_without_cnpj(self):
		frappe.db.set_value("Company", self.company, "tax_id", None)
		self.assertRefused("Fill in the CNPJ", self.settings.reload().save)


class TestIssuing(FiscalTestCase):
	def setUp(self):
		super().setUp()
		# Without real commits, `tearDown` undoes everything.
		self.committed = []
		patcher = patch.object(frappe.local.db, "commit", lambda: self.committed.append(self.saved_status()))
		patcher.start()
		self.addCleanup(patcher.stop)
		self.doc = self.new_document()

	def saved_status(self):
		return frappe.db.get_value("BR Fiscal Document", self.doc.name, ["status", "number"])

	def answer(self, answer):
		self.settings.reload().simulated_answer = answer
		self.settings.save()

	def events(self):
		return [row.event for row in self.doc.reload().events]

	def provider(self, **answers):
		"""Provider that gives the listed answers in order, and records its calls."""
		calls = self.calls = []

		class FakeProvider(SimulatedProvider):
			def reply(self, method):
				calls.append(method)
				answer = answers[method].pop(0)
				if isinstance(answer, Exception):
					raise answer
				return answer

			def issue(self, doc):
				return self.reply("issue")

			def query(self, doc):
				return self.reply("query")

			def cancel(self, doc, reason):
				return self.reply("cancel")

		patcher = patch.dict(PROVIDERS, {"Simulated": FakeProvider})
		patcher.start()
		self.addCleanup(patcher.stop)

	def test_authorized(self):
		self.assertEqual(issuing.issue(self.doc.name), "Authorized")
		self.assertEqual(self.events(), ["Sent", "Authorized"])
		self.assertEqual(self.doc.access_key, get_access_key(self.doc))
		# The number was saved before the call.
		self.assertEqual(self.committed, [("Pending", 1)])
		self.assertRefused("cannot change to", issuing.issue, self.doc.name)

	def test_rejected_and_corrected(self):
		self.answer("Reject")
		self.assertEqual(issuing.issue(self.doc.name), "Rejected")
		self.assertEqual(self.doc.reload().events[-1].code, "SIM001")
		self.answer("Authorize")
		self.assertEqual(issuing.issue(self.doc.name), "Authorized")
		self.assertEqual(self.doc.reload().number, 1)

	def test_lost_answer_is_solved_by_the_query(self):
		self.answer("No Answer")
		self.assertEqual(issuing.issue(self.doc.name), "Pending")
		self.assertEqual(issuing.query(self.doc.name), "Authorized")
		self.assertEqual(self.events(), ["Sent", "No Answer", "Authorized"])

	def test_sends_again_only_what_was_not_received(self):
		self.provider(
			issue=[NoAnswer(), Answer(AUTHORIZED, access_key=NFSE_KEY)],
			query=[NoAnswer(), Answer(NOT_FOUND)],
		)
		issuing.issue(self.doc.name)
		self.assertEqual(issuing.issue(self.doc.name), "Pending")
		self.assertEqual(self.calls, ["issue", "query"])
		self.assertEqual(issuing.issue(self.doc.name), "Authorized")
		self.assertEqual(self.calls, ["issue", "query", "query", "issue"])
		self.assertEqual(self.events(), ["Sent", "No Answer", "No Answer", "Not Found", "Sent", "Authorized"])
		self.assertEqual(self.doc.number, 1)

	def test_received_document_is_not_sent_again(self):
		self.provider(issue=[NoAnswer()], query=[Answer(AUTHORIZED, access_key=NFSE_KEY)])
		issuing.issue(self.doc.name)
		self.assertEqual(issuing.issue(self.doc.name), "Authorized")
		self.assertEqual(self.calls, ["issue", "query"])

	def test_failure_of_the_provider_leaves_the_document_pending(self):
		self.provider(issue=[RuntimeError("bug")])
		with self.assertRaises(RuntimeError):
			issuing.issue(self.doc.name)
		self.assertEqual(self.committed, [("Pending", 1)])

	def test_request_that_lost_the_turn_does_not_call_the_provider(self):
		self.provider(issue=[])

		def commit():
			# Another request locks the document between the commit and the lock of this one.
			frappe.get_doc(self.doc.doctype, self.doc.name).record_event("No Answer")

		with patch.object(frappe.local.db, "commit", commit):
			self.assertEqual(issuing.issue(self.doc.name), "Pending")
		self.assertEqual(self.calls, [])

	def test_discarded_answer_does_not_send_again(self):
		self.provider(issue=[NoAnswer()], query=[Answer(NOT_FOUND)])
		issuing.issue(self.doc.name)
		record_event = BRFiscalDocument.record_event

		def deadlock(doc, event, *args, **details):
			if event == "Not Found":
				raise frappe.QueryDeadlockError
			record_event(doc, event, *args, **details)

		def authorize():
			# Another request solves the document while this one waits to try again.
			frappe.get_doc(self.doc.doctype, self.doc.name).set_status("Authorized", access_key=NFSE_KEY)

		with (
			patch.object(BRFiscalDocument, "record_event", deadlock),
			patch.object(frappe.local.db, "rollback", authorize),
		):
			self.assertEqual(issuing.issue(self.doc.name), "Authorized")
		self.assertEqual(self.calls, ["issue", "query"])
		self.assertEqual(self.events(), ["Sent", "No Answer", "Authorized"])

	def test_deadlock_repeats_only_the_saving(self):
		self.provider(issue=[Answer(AUTHORIZED, access_key=NFSE_KEY)])
		set_status, failures = BRFiscalDocument.set_status, [frappe.QueryDeadlockError] * 2

		def fail_twice(doc, status, **details):
			if status == "Authorized" and failures:
				raise failures.pop()
			set_status(doc, status, **details)

		with (
			patch.object(BRFiscalDocument, "set_status", fail_twice),
			patch.object(frappe.local.db, "rollback"),
		):
			self.assertEqual(issuing.issue(self.doc.name), "Authorized")
		self.assertEqual((failures, self.calls), ([], ["issue"]))
		self.assertEqual(self.events(), ["Sent", "Authorized"])

	def test_cancelled(self):
		issuing.issue(self.doc.name)
		self.assertRefused("from 15 to 255 characters", issuing.cancel, self.doc.name, " short   reason ")
		self.assertEqual(issuing.cancel(self.doc.name, REASON), "Cancelled")
		self.assertEqual(self.events()[-2:], ["Cancellation Requested", "Cancelled"])
		self.assertEqual(self.doc.events[-2].message, REASON)
		self.assertRefused("Only an authorized document", issuing.cancel, self.doc.name, REASON)

	def test_refused_cancellation_keeps_the_document_authorized(self):
		issuing.issue(self.doc.name)
		self.answer("Reject")
		self.assertEqual(issuing.cancel(self.doc.name, REASON), "Authorized")
		self.assertEqual(self.events()[-1], "Cancellation Refused")
		self.assertEqual(issuing.query(self.doc.name), "Authorized")

	def test_lost_cancellation_is_queried_before_another_request(self):
		issuing.issue(self.doc.name)
		self.answer("No Answer")
		self.assertEqual(issuing.cancel(self.doc.name, REASON), "Authorized")
		self.assertEqual(issuing.cancel(self.doc.name, REASON), "Cancelled")
		self.assertEqual(self.events().count("Cancellation Requested"), 1)

	def test_cancellation_that_did_not_arrive_is_requested_again(self):
		issuing.issue(self.doc.name)
		self.answer("Not Received")
		issuing.cancel(self.doc.name, REASON)
		self.assertEqual(issuing.query(self.doc.name), "Authorized")
		issuing.cancel(self.doc.name, REASON)
		self.assertEqual(self.events().count("Cancellation Requested"), 2)

	def test_only_issued_documents_are_sent(self):
		received = self.new_received().insert()
		for method, args in ((issuing.issue, ()), (issuing.query, ()), (issuing.cancel, (REASON,))):
			self.assertRefused("Only an issued document", method, received.name, *args)
		self.assertRefused("is not queried", issuing.query, self.doc.name)

	def test_permission(self):
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": "auditor@example.com",
				"first_name": "Auditor",
				"send_welcome_email": 0,
				"roles": [{"role": "Auditor"}],
			}
		).insert()
		frappe.set_user(user.name)
		for method, args in ((issuing.issue, ()), (issuing.query, ()), (issuing.cancel, (REASON,))):
			for name in (self.doc.name, "DF-0000-00000"):
				with self.assertRaises(frappe.PermissionError):
					method(name, *args)

	def test_form_offers_the_provider_only_with_settings(self):
		self.doc.run_method("onload")
		self.assertTrue(self.doc.get_onload("can_issue"))
		self.settings.delete()
		self.doc.run_method("onload")
		self.assertFalse(self.doc.get_onload("can_issue"))


class TestSimultaneousSending(FiscalTestCase):
	"""Real commits in separate connections. Everything created here is deleted at the end."""

	def setUp(self):
		super().setUp()
		self.names = []
		self.addCleanup(self.delete_everything)

	def tearDown(self):
		frappe.set_user("Administrator")

	def delete_everything(self):
		frappe.db.rollback()
		invoices = frappe.get_all("Sales Invoice", {"company": self.company}, pluck="name")
		for table in ("Item", "Tax", "Event"):
			frappe.db.delete(f"BR Fiscal Document {table}", {"parent": ("in", self.names)})
		frappe.db.delete("BR Fiscal Document", {"name": ("in", self.names)})
		frappe.db.delete("Sales Invoice Item", {"parent": ("in", invoices)})
		for doctype, name in (
			("Sales Invoice", ("in", invoices)),
			("BR Issuing Settings", self.settings.name),
			("Item", self.item.name),
			("Customer", self.customer.name),
			("Company", self.company),
		):
			if name != ("in", []):
				frappe.db.delete(doctype, {"name": name})
		frappe.db.commit()
		frappe.clear_cache()

	def run_together(self, names):
		site = frappe.local.site

		def send(name):
			frappe.init(site)
			frappe.connect()
			try:
				frappe.set_user("Administrator")
				status = issuing.issue(name)
				frappe.db.commit()
				return status
			except Exception as error:
				frappe.db.rollback()
				return type(error).__name__
			finally:
				frappe.destroy()

		with ThreadPoolExecutor(len(names)) as pool:
			return list(pool.map(send, names))

	def test_numbers_are_not_repeated(self):
		self.names = [self.new_document().name for _ in range(6)]
		frappe.db.commit()
		self.assertEqual(self.run_together(self.names), ["Authorized"] * 6)
		frappe.db.rollback()
		numbers = frappe.get_all("BR Fiscal Document", {"name": ("in", self.names)}, pluck="number")
		self.assertEqual(sorted(numbers), [1, 2, 3, 4, 5, 6])

	def test_same_document_is_issued_once(self):
		self.names = [self.new_document().name]
		frappe.db.commit()
		answers = self.run_together(self.names * 4)
		self.assertIn("Authorized", answers)
		frappe.db.rollback()
		doc = frappe.get_doc("BR Fiscal Document", self.names[0])
		self.assertEqual((doc.status, doc.number), ("Authorized", 1))
		self.assertEqual([row.event for row in doc.events].count("Authorized"), 1)
		self.assertEqual(self.settings.reload().next_number, 2)
