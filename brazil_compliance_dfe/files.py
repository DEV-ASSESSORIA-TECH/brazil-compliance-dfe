"""XML and PDF of the fiscal documents, kept as private Files attached to the document.

What came from the provider is the original with legal value: it is written once, and never changed,
published or deleted afterwards."""

import frappe
from frappe import _

from brazil_compliance_dfe.providers.base import AUTHORIZED, CANCELLED, Answer

DOCTYPE = "BR Fiscal Document"
# Attach fields of the document, with the end of the file name.
FILE_FIELDS = {"xml_file": ".xml", "pdf_file": ".pdf", "cancellation_xml_file": "-cancellation.xml"}
# What identifies a file and its content.
FROZEN = (
	"file_name",
	"file_url",
	"content_hash",
	"is_private",
	"attached_to_doctype",
	"attached_to_name",
	"attached_to_field",
)


def get_missing_files(doc, answer: Answer) -> dict[str, bytes]:
	"""Files of the answer that the document does not have. One that it has is never replaced."""
	files = {}
	if answer.status in (AUTHORIZED, CANCELLED):
		files = {"xml_file": answer.xml, "pdf_file": answer.pdf}
	if answer.status == CANCELLED:
		files["cancellation_xml_file"] = answer.cancellation_xml
	return {field: content for field, content in files.items() if content and not doc.get(field)}


def attach_files(doc, answer: Answer) -> tuple[bool, bool]:
	"""Keep the files of the answer. The caller saves the document. Returns whether any was attached and
	whether any failed: a full disk does not undo what the provider authorized."""
	attached = failed = False
	for field, content in get_missing_files(doc, answer).items():
		savepoint = f"attach_{field}"
		frappe.db.savepoint(savepoint)
		try:
			doc.set(field, create_file(doc, field, content, answer.access_key or doc.access_key).file_url)
			attached = True
		except frappe.QueryDeadlockError:
			# It has undone the whole transaction, which the caller repeats.
			raise
		except Exception:
			frappe.db.rollback(save_point=savepoint)
			frappe.log_error(
				title="File of a fiscal document", reference_doctype=DOCTYPE, reference_name=doc.name
			)
			failed = True
	return attached, failed


def create_file(doc, field: str, content: bytes, access_key: str):
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{access_key}{FILE_FIELDS[field]}",
			"attached_to_doctype": DOCTYPE,
			"attached_to_name": doc.name,
			"attached_to_field": field,
			"is_private": 1,
			"content": content,
		}
	)
	file.flags.from_provider = True
	return file.insert(ignore_permissions=True)


def is_from_provider(file) -> bool:
	return file.attached_to_doctype == DOCTYPE and file.attached_to_field in FILE_FIELDS


def validate_file(file, method=None) -> None:
	"""Hook of File, before Frappe moves anything on the disk. Other attachments of a fiscal document only
	have to be private."""
	before = file.get_doc_before_save()
	if before and is_from_provider(before):
		if any(before.get(field) != file.get(field) for field in FROZEN):
			frappe.throw(_("The file of a fiscal document cannot be changed"), title=_("Protected File"))
	elif is_from_provider(file) and not file.flags.from_provider:
		frappe.throw(_("Only the provider's answer fills this field"), title=_("Protected File"))
	if not file.is_private and (file.attached_to_doctype == DOCTYPE or is_copy_being_published(before, file)):
		frappe.throw(_("The attachments of a fiscal document are private"), title=_("Private File"))


def is_copy_being_published(before, file) -> bool:
	"""Frappe keeps equal contents once: publishing any copy also publishes the attachment of the document."""
	return bool(
		before
		and before.is_private
		and file.content_hash
		and frappe.db.exists("File", {"content_hash": file.content_hash, "attached_to_doctype": DOCTYPE})
	)


def on_trash_file(file, method=None) -> None:
	"""Hook of File. The file of a document that no longer exists can be deleted."""
	if is_from_provider(file) and frappe.db.exists(DOCTYPE, file.attached_to_name):
		frappe.throw(_("The file of a fiscal document cannot be deleted"), title=_("Protected File"))
