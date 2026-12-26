"""Provider without network or certificate, for tests and demonstrations."""

from xml.etree import ElementTree

from frappe import _
from frappe.utils import cint, flt

from brazil_compliance_dfe.numbering import clean_tax_id
from brazil_compliance_dfe.providers.base import (
	AUTHORIZED,
	CANCELLED,
	NOT_FOUND,
	REJECTED,
	Answer,
	NoAnswer,
	Provider,
)


class SimulatedProvider(Provider):
	"""Answers what `simulated_answer` says, and remembers nothing: it reads what it would have received
	from the document. The same document always has the same access key."""

	environments = ("Test",)

	def issue(self, doc) -> Answer:
		return self.answer(self.authorized(doc))

	def query(self, doc) -> Answer:
		if doc.status == "Cancelled":
			return self.cancelled(doc)
		received = self.settings.simulated_answer != "Not Received"
		if doc.status == "Authorized":
			# The request without an answer is the one of the cancellation.
			return self.cancelled(doc) if received and doc.is_answer_missing() else self.authorized(doc)
		if not received or not doc.is_answer_missing():
			return Answer(NOT_FOUND)
		return self.rejected() if self.settings.simulated_answer == "Reject" else self.authorized(doc)

	def cancel(self, doc, reason: str) -> Answer:
		return self.answer(self.cancelled(doc))

	def answer(self, success: Answer) -> Answer:
		if self.settings.simulated_answer == "Reject":
			return self.rejected()
		if self.settings.simulated_answer in ("No Answer", "Not Received"):
			raise NoAnswer(_("Simulated answer: {0}").format(_(self.settings.simulated_answer)))
		return success

	def rejected(self) -> Answer:
		return Answer(REJECTED, code="SIM001", message=_("Simulated refusal"))

	def authorized(self, doc) -> Answer:
		key = get_access_key(doc)
		return Answer(AUTHORIZED, access_key=key, xml=make_xml("document", doc, key), pdf=make_pdf(doc, key))

	def cancelled(self, doc) -> Answer:
		authorized = self.authorized(doc)
		return Answer(
			CANCELLED,
			xml=authorized.xml,
			pdf=authorized.pdf,
			cancellation_xml=make_xml("cancellation", doc, authorized.access_key),
		)


def get_access_key(doc) -> str:
	"""Key in the official format, with a municipality or state of zeros, which does not exist."""
	cnpj = clean_tax_id(doc.company_tax_id).zfill(14)
	series, number = cint(doc.series), cint(doc.number)
	if doc.document_type == "NFS-e":
		return f"{0:09}{cnpj}{number:015}{series:07}{0:05}"
	model = {"NF-e": 55, "NFC-e": 65}[doc.document_type]
	return f"{0:06}{cnpj}{model}{series:03}{number:09}{0:010}"


def make_xml(kind: str, doc, access_key: str) -> bytes:
	"""Not the official layout, so that nobody takes it for a real document."""
	root = ElementTree.Element("simulated", {"kind": kind, "legalValue": "none"})
	for tag, value in (
		("accessKey", access_key),
		("type", doc.document_type),
		("series", cint(doc.series)),
		("number", cint(doc.number)),
		("issuer", doc.company_tax_id),
		("recipient", doc.party_name),
		("total", f"{flt(doc.total):.2f}"),
	):
		ElementTree.SubElement(root, tag).text = str(value or "")
	return ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)


def make_pdf(doc, access_key: str) -> bytes:
	"""One page of text, written by hand: the same document always has the same bytes."""
	lines = (
		"DOCUMENTO SIMULADO - SEM VALOR FISCAL",
		f"{doc.document_type} {cint(doc.number)}, série {cint(doc.series)}",
		f"Chave: {access_key}",
		f"Emitente: {doc.company_legal_name} - {doc.company_tax_id}",
		f"Destinatário: {doc.party_name}",
		f"Total: {flt(doc.total):.2f}",
	)
	escaped = (line.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)") for line in lines)
	text = "BT /F1 11 Tf 50 780 Td 18 TL " + " ".join(f"({line}) Tj T*" for line in escaped) + " ET"
	stream = text.encode("cp1252", "replace")
	objects = (
		b"<< /Type /Catalog /Pages 2 0 R >>",
		b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
		b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
		b" /Resources << /Font << /F1 5 0 R >> >> >>",
		b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
		b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
	)
	pdf, offsets = b"%PDF-1.4\n", []
	for number, content in enumerate(objects, start=1):
		offsets.append(len(pdf))
		pdf += b"%d 0 obj\n%s\nendobj\n" % (number, content)
	table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
	size = len(objects) + 1
	return (
		pdf
		+ b"xref\n0 %d\n0000000000 65535 f \n%strailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
		% (
			size,
			table,
			size,
			len(pdf),
		)
	)
