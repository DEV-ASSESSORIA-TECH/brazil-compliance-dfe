from io import BytesIO
from unittest.mock import patch
from xml.etree import ElementTree

import frappe
import frappe.client
from pypdf import PdfReader

from brazil_compliance_dfe import files, issuing
from brazil_compliance_dfe.providers.base import AUTHORIZED, CANCELLED, Answer, NoAnswer
from brazil_compliance_dfe.providers.simulated import SimulatedProvider, get_access_key, make_pdf, make_xml
from brazil_compliance_dfe.tests.utils import FiscalTestCase


class TestFiles(FiscalTestCase):
	def setUp(self):
		super().setUp()
		for target, name in ((issuing, "enqueue_process"), (frappe.local.db, "commit")):
			patcher = patch.object(target, name)
			patcher.start()
			self.addCleanup(patcher.stop)
		self.doc = self.new_document()

	def send(self):
		issuing.issue(self.doc.name)
		issuing.process(self.doc.name)
		return self.doc.reload().status

	def file(self, field):
		return frappe.get_doc("File", {"attached_to_name": self.doc.name, "attached_to_field": field})

	def attach(self, **values):
		return frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "note.txt",
				"content": frappe.generate_hash(),
				"attached_to_doctype": self.doc.doctype,
				"attached_to_name": self.doc.name,
				"is_private": 1,
				**values,
			}
		)

	def test_authorized_document_has_its_files(self):
		self.assertEqual(self.send(), "Authorized")
		key = get_access_key(self.doc)
		for field, content, extension in (
			("xml_file", make_xml("document", self.doc, key), "xml"),
			("pdf_file", make_pdf(self.doc, key), "pdf"),
		):
			file = self.file(field)
			self.assertEqual(self.doc.get(field), file.file_url)
			self.assertTrue(file.is_private and file.file_url.startswith("/private/files/"))
			self.assertTrue(file.file_name.startswith(key) and file.file_name.endswith(extension))
			with open(file.get_full_path(), "rb") as stored:
				self.assertEqual(stored.read(), content)
		self.assertFalse(self.doc.needs_attention)

	def test_simulated_files_are_valid_and_say_what_they_are(self):
		self.doc.party_name = "A (B) \\\\ <C> & Ção"
		root = ElementTree.fromstring(make_xml("document", self.doc, "1"))
		self.assertEqual((root.get("legalValue"), root.findtext("recipient")), ("none", self.doc.party_name))
		text = PdfReader(BytesIO(make_pdf(self.doc, "1")), strict=True).pages[0].extract_text()
		self.assertIn("SEM VALOR FISCAL", text)
		self.assertIn(self.doc.party_name, text)

	def test_cancellation_keeps_both_xml(self):
		self.send()
		authorized = self.doc.xml_file
		issuing.cancel(self.doc.name, "Service was not provided")
		self.doc.reload()
		self.assertEqual((self.doc.status, self.doc.xml_file), ("Cancelled", authorized))
		self.assertIn(b"cancellation", self.file("cancellation_xml_file").get_content(encodings=[]))

	def test_rejected_document_has_no_files(self):
		self.settings.simulated_answer = "Reject"
		self.settings.save()
		self.assertEqual(self.send(), "Rejected")
		self.assertFalse(any(self.doc.get(field) for field in files.FILE_FIELDS))

	def test_another_xml_does_not_replace_the_authorized_one(self):
		self.send()
		other = Answer(AUTHORIZED, access_key=self.doc.access_key, xml=b"<other/>", pdf=b"other")
		before = self.file("xml_file").content_hash
		with patch.object(SimulatedProvider, "query", return_value=other):
			issuing.query(self.doc.name)
		self.assertEqual(self.file("xml_file").content_hash, before)

	def test_file_that_was_not_saved_does_not_undo_the_authorization(self):
		create_file = files.create_file

		def fail(doc, field, *args):
			if field == "xml_file":
				raise OSError("disk full")
			return create_file(doc, field, *args)

		with patch.object(files, "create_file", fail):
			self.assertEqual(self.send(), "Authorized")
		self.assertTrue(self.doc.pdf_file and not self.doc.xml_file)
		self.assertTrue(self.doc.needs_attention and self.doc.last_error)
		self.assertTrue(frappe.db.exists("Error Log", {"reference_name": self.doc.name}))
		issuing.query(self.doc.name)
		self.doc.reload()
		self.assertTrue(self.doc.xml_file)
		self.assertFalse(self.doc.needs_attention or self.doc.last_error)

	def test_query_brings_the_missing_xml_of_a_cancelled_document(self):
		with patch.object(files, "create_file", side_effect=OSError("disk full")):
			self.send()
			self.assertEqual(issuing.cancel(self.doc.name, "Service was not provided"), "Cancelled")
		self.doc.reload()
		self.assertTrue(self.doc.needs_attention)
		self.doc.run_method("onload")
		self.assertTrue(self.doc.get_onload("can_query"))
		events = len(self.doc.events)
		with patch.object(SimulatedProvider, "query", return_value=Answer(CANCELLED)):
			issuing.query(self.doc.name)
		self.assertTrue(self.doc.reload().needs_attention)

		self.assertEqual(issuing.query(self.doc.name), "Cancelled")
		self.doc.reload()
		self.assertTrue(self.doc.xml_file and self.doc.pdf_file and self.doc.cancellation_xml_file)
		self.assertEqual((self.doc.needs_attention, len(self.doc.events)), (0, events))
		self.assertRefused("is not queried", issuing.query, self.doc.name)

	def test_file_that_is_found_by_the_query(self):
		with patch.object(SimulatedProvider, "issue", side_effect=NoAnswer):
			self.assertEqual(self.send(), "Pending")
		issuing.query(self.doc.name)
		self.assertTrue(self.doc.reload().xml_file)

	def test_files_of_the_provider_are_protected(self):
		self.send()
		for field, value in (
			("file_name", "other.xml"),
			("attached_to_name", self.new_document().name),
			("attached_to_field", None),
			("is_private", 0),
		):
			with self.subTest(field):
				file = self.file("xml_file")
				file.set(field, value)
				self.assertRefused("cannot be changed|are private", file.save)
				self.assertTrue(self.file("xml_file").exists_on_disk())
		self.assertRefused("cannot be deleted", self.file("pdf_file").delete)
		self.doc.xml_file = "/private/files/other.xml"
		self.assertRefused("not changed by hand", self.doc.save)

	def test_files_are_protected_in_the_api(self):
		self.send()
		file = self.file("xml_file")
		for doctype, name, field, value, message in (
			("File", file.name, "file_url", "/private/files/other.xml", "cannot be changed"),
			("File", file.name, "attached_to_name", "DF-0000-00000", "cannot be changed"),
			(self.doc.doctype, self.doc.name, "xml_file", "/files/other.xml", "not changed by hand"),
		):
			with self.subTest(field):
				self.assertRefused(message, frappe.client.set_value, doctype, name, field, value)

	def test_copy_of_a_file_does_not_publish_the_original(self):
		self.send()
		original = self.file("xml_file")
		copy = self.attach(
			attached_to_doctype="Company",
			attached_to_name=self.company,
			file_name="copy.xml",
			content=original.get_content(),
		).insert()
		self.assertEqual(copy.content_hash, original.content_hash)
		copy.is_private = 0
		self.assertRefused("are private", copy.save)
		original.reload()
		self.assertTrue(original.is_private and original.exists_on_disk())

	def test_only_the_provider_fills_the_fields(self):
		self.assertRefused("Only the provider", self.attach(attached_to_field="xml_file").insert)
		doc = self.new_document(xml_file="/private/files/other.xml")
		self.assertFalse(doc.reload().xml_file)

	def test_other_attachments(self):
		self.assertRefused("are private", self.attach(is_private=0).insert)
		file = self.attach().insert()
		file.delete()
		self.assertFalse(frappe.db.exists("File", file.name))
